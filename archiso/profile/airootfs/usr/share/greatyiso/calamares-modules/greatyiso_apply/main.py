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


def run():
    """Main entry point for the job module"""
    config_path = "/tmp/greatyiso-config.json"

    if not os.path.exists(config_path):
        libcalamares.utils.warning("GreatyISO config not found at " + config_path)
        return None

    with open(config_path, "r") as f:
        config = json.load(f)

    libcalamares.utils.debug("Applying GreatyISO configuration: {}".format(config))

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

    return None


def apply_kernels(config):
    """Install selected kernels and set default in GRUB"""
    kernels = config.get("kernels", ["linux"])
    default_kernel = config.get("default_kernel", "linux")

    # Install kernels
    for kernel in kernels:
        libcalamares.utils.debug("Installing kernel: {}".format(kernel))
        check_target_env_call(["pacman", "-S", "--noconfirm", kernel])

    # Set default kernel in GRUB
    grub_default = "/etc/default/grub"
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

    libcalamares.utils.debug("Installing NVIDIA driver: {} with packages: {}".format(driver, packages))
    check_target_env_call(["pacman", "-S", "--noconfirm"] + packages)

    # Add kernel parameters
    grub_file = "/etc/default/grub"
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
    mkinitcpio_file = "/etc/mkinitcpio.conf"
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

    # Package mapping
    de_packages = {
        "kde-plasma": ["plasma-meta", "konsole", "dolphin", "kate", "kde-system-meta", "sddm"],
        "xfce": ["xfce4", "xfce4-goodies", "lightdm", "lightdm-gtk-greeter"],
        "hyprland": ["hyprland", "waybar", "rofi-wayland", "hyprpaper", "hyprlock", "hypridle",
                     "xdg-desktop-portal-hyprland", "qt5-wayland", "qt6-wayland"],
        "niri": ["niri", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                 "xdg-desktop-portal-wlr", "qt5-wayland", "qt6-wayland"],
        "sway": ["sway", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                 "xdg-desktop-portal-wlr", "qt5-wayland", "qt6-wayland", "wl-clipboard", "grim", "slurp"],
        "mangowm": ["mangowm", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                    "xdg-desktop-portal-wlr", "qt5-wayland", "qt6-wayland"],
        "umbriel": ["umbriel", "waybar", "fuzzel", "swaybg", "swaylock", "swayidle",
                    "xdg-desktop-portal-wlr", "qt5-wayland", "qt6-wayland"],
    }

    packages = de_packages.get(desktop, [])
    if is_wm:
        # Common Wayland packages
        packages.extend([
            "polkit", "pipewire", "wireplumber", "libnotify",
            "brightnessctl", "playerctl", "pamixer", "grim", "slurp",
            "wl-clipboard", "cliphist", "xdg-desktop-portal", "xdg-desktop-portal-gtk"
        ])

    if serpantinum:
        packages.extend([
            "serpantinum", "serpantinum-gamma", "serpantinum-audio",
            "serpantinum-core", "quickshell"
        ])

    if packages:
        libcalamares.utils.debug("Installing DE/WM packages: {}".format(packages))
        check_target_env_call(["pacman", "-S", "--noconfirm"] + packages)

    # Enable display manager
    if desktop == "kde-plasma":
        check_target_env_call(["systemctl", "enable", "sddm"])
    elif desktop == "xfce":
        check_target_env_call(["systemctl", "enable", "lightdm"])


def apply_terminal(config):
    """Set default terminal"""
    terminal = config.get("terminal", "foot")
    # Terminal config is handled by user dotfiles


def apply_cursor(config):
    """Set Bibata cursor theme"""
    cursor = config.get("cursor", "Bibata-Modern-Ice")
    # Cursor is applied via user config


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
    # Change root and live user shell
    check_target_env_call(["chsh", "-s", shell_path, "root"])
    check_target_env_call(["chsh", "-s", shell_path, "live"])


def apply_fastfetch(config):
    """Configure Fastfetch logo"""
    logo = config.get("fastfetch_logo", "arch")
    # Fastfetch config is in user dotfiles


def apply_firewall(config):
    """Install and enable firewall"""
    fw = config.get("firewall", "ufw")
    enabled = config.get("firewall_enabled", True)

    if fw == "ufw":
        check_target_env_call(["pacman", "-S", "--noconfirm", "ufw"])
        if enabled:
            check_target_env_call(["systemctl", "enable", "ufw"])
    elif fw == "firewalld":
        check_target_env_call(["pacman", "-S", "--noconfirm", "firewalld"])
        if enabled:
            check_target_env_call(["systemctl", "enable", "firewalld"])


def apply_packages(config):
    """Install additional packages"""
    packages = config.get("packages", [])
    if packages:
        # Add AUR helpers
        packages.extend(["yay", "paru"])
        libcalamares.utils.debug("Installing additional packages: {}".format(packages))
        check_target_env_call(["pacman", "-S", "--noconfirm"] + packages)