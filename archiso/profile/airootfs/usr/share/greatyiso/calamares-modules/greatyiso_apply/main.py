#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GreatyISO Apply Module
Reads /tmp/greatyiso-config.json and applies all settings to the target system
"""
import json
import os
import subprocess
import sys
import shutil
from pathlib import Path

# Calamares module imports
import libcalamares
from libcalamares.utils import target_env_call, check_target_env_call
from libcalamares.utils import gettext_path, gettext_languages

import gettext
_translation = gettext.translation("calamares-python",
                                   localedir=gettext_path(),
                                   languages=gettext_languages(),
                                   fallback=True)
_ = _translation.gettext


def pretty_name():
    return _("Applying GreatyISO configuration...")


def pretty_status_message():
    return _("Applying kernel selection, drivers, DE/WM, and packages...")


def _target_root():
    try:
        return libcalamares.globalstorage.value("rootMountPoint") or ""
    except Exception:
        return ""


def _tp(*parts):
    return os.path.join(_target_root(), *parts)


def _run_target(cmd):
    """Run command in target and return (rc, stdout, stderr)."""
    root = _target_root()
    if not root:
        return (1, "", "No rootMountPoint")
    full = ["chroot", root] + cmd
    proc = subprocess.run(full, capture_output=True, text=True)
    return (proc.returncode, (proc.stdout or "").strip(), (proc.stderr or "").strip())


def _target_pkg_installed(pkg):
    rc, out, _err = _run_target(["pacman", "-Qq", pkg])
    return rc == 0 and out.strip() == pkg


def ensure_target_pacman_ready():
    """Initialize pacman keyring in target and refresh sync DB if possible."""
    root = _target_root()
    if not root:
        libcalamares.utils.warning("Skipping pacman init: no rootMountPoint")
        return

    gnupg_dir = os.path.join(root, "etc/pacman.d/gnupg")
    try:
        os.makedirs(gnupg_dir, exist_ok=True)
    except Exception as e:
        libcalamares.utils.warning("Failed to create {}: {}".format(gnupg_dir, e))

    # pacman-key may fail in some environments; warn and continue
    rc, out, err = _run_target(["pacman-key", "--init"])
    if rc != 0:
        libcalamares.utils.warning("pacman-key --init failed (continuing): {} {}".format(out, err))
    else:
        libcalamares.utils.debug("pacman-key --init completed in target")

    rc, out, err = _run_target(["pacman-key", "--populate", "archlinux"])
    if rc != 0:
        libcalamares.utils.warning("pacman-key --populate archlinux failed (continuing): {} {}".format(out, err))
    else:
        libcalamares.utils.debug("pacman-key --populate archlinux completed in target")

    # Populate cachyos keys only if keyring exists in target
    cachyos_keyring = os.path.join(root, "usr/share/pacman/keyrings/cachyos.gpg")
    if os.path.exists(cachyos_keyring):
        rc, out, err = _run_target(["pacman-key", "--populate", "cachyos"])
        if rc != 0:
            libcalamares.utils.warning("pacman-key --populate cachyos failed (continuing): {} {}".format(out, err))
        else:
            libcalamares.utils.debug("pacman-key --populate cachyos completed in target")

    # Refresh package databases if network is available; failure should not abort install
    rc, out, err = _run_target(["pacman", "-Sy", "--noconfirm"])
    if rc != 0:
        libcalamares.utils.warning("pacman -Sy failed (continuing, offline or repo issue): {} {}".format(out, err))
    else:
        libcalamares.utils.debug("pacman -Sy completed in target")


def run():
    """Main entry point for the job module"""
    config_path = "/tmp/greatyiso-config.json"

    if not os.path.exists(config_path):
        libcalamares.utils.warning("GreatyISO config not found at " + config_path)
        return None

    with open(config_path, "r") as f:
        config = json.load(f)

    libcalamares.utils.debug("Applying GreatyISO configuration: {}".format(config))

    # Ensure pacman keyring is initialized in target before any pacman operations
    ensure_target_pacman_ready()

    # Apply each section
    apply_kernels(config)
    apply_nvidia(config)
    apply_desktop(config)
    apply_terminal(config)
    apply_cursor(config)
    apply_refresh_rate(config)
    apply_shell(config)
    apply_fastfetch(config)
    apply_firewall(config)
    apply_packages(config)
    cleanup_live_configs()
    regenerate_initramfs()
    install_bootloader()

    return None


def _copy_file(src, dst):
    import shutil
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, "rb") as fsrc, open(dst, "wb") as fdst:
        while True:
            chunk = fsrc.read(1024 * 1024)
            if not chunk:
                break
            fdst.write(chunk)
    shutil.copymode(src, dst)


def ensure_kernel_files(config):
    """Ensure selected kernels have vmlinuz/initramfs files in target /boot.

    Archiso airootfs.sfs may not contain /boot/vmlinuz-linux; copy from the live
    boot medium when needed, then regenerate initramfs in target.
    """
    root = _target_root()
    kernels = config.get("kernels", ["linux"]) or ["linux"]
    if not isinstance(kernels, list):
        kernels = ["linux"]
    kernels = [k for k in kernels if isinstance(k, str) and k]
    if "linux" not in kernels:
        kernels.insert(0, "linux")  # ensure base kernel present for bootloader config

    boot_src_dir = "/run/archiso/bootmnt/arch/boot/x86_64"
    copied_any = False

    for kernel in kernels:
        kernel_path = os.path.join(root, "boot", f"vmlinuz-{kernel}")
        if os.path.exists(kernel_path):
            libcalamares.utils.debug("Kernel file exists in target: {}".format(kernel_path))
            continue

        # If pacman says installed but file missing, try reinstalling package first.
        if _target_pkg_installed(kernel):
            libcalamares.utils.warning("Kernel package installed but {} missing; trying reinstall".format(kernel_path))
            try:
                check_target_env_call(["pacman", "-S", "--noconfirm", "--needed", kernel])
            except Exception as e:
                libcalamares.utils.warning("Reinstall of {} failed (continuing): {}".format(kernel, e))

        if os.path.exists(kernel_path):
            copied_any = True
            continue

        # Fallback: copy kernel image from live boot medium (available for live boot kernels)
        src = os.path.join(boot_src_dir, f"vmlinuz-{kernel}")
        if os.path.exists(src):
            try:
                _copy_file(src, kernel_path)
                copied_any = True
                libcalamares.utils.debug("Copied kernel from live medium: {} -> {}".format(src, kernel_path))
            except Exception as e:
                libcalamares.utils.warning("Failed to copy {} to {}: {}".format(src, kernel_path, e))
        else:
            libcalamares.utils.warning("Kernel image not found for {} ({} and live medium missing)".format(kernel, kernel_path))

    # Ensure initramfs images exist for linux at least (bootloader.conf points to linux)
    linux_vmlinuz = os.path.join(root, "boot", "vmlinuz-linux")
    linux_initramfs = os.path.join(root, "boot", "initramfs-linux.img")
    linux_fallback = os.path.join(root, "boot", "initramfs-linux-fallback.img")
    need_mkinitcpio = copied_any or (os.path.exists(linux_vmlinuz) and (not os.path.exists(linux_initramfs) or not os.path.exists(linux_fallback)))
    if need_mkinitcpio:
        libcalamares.utils.debug("Regenerating initramfs after kernel copy/check")
        regenerate_initramfs()

    # Final check/warning
    if not os.path.exists(linux_vmlinuz):
        libcalamares.utils.warning("CRITICAL: /boot/vmlinuz-linux is missing in target after kernel handling")
    if not os.path.exists(linux_initramfs):
        libcalamares.utils.warning("CRITICAL: /boot/initramfs-linux.img is missing in target after kernel handling")


def apply_kernels(config):
    """Install selected kernels and set default in GRUB"""
    kernels = config.get("kernels", ["linux"]) or ["linux"]
    default_kernel = config.get("default_kernel", "linux") or "linux"

    # Install kernels (linux is usually already present in unpacked airootfs)
    for kernel in kernels:
        if not isinstance(kernel, str) or not kernel:
            continue
        target_kernel_path = _tp("boot", f"vmlinuz-{kernel}")
        if _target_pkg_installed(kernel) and os.path.exists(target_kernel_path):
            libcalamares.utils.debug("Kernel already installed, skipping: {}".format(kernel))
            continue
        if _target_pkg_installed(kernel) and not os.path.exists(target_kernel_path):
            libcalamares.utils.warning("Kernel package {} installed but {} missing; will ensure/copy file".format(kernel, target_kernel_path))
            continue
        libcalamares.utils.debug("Installing kernel: {}".format(kernel))
        def _install_kernel(has_repo):
            try:
                check_target_env_call(["pacman", "-S", "--noconfirm", "--needed", kernel])
            except Exception as e:
                # Optional kernels (e.g. linux-cachyos) may be unavailable offline; do not fail install
                libcalamares.utils.warning("Failed to install kernel {} (continuing): {}".format(kernel, e))
        _with_offline_repo(_target_root(), _install_kernel)

    # Ensure kernel files/initramfs exist even when package was "already installed"
    try:
        ensure_kernel_files(config)
    except Exception as e:
        libcalamares.utils.warning("ensure_kernel_files failed (continuing): {}".format(e))

    # Set default kernel in GRUB
    grub_default = _tp("etc/default/grub")
    if os.path.exists(grub_default):
        with open(grub_default, "r") as f:
            content = f.read()
        # Update GRUB_DEFAULT
        import re
        content = re.sub(r'^GRUB_DEFAULT=.*', 'GRUB_DEFAULT="Advanced options for GreatyISO>{}"'.format(default_kernel), content, flags=re.MULTILINE)
        with open(grub_default, "w") as f:
            f.write(content)
        libcalamares.utils.debug("Set GRUB default to: {}".format(default_kernel))


def apply_nvidia(config):
    """Install NVIDIA driver if selected"""
    driver = config.get("nvidia_driver")
    if not driver:
        return

    kernels = config.get("kernels", ["linux"])
    packages = [driver, "nvidia-utils", "lib32-nvidia-utils", "nvidia-settings"]

    # Add kernel headers for DKMS
    for kernel in kernels:
        if kernel == "linux":
            packages.append("linux-headers")
        elif kernel == "linux-cachyos":
            packages.append("linux-cachyos-headers")
        elif kernel == "linux-lts":
            packages.append("linux-lts-headers")
        elif kernel == "linux-zen":
            packages.append("linux-zen-headers")

    packages = list(dict.fromkeys(packages))
    # Skip packages already installed to reduce failures/offline issues
    to_install = [p for p in packages if not _target_pkg_installed(p)]
    if not to_install:
        libcalamares.utils.debug("NVIDIA packages already installed, skipping pacman install")
    else:
        libcalamares.utils.debug("Installing NVIDIA driver: {} with packages: {}".format(driver, to_install))
        def _install_nvidia(has_repo):
            try:
                check_target_env_call(["pacman", "-S", "--noconfirm", "--needed"] + to_install)
            except Exception as e:
                libcalamares.utils.warning("NVIDIA package install failed (continuing): {}".format(e))
        _with_offline_repo(_target_root(), _install_nvidia)

    # Add kernel parameters
    grub_file = _tp("etc/default/grub")
    if os.path.exists(grub_file):
        with open(grub_file, "r") as f:
            content = f.read()
        import re
        # Add nvidia parameters
        nvidia_params = "nvidia_drm.modeset=1 nvidia.NVreg_PreserveVideoMemoryAllocations=1"
        if "GRUB_CMDLINE_LINUX_DEFAULT" in content:
            content = re.sub(
                r'GRUB_CMDLINE_LINUX_DEFAULT="([^"]*)"',
                r'GRUB_CMDLINE_LINUX_DEFAULT="\1 {}"'.format(nvidia_params),
                content
            )
        with open(grub_file, "w") as f:
            f.write(content)

    # Add nvidia modules to mkinitcpio
    mkinitcpio_file = _tp("etc/mkinitcpio.conf")
    if os.path.exists(mkinitcpio_file):
        with open(mkinitcpio_file, "r") as f:
            content = f.read()
        import re
        nvidia_modules = "nvidia nvidia_modeset nvidia_uvm nvidia_drm"
        if "MODULES=" in content:
            content = re.sub(
                r'MODULES=\(([^)]*)\)',
                r'MODULES=(\1 {})'.format(nvidia_modules),
                content
            )
        with open(mkinitcpio_file, "w") as f:
            f.write(content)


def apply_desktop(config):
    """Install selected DE/WM and Serpantinum if needed"""
    desktop = config.get("desktop", "kde-plasma")
    is_wm = config.get("is_wm", False)
    serpantinum = config.get("serpantinum", False)

    # Package mapping (full sets for offline install from cached pkgs)
    de_packages = {
        "kde-plasma": ["plasma-meta", "konsole", "dolphin", "kate", "kde-system-meta", "sddm", "xorg-xwayland"],
        "xfce": ["xfce4", "xfce4-goodies", "lightdm", "lightdm-gtk-greeter", "xorg-server", "xorg-xinit"],
        "hyprland": ["hyprland", "waybar", "rofi-wayland", "hyprpaper", "hyprlock", "hypridle",
                     "xdg-desktop-portal-hyprland", "qt5-wayland", "qt6-wayland", "xorg-xwayland",
                     "foot", "wofi", "grim", "slurp", "wl-clipboard", "mako", "polkit-gnome"],
        "niri": ["niri", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                 "xdg-desktop-portal-wlr", "xdg-desktop-portal-gtk", "qt5-wayland", "qt6-wayland",
                 "xorg-xwayland", "foot", "wofi", "grim", "slurp", "wl-clipboard", "mako", "polkit-gnome"],
        "sway": ["sway", "swaybg", "swayidle", "swaylock", "waybar", "foot", "wofi", "fuzzel",
                 "grim", "slurp", "wl-clipboard", "mako", "polkit-gnome", "xorg-xwayland",
                 "xdg-desktop-portal-wlr", "xdg-desktop-portal-gtk", "qt5-wayland", "qt6-wayland"],
        "mangowm": ["mangowm", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                    "xdg-desktop-portal-wlr", "xdg-desktop-portal-gtk", "qt5-wayland", "qt6-wayland",
                    "xorg-xwayland", "foot", "wofi", "grim", "slurp", "wl-clipboard", "mako", "polkit-gnome"],
        "umbriel": ["umbriel", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                    "xdg-desktop-portal-wlr", "xdg-desktop-portal-gtk", "qt5-wayland", "qt6-wayland",
                    "xorg-xwayland", "foot", "wofi", "grim", "slurp", "wl-clipboard", "mako", "polkit-gnome"],
    }

    packages = de_packages.get(desktop, [])
    if is_wm:
        # Common Wayland packages
        packages.extend([
            "polkit", "pipewire", "wireplumber", "libnotify",
            "brightnessctl", "playerctl", "pamixer", "grim", "slurp",
            "wl-clipboard", "cliphist", "xdg-desktop-portal", "xdg-desktop-portal-gtk",
            "xorg-xwayland", "foot", "mako"
        ])

    if serpantinum:
        packages.extend([
            "serpantinum", "serpantinum-gamma", "serpantinum-audio",
            "serpantinum-core", "quickshell-git", "quickshell"
        ])

    if packages:
        packages = list(dict.fromkeys(packages))
        libcalamares.utils.debug("Installing DE/WM packages: {}".format(packages))
        def _install_pkgs(has_repo):
            try:
                check_target_env_call(["pacman", "-S", "--noconfirm", "--needed"] + packages)
            except Exception as e:
                libcalamares.utils.warning("DE/WM package install had errors: {}".format(e))
        _with_offline_repo(_target_root(), _install_pkgs)

    # Deploy Serpantinum configs for Wayland compositors to target users
    if serpantinum and desktop in ("sway", "hyprland", "niri", "mangowm", "umbriel"):
        try:
            deploy_serpantinum_configs(desktop)
        except Exception as e:
            libcalamares.utils.warning("Failed to deploy Serpantinum configs: {}".format(e))

    # Enable display manager
    try:
        if desktop == "kde-plasma":
            check_target_env_call(["systemctl", "enable", "sddm"])
        elif desktop == "xfce":
            check_target_env_call(["systemctl", "enable", "lightdm"])
    except Exception as e:
        libcalamares.utils.warning("Failed to enable display manager (continuing): {}".format(e))


def _copy_tree(src, dst):
    import shutil
    if not os.path.exists(src):
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.isdir(src):
        if os.path.exists(dst):
            # merge-copy
            for root, dirs, files in os.walk(src):
                rel = os.path.relpath(root, src)
                target_root = dst if rel == "." else os.path.join(dst, rel)
                os.makedirs(target_root, exist_ok=True)
                for d in dirs:
                    os.makedirs(os.path.join(target_root, d), exist_ok=True)
                for fn in files:
                    shutil.copy2(os.path.join(root, fn), os.path.join(target_root, fn))
        else:
            shutil.copytree(src, dst)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    return True


def deploy_serpantinum_configs(desktop):
    """Deploy Serpantinum config files into target skel and existing user homes."""
    root = _target_root()
    if not root:
        return

    # Candidate source roots on target (installed by serpantinum packages)
    src_roots = [
        os.path.join(root, "usr/share/serpantinum"),
        os.path.join(root, "etc/serpantinum"),
        os.path.join(root, "usr/share/greatyiso/serpantinum"),
    ]

    # Common config dirs to copy if present
    config_names = ["serpantinum", "quickshell", "hypr", "niri", "sway", "mango", "umbriel", "waybar", "foot", "fuzzel", "mako", "wofi"]

    home_roots = [os.path.join(root, "etc/skel")]
    home_base = os.path.join(root, "home")
    if os.path.isdir(home_base):
        for name in os.listdir(home_base):
            home_roots.append(os.path.join(home_base, name))

    deployed = 0
    for home in home_roots:
        if not os.path.isdir(home):
            continue
        cfg_dir = os.path.join(home, ".config")
        os.makedirs(cfg_dir, exist_ok=True)

        for src_root in src_roots:
            if not os.path.isdir(src_root):
                continue
            # direct config folders
            for name in config_names:
                src = os.path.join(src_root, name)
                dst = os.path.join(cfg_dir, name)
                if os.path.exists(src):
                    try:
                        _copy_tree(src, dst)
                        deployed += 1
                    except Exception as e:
                        libcalamares.utils.warning("Failed copying {} -> {}: {}".format(src, dst, e))
            # also support nested .config layout
            nested_cfg = os.path.join(src_root, ".config")
            if os.path.isdir(nested_cfg):
                for name in os.listdir(nested_cfg):
                    src = os.path.join(nested_cfg, name)
                    dst = os.path.join(cfg_dir, name)
                    try:
                        _copy_tree(src, dst)
                        deployed += 1
                    except Exception as e:
                        libcalamares.utils.warning("Failed copying {} -> {}: {}".format(src, dst, e))

        # Ensure a basic session hint for selected compositor if serpantinum provides one
        # (best-effort; actual shell launch is handled by compositor config packages)
        try:
            os.makedirs(cfg_dir, exist_ok=True)
        except Exception:
            pass

    libcalamares.utils.debug("Serpantinum config deploy completed (operations: {}, desktop={})".format(deployed, desktop))


def apply_terminal(config):
    """Set default terminal"""
    terminal = config.get("terminal", "foot")
    # Terminal config is handled by user dotfiles


def apply_cursor(config):
    """Set Bibata cursor theme"""
    cursor = config.get("cursor_theme", config.get("cursor", "Bibata-Modern-Ice"))
    if not isinstance(cursor, str) or not cursor:
        cursor = "Bibata-Modern-Ice"

    root = ""
    try:
        root = libcalamares.globalstorage.value("rootMountPoint") or ""
    except Exception:
        root = ""

    def p(*parts):
        return os.path.join(root, *parts)

    # System default cursor (XDG icon default)
    default_dir = p("usr/share/icons/default")
    os.makedirs(default_dir, exist_ok=True)
    with open(os.path.join(default_dir, "index.theme"), "w") as f:
        f.write("[Icon Theme]\nInherits={}\n".format(cursor))

    # System-wide environment
    env_path = p("etc/environment")
    env_lines = []
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            env_lines = f.read().splitlines()
    def set_env(key, value):
        nonlocal env_lines
        found = False
        for i, line in enumerate(env_lines):
            if line.startswith(key + "="):
                env_lines[i] = '{}="{}"'.format(key, value)
                found = True
                break
        if not found:
            env_lines.append('{}="{}"'.format(key, value))
    set_env("XCURSOR_THEME", cursor)
    set_env("XCURSOR_SIZE", "24")
    os.makedirs(os.path.dirname(env_path), exist_ok=True)
    with open(env_path, "w") as f:
        f.write("\n".join(env_lines).rstrip() + "\n")

    # Apply to user configs (skel + existing home dirs in target)
    home_roots = [p("etc/skel"), p("root")]
    home_base = p("home")
    if os.path.isdir(home_base):
        for name in os.listdir(home_base):
            home_roots.append(os.path.join(home_base, name))

    for home in home_roots:
        if not os.path.isdir(home):
            continue
        # ~/.icons/default/index.theme
        icons_default = os.path.join(home, ".icons/default")
        os.makedirs(icons_default, exist_ok=True)
        with open(os.path.join(icons_default, "index.theme"), "w") as f:
            f.write("[Icon Theme]\nInherits={}\n".format(cursor))

        # GTK3/GTK4 settings
        for gtk_ver in ("gtk-3.0", "gtk-4.0"):
            gtk_dir = os.path.join(home, ".config", gtk_ver)
            os.makedirs(gtk_dir, exist_ok=True)
            settings_path = os.path.join(gtk_dir, "settings.ini")
            content = ""
            if os.path.exists(settings_path):
                with open(settings_path, "r") as f:
                    content = f.read()
            if "[Settings]" not in content:
                content = "[Settings]\n" + content
            lines = content.splitlines()
            # replace or add cursor keys
            def upsert(key, value):
                nonlocal lines
                found = False
                for i, line in enumerate(lines):
                    if line.startswith(key + "="):
                        lines[i] = "{}={}".format(key, value)
                        found = True
                        break
                if not found:
                    # insert after [Settings]
                    for i, line in enumerate(lines):
                        if line.strip() == "[Settings]":
                            lines.insert(i+1, "{}={}".format(key, value))
                            return
                    lines.append("{}={}".format(key, value))
            upsert("gtk-cursor-theme-name", cursor)
            upsert("gtk-cursor-theme-size", "24")
            with open(settings_path, "w") as f:
                f.write("\n".join(lines).rstrip() + "\n")

    libcalamares.utils.debug("Applied cursor theme: {}".format(cursor))


def apply_refresh_rate(config):
    """Set monitor refresh rate"""
    rate = config.get("refresh_rate", "max")
    # Refresh rate is handled by DE/WM config


def apply_shell(config):
    """Set default shell"""
    shell = config.get("shell", "bash")
    shell_map = {
        "bash": "/bin/bash",
        "fish": "/usr/bin/fish",
        "zsh": "/bin/zsh",
    }
    shell_path = shell_map.get(shell, "/bin/bash")
    # Change root and live user shell (best-effort)
    for user in ("root", "live"):
        try:
            check_target_env_call(["chsh", "-s", shell_path, user])
        except Exception as e:
            libcalamares.utils.warning("Failed to set shell for {} (continuing): {}".format(user, e))


def apply_fastfetch(config):
    """Configure Fastfetch logo"""
    logo = config.get("fastfetch_logo", "arch")
    # Fastfetch config is in user dotfiles


def apply_firewall(config):
    """Install and enable firewall"""
    fw = config.get("firewall", "ufw")
    enabled = config.get("firewall_enabled", True)

    def _install_fw(has_repo):
        try:
            if fw == "ufw":
                if not _target_pkg_installed("ufw"):
                    check_target_env_call(["pacman", "-S", "--noconfirm", "--needed", "ufw"])
                if enabled:
                    check_target_env_call(["systemctl", "enable", "ufw"])
            elif fw == "firewalld":
                if not _target_pkg_installed("firewalld"):
                    check_target_env_call(["pacman", "-S", "--noconfirm", "--needed", "firewalld"])
                if enabled:
                    check_target_env_call(["systemctl", "enable", "firewalld"])
        except Exception as e:
            libcalamares.utils.warning("Firewall setup failed (continuing): {}".format(e))
    _with_offline_repo(_target_root(), _install_fw)


def apply_packages(config):
    """Install additional packages"""
    packages = config.get("packages", [])
    if not packages:
        return
    # Ensure AUR helpers included (dedupe)
    for helper in ("yay", "paru"):
        if helper not in packages:
            packages.append(helper)
    packages = list(dict.fromkeys(packages))
    libcalamares.utils.debug("Installing additional packages: {}".format(packages))
    # Don't fail whole install if an optional package is missing
    def _install_pkgs(has_repo):
        try:
            check_target_env_call(["pacman", "-S", "--noconfirm", "--needed"] + packages)
        except Exception as e:
            libcalamares.utils.warning("Some packages failed to install: {}".format(e))
    _with_offline_repo(_target_root(), _install_pkgs)


def cleanup_live_configs():
    """Remove live ISO specific configs/artifacts from target system."""
    root = _target_root()

    def tp(*parts):
        return os.path.join(root, *parts)

    # Remove all SDDM live config (autologin etc.) so installed system shows login screen
    sddm_conf_dir = tp("etc/sddm.conf.d")
    if os.path.isdir(sddm_conf_dir):
        for name in os.listdir(sddm_conf_dir):
            path = os.path.join(sddm_conf_dir, name)
            try:
                if os.path.isdir(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
                libcalamares.utils.debug("Removed SDDM live config: {}".format(path))
            except Exception as e:
                libcalamares.utils.warning("Failed to remove {}: {}".format(path, e))

    # Remove live-specific sudoers rules if present (keep wheel group rights configured by users module)
    sudoers_d = tp("etc/sudoers.d")
    if os.path.isdir(sudoers_d):
        for name in os.listdir(sudoers_d):
            path = os.path.join(sudoers_d, name)
            lname = name.lower()
            should_remove = (lname == "greatyiso-live" or "live" in lname)
            if not should_remove:
                try:
                    with open(path, "r", errors="ignore") as f:
                        txt = f.read()
                    if "live" in txt:
                        should_remove = True
                except Exception:
                    pass
            if should_remove:
                try:
                    os.remove(path)
                    libcalamares.utils.debug("Removed live sudoers config: {}".format(path))
                except Exception as e:
                    libcalamares.utils.warning("Failed to remove {}: {}".format(path, e))

    # Ensure wheel sudoers file exists (safe default)
    wheel_sudoers = tp("etc/sudoers.d/wheel")
    try:
        os.makedirs(os.path.dirname(wheel_sudoers), exist_ok=True)
        with open(wheel_sudoers, "w") as f:
            f.write("%wheel ALL=(ALL:ALL) ALL\n")
        os.chmod(wheel_sudoers, 0o440)
    except Exception as e:
        libcalamares.utils.warning("Failed to ensure wheel sudoers: {}".format(e))

    # Remove installer desktop shortcut from skel and all user desktops
    desktop_targets = [tp("etc/skel/Desktop/install-greatyiso.desktop")]
    home_base = tp("home")
    if os.path.isdir(home_base):
        for name in os.listdir(home_base):
            desktop_targets.append(os.path.join(home_base, name, "Desktop/install-greatyiso.desktop"))
    # also common root desktop
    desktop_targets.append(tp("root/Desktop/install-greatyiso.desktop"))
    for path in desktop_targets:
        if os.path.exists(path):
            try:
                os.remove(path)
                libcalamares.utils.debug("Removed installer desktop shortcut: {}".format(path))
            except Exception as e:
                libcalamares.utils.warning("Failed to remove {}: {}".format(path, e))

    # Remove live user from target system (after install user was created by Calamares)
    try:
        rc, out, err = _run_target(["id", "live"])
        if rc == 0:
            rc2, out2, err2 = _run_target(["userdel", "-rf", "live"])
            if rc2 == 0:
                libcalamares.utils.debug("Removed live user from target")
            else:
                libcalamares.utils.warning("Failed to remove live user: {} {}".format(out2, err2))
        else:
            libcalamares.utils.debug("Live user not present in target, skipping removal")
    except Exception as e:
        libcalamares.utils.warning("Failed while removing live user: {}".format(e))

    # Extra cleanup of live user traces in auth files
    for rel in ("etc/group", "etc/gshadow", "etc/shadow", "etc/passwd"):
        path = tp(rel)
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", errors="ignore") as f:
                lines = f.readlines()
            new_lines = []
            changed = False
            for line in lines:
                if line.startswith("live:") or line.startswith("live,") or ",live," in line or line.endswith(",live\n") or line.startswith("live\n"):
                    # For group-like lines keep group but strip member; for passwd/shadow remove line
                    if rel in ("etc/group", "etc/gshadow") and ":" in line:
                        parts = line.rstrip("\n").split(":")
                        if len(parts) >= 4:
                            members = [m for m in parts[3].split(",") if m and m != "live"]
                            parts[3] = ",".join(members)
                            new_lines.append(":".join(parts) + "\n")
                            if parts[3] != line.rstrip("\n").split(":")[3]:
                                changed = True
                            continue
                    changed = True
                    continue
                new_lines.append(line)
            if changed:
                with open(path, "w") as f:
                    f.writelines(new_lines)
                libcalamares.utils.debug("Cleaned live user traces from {}".format(path))
        except Exception as e:
            libcalamares.utils.warning("Failed to clean {}: {}".format(path, e))


def _write_target_mkinitcpio_conf():
    """Write a normal installed-system mkinitcpio.conf (not archiso live hooks)."""
    root = _target_root()
    if not root:
        return
    conf_path = os.path.join(root, "etc/mkinitcpio.conf")
    modules = ["btrfs"]

    # Preserve NVIDIA modules if they were previously configured or driver is present
    existing = ""
    if os.path.exists(conf_path):
        try:
            with open(conf_path, "r", errors="ignore") as f:
                existing = f.read()
        except Exception:
            existing = ""
    lower = existing.lower()
    nvidia_mods = []
    for m in ("nvidia", "nvidia_modeset", "nvidia_uvm", "nvidia_drm"):
        if m in lower:
            nvidia_mods.append(m)
    # also detect by target files
    if not nvidia_mods:
        for modpath in ("usr/lib/modules", "lib/modules"):
            # cheap heuristic: presence of nvidia driver packages via pacman db
            pass
    if not nvidia_mods:
        # check common nvidia package markers
        if os.path.exists(os.path.join(root, "usr/bin/nvidia-smi")) or os.path.exists(os.path.join(root, "usr/lib/modprobe.d/nvidia-utils.conf")):
            nvidia_mods = ["nvidia", "nvidia_modeset", "nvidia_uvm", "nvidia_drm"]
    for m in nvidia_mods:
        if m not in modules:
            modules.append(m)

    modules_str = "(" + " ".join(modules) + ")"
    hooks_str = "(base udev autodetect microcode modconf kms keyboard keymap consolefont block encrypt btrfs filesystems resume fsck)"
    content = """# mkinitcpio.conf - generated for installed GreatyISO system
MODULES={modules}
BINARIES=()
FILES=()
HOOKS={hooks}
""".format(modules=modules_str, hooks=hooks_str)

    try:
        os.makedirs(os.path.dirname(conf_path), exist_ok=True)
        with open(conf_path, "w") as f:
            f.write(content)
        libcalamares.utils.debug("Wrote target mkinitcpio.conf (removed archiso hooks)")
    except Exception as e:
        libcalamares.utils.warning("Failed to write {}: {}".format(conf_path, e))


def regenerate_initramfs():
    """Regenerate initramfs for installed kernels."""
    try:
        _write_target_mkinitcpio_conf()
    except Exception as e:
        libcalamares.utils.warning("Failed to prepare mkinitcpio.conf: {}".format(e))
    try:
        check_target_env_call(["mkinitcpio", "-P"])
    except Exception as e:
        libcalamares.utils.warning("mkinitcpio -P failed: {}".format(e))


def _grub_cfg_has_menuentry(path):
    try:
        with open(path, "r", errors="ignore") as f:
            data = f.read()
        return "menuentry " in data
    except Exception:
        return False


def _set_or_append_kv(lines, key, value, quote=True):
    rendered = f'{key}="{value}"' if quote else f'{key}={value}'
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(key + "=") or stripped.startswith("#" + key + "="):
            lines[i] = rendered
            return
    lines.append(rendered)


def _findmnt_target(option, mountpoint="/"):
    rc, out, err = _run_target(["findmnt", "-n", "-o", option, mountpoint])
    if rc == 0 and out:
        return out.strip().splitlines()[0].strip()
    return ""


def configure_grub_defaults(root):
    """Configure graphical GRUB defaults and correct boot cmdline in target."""
    grub_default = os.path.join(root, "etc/default/grub")
    if not os.path.exists(grub_default):
        libcalamares.utils.warning("Cannot configure GRUB defaults, missing: {}".format(grub_default))
        return

    try:
        with open(grub_default, "r", errors="ignore") as f:
            lines = f.read().splitlines()
    except Exception as e:
        libcalamares.utils.warning("Failed to read {}: {}".format(grub_default, e))
        return

    # Ensure graphical mode (disable console terminal output if present)
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped == 'GRUB_TERMINAL_OUTPUT="console"' or stripped == "GRUB_TERMINAL_OUTPUT=console":
            lines[i] = '#GRUB_TERMINAL_OUTPUT="console"'

    _set_or_append_kv(lines, "GRUB_TERMINAL_OUTPUT", "gfxterm")
    _set_or_append_kv(lines, "GRUB_GFXMODE", "1920x1080x32,1280x720x32,auto")
    _set_or_append_kv(lines, "GRUB_GFXPAYLOAD_LINUX", "keep")

    # Fix Btrfs save-default issue causing grub_strtoull errors
    _set_or_append_kv(lines, "GRUB_DEFAULT", "0")
    # comment/remove save default if present
    new_lines = []
    for line in lines:
        s = line.strip()
        if s.startswith("GRUB_SAVEDEFAULT=") or s.startswith("#GRUB_SAVEDEFAULT="):
            new_lines.append("#GRUB_SAVEDEFAULT=false")
        else:
            new_lines.append(line)
    lines = new_lines

    # Determine root UUID / filesystem and swap UUID in target
    root_uuid = _findmnt_target("UUID", "/")
    root_fstype = _findmnt_target("FSTYPE", "/")
    swap_uuid = ""
    # Try to find swap from fstab in target
    fstab_path = os.path.join(root, "etc/fstab")
    if os.path.exists(fstab_path):
        try:
            with open(fstab_path, "r", errors="ignore") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    parts = line.split()
                    if len(parts) >= 3 and parts[2] == "swap":
                        src = parts[0]
                        if src.startswith("UUID="):
                            swap_uuid = src.split("=", 1)[1]
                        elif src.startswith("/dev/"):
                            # resolve blkid UUID
                            rc, out, err = _run_target(["blkid", "-s", "UUID", "-o", "value", src])
                            if rc == 0 and out:
                                swap_uuid = out.strip().splitlines()[0].strip()
                        break
        except Exception as e:
            libcalamares.utils.warning("Failed to parse fstab for swap UUID: {}".format(e))

    # Build GRUB_CMDLINE_LINUX / DEFAULT
    cmdline_default = "quiet loglevel=3"
    _set_or_append_kv(lines, "GRUB_CMDLINE_LINUX_DEFAULT", cmdline_default)

    linux_cmd = []
    if root_uuid:
        linux_cmd.append("root=UUID={}".format(root_uuid))
    if root_fstype == "btrfs":
        linux_cmd.append("rootflags=subvol=@")
    if swap_uuid:
        linux_cmd.append("resume=UUID={}".format(swap_uuid))
    if linux_cmd:
        _set_or_append_kv(lines, "GRUB_CMDLINE_LINUX", " ".join(linux_cmd))
    else:
        libcalamares.utils.warning("Could not determine root UUID for GRUB_CMDLINE_LINUX; leaving existing value")

    # No custom theme - use clean graphical terminal with high resolution
    # GRUB_THEME intentionally omitted to avoid grub_strtoull errors

    try:
        with open(grub_default, "w") as f:
            f.write("\n".join(lines).rstrip() + "\n")
        libcalamares.utils.debug("Configured GRUB defaults in {} (root_uuid={}, fstype={}, swap_uuid={})".format(grub_default, root_uuid, root_fstype, swap_uuid))
    except Exception as e:
        libcalamares.utils.warning("Failed to write {}: {}".format(grub_default, e))


def _offline_repo_path():
    """Return the path to the offline repo on the live medium."""
    # The repo is copied to /opt/greatyiso-repo in airootfs
    # On live boot, it's accessible at /run/archiso/bootmnt/opt/greatyiso-repo
    # But we need to check multiple possible locations
    candidates = [
        "/run/archiso/bootmnt/opt/greatyiso-repo",
        "/opt/greatyiso-repo",
    ]
    for c in candidates:
        if os.path.isdir(c):
            # Check if repo DB exists
            if any(f.endswith(".db.tar.gz") for f in os.listdir(c)):
                return c
    return None


def _with_offline_repo(root, callback):
    """Temporarily add offline repo to target pacman.conf and run callback."""
    repo_path = _offline_repo_path()
    if not repo_path:
        libcalamares.utils.debug("Offline repo not found on live medium, skipping")
        return callback(False)

    # Map live path to target path (we'll bind-mount or copy)
    # The repo is at /opt/greatyiso-repo in airootfs, which becomes /opt/greatyiso-repo in target
    target_repo_path = "/opt/greatyiso-repo"

    grub_default = os.path.join(root, "etc/pacman.conf")
    if not os.path.exists(grub_default):
        libcalamares.utils.warning("Target pacman.conf not found")
        return callback(False)

    try:
        with open(grub_default, "r", errors="ignore") as f:
            lines = f.read().splitlines()
    except Exception as e:
        libcalamares.utils.warning("Failed to read target pacman.conf: {}".format(e))
        return callback(False)

    # Add offline repo at the TOP (highest priority)
    repo_conf = [
        "",
        "[greatyiso-offline]",
        "SigLevel = Optional TrustAll",
        "Server = file://{}".format(target_repo_path),
        "",
    ]

    # Insert after first line (usually comments) or at beginning
    insert_idx = 0
    for i, line in enumerate(lines):
        if line.strip() and not line.strip().startswith("#"):
            insert_idx = i
            break

    new_lines = lines[:insert_idx] + repo_conf + lines[insert_idx:]

    try:
        with open(grub_default, "w") as f:
            f.write("\n".join(new_lines).rstrip() + "\n")
        libcalamares.utils.debug("Added offline repo to target pacman.conf")
    except Exception as e:
        libcalamares.utils.warning("Failed to write target pacman.conf: {}".format(e))
        return callback(False)

    try:
        # Sync repo DB
        _run_target(["pacman", "-Sy", "--noconfirm"])
    except Exception as e:
        libcalamares.utils.warning("pacman -Sy failed with offline repo: {}".format(e))

    # Run the callback
    try:
        result = callback(True)
    finally:
        # Remove offline repo section
        try:
            with open(grub_default, "r", errors="ignore") as f:
                lines = f.read().splitlines()
            # Remove the added lines
            cleaned = []
            skip = False
            for line in lines:
                stripped = line.strip()
                if stripped == "[greatyiso-offline]":
                    skip = True
                    continue
                if skip and stripped.startswith("[") and stripped != "[greatyiso-offline]":
                    skip = False
                if not skip:
                    cleaned.append(line)
            # Also remove the SigLevel/Server lines if they remain
            cleaned = [l for l in cleaned if "greatyiso-offline" not in l and "file:///opt/greatyiso-repo" not in l]
            with open(grub_default, "w") as f:
                f.write("\n".join(cleaned).rstrip() + "\n")
            libcalamares.utils.debug("Removed offline repo from target pacman.conf")
        except Exception as e:
            libcalamares.utils.warning("Failed to clean up offline repo from pacman.conf: {}".format(e))

    return result


def install_bootloader():
    """Install GRUB for BIOS/UEFI and regenerate grub.cfg."""
    root = _target_root()
    if not root:
        libcalamares.utils.warning("Skipping bootloader install: no rootMountPoint")
        return

    # Ensure grub config reflects latest kernel params/defaults
    try:
        # Ensure required boot files exist before grub-mkconfig
        vmlinuz = os.path.join(root, "boot/vmlinuz-linux")
        initramfs = os.path.join(root, "boot/initramfs-linux.img")
        if not os.path.exists(vmlinuz) or not os.path.exists(initramfs):
            libcalamares.utils.warning("Boot files missing before grub install (vmlinuz={}, initramfs={}); attempting mkinitcpio -P".format(os.path.exists(vmlinuz), os.path.exists(initramfs)))
            try:
                regenerate_initramfs()
            except Exception as e:
                libcalamares.utils.warning("mkinitcpio retry failed: {}".format(e))

        os.makedirs(os.path.join(root, "boot/grub"), exist_ok=True)
        configure_grub_defaults(root)

        # Generate grub.cfg BEFORE grub-install so BIOS systems still get a config
        rc, out, err = _run_target(["grub-mkconfig", "-o", "/boot/grub/grub.cfg"])
        if rc != 0:
            libcalamares.utils.warning("Pre-install grub-mkconfig failed: {} {}".format(out, err))
        else:
            libcalamares.utils.debug("Pre-install grub-mkconfig completed")

        # UEFI install when booted in UEFI mode
        if os.path.exists("/sys/firmware/efi"):
            os.makedirs(os.path.join(root, "boot/efi"), exist_ok=True)
            rc, out, err = _run_target([
                "grub-install", "--target=x86_64-efi",
                "--efi-directory=/boot/efi",
                "--bootloader-id=GreatyISO",
                "--recheck"
            ])
            if rc != 0:
                libcalamares.utils.warning("UEFI grub-install failed: {} {}".format(out, err))
            else:
                libcalamares.utils.debug("UEFI grub-install completed")
        else:
            # BIOS install: find parent disk of root source
            rc, source, err = _run_target(["findmnt", "-n", "-o", "SOURCE", "/"])
            if rc != 0 or not source:
                libcalamares.utils.warning("Could not determine root source for BIOS grub-install: {} {}".format(source, err))
            else:
                # resolve /dev/* path inside target context; lsblk PKNAME works on device name
                dev = source
                if dev.startswith("/dev/"):
                    dev_name = os.path.basename(dev)
                else:
                    dev_name = dev
                # Use host lsblk with target source path
                parent = ""
                try:
                    proc = subprocess.run(["lsblk", "-no", "PKNAME", source], capture_output=True, text=True)
                    if proc.returncode == 0 and (proc.stdout or "").strip():
                        parent = (proc.stdout or "").strip().splitlines()[0].strip()
                except Exception:
                    parent = ""
                if not parent:
                    # Fallback: strip partition suffix (vda2->vda, sda2->sda, nvme0n1p2->nvme0n1)
                    import re
                    m = re.match(r"(.+?)(p?\d+)$", dev_name)
                    parent = m.group(1) if m else dev_name
                disk = "/dev/" + parent
                rc, out, err = _run_target(["grub-install", "--target=i386-pc", "--recheck", disk])
                if rc != 0:
                    libcalamares.utils.warning("BIOS grub-install failed ({}): {} {}".format(disk, out, err))
                else:
                    libcalamares.utils.debug("BIOS grub-install completed on {}".format(disk))

        # Regenerate grub config AFTER grub-install as well
        rc, out, err = _run_target(["grub-mkconfig", "-o", "/boot/grub/grub.cfg"])
        if rc != 0:
            libcalamares.utils.warning("Post-install grub-mkconfig failed: {} {}".format(out, err))
        else:
            libcalamares.utils.debug("Post-install grub-mkconfig completed")

        grub_cfg = os.path.join(root, "boot/grub/grub.cfg")
        if _grub_cfg_has_menuentry(grub_cfg):
            libcalamares.utils.debug("grub.cfg contains menuentry entries")
        else:
            libcalamares.utils.warning("grub.cfg missing menuentry entries: {}".format(grub_cfg))
    except Exception as e:
        libcalamares.utils.warning("Bootloader install failed: {}".format(e))