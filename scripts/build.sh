#!/usr/bin/env bash
# GreatyISO Build Script
# Builds local package repository and creates the Live ISO
# Supports building from Void Linux using Arch bootstrap with proper arch-chroot
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Paths
PROJECT_ROOT="/home/lislash/greatyiso"
PACKAGES_DIR="${PROJECT_ROOT}/packages"
BUILD_DIR="${PROJECT_ROOT}/build"
REPO_DIR="${BUILD_DIR}/repo"
ISO_DIR="${BUILD_DIR}/iso"
ARCHISO_PROFILE="${PROJECT_ROOT}/archiso/profile"
# Bootstrap cache outside build dir - persists across clean_build()
BOOTSTRAP_DIR="/var/cache/greatyiso-bootstrap"

# Configuration
REPO_NAME="greatyiso"
GPG_KEY=""  # Set to your GPG key ID for signing
ARCH_MIRROR="https://geo.mirror.pkgbuild.com"
BOOTSTRAP_URL="${ARCH_MIRROR}/iso/latest/archlinux-bootstrap-x86_64.tar.zst"

log_info() {
    echo -e "${BLUE}[INFO]${NC} $*"
}

log_success() {
    echo -e "${GREEN}[OK]${NC} $*"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $*"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $*" >&2
}

# Check if running in Arch chroot
in_arch_chroot() {
    [[ -f /etc/arch-release ]] || grep -q "Arch Linux" /etc/os-release 2>/dev/null
}

# Setup Arch bootstrap environment - simple and standard using arch-chroot
# Uses cached bootstrap at /var/cache/greatyiso-bootstrap to avoid re-download on each run
setup_arch_bootstrap() {
    local ROOT_DIR="${BOOTSTRAP_DIR}/root.x86_64"
    local MARKER_FILE="${BOOTSTRAP_DIR}/.ready"

    # Check if bootstrap is already fully set up
    if [[ -f "${MARKER_FILE}" && -d "${ROOT_DIR}" ]]; then
        log_info "Found cached Arch bootstrap at ${BOOTSTRAP_DIR}"
        # Just ensure bind mount is active
        if ! mountpoint -q "$ROOT_DIR" 2>/dev/null; then
            log_info "Re-applying bind mount for arch-chroot..."
            mount --bind "$ROOT_DIR" "$ROOT_DIR"
        fi
        # Verify pacman works
        if "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman -Q base &>/dev/null; then
            log_success "Using cached bootstrap (marker: ${MARKER_FILE})"
            return 0
        else
            log_warn "Cached bootstrap appears corrupted, re-initializing..."
        fi
    fi

    log_info "Setting up Arch Linux bootstrap environment..."

    mkdir -p "${BOOTSTRAP_DIR}"
    cd "${BOOTSTRAP_DIR}"

    if [[ ! -f "archlinux-bootstrap-x86_64.tar.zst" ]]; then
        log_info "Downloading Arch bootstrap..."
        curl -L -o "archlinux-bootstrap-x86_64.tar.zst" "${BOOTSTRAP_URL}"
    fi

    # Install zstd and rsync if not available
    for cmd in zstd rsync; do
        if ! command -v "$cmd" &>/dev/null; then
            log_info "Installing $cmd for bootstrap extraction..."
            if command -v xbps-install &>/dev/null; then
                xbps-install -Sy "$cmd"
            elif command -v apt &>/dev/null; then
                apt update && apt install -y "$cmd"
            elif command -v dnf &>/dev/null; then
                dnf install -y "$cmd"
            elif command -v pacman &>/dev/null; then
                pacman -S --noconfirm "$cmd"
            else
                log_error "Cannot install $cmd - no supported package manager found"
                return 1
            fi
        fi
    done

    if [[ ! -d "root.x86_64" ]]; then
        log_info "Extracting Arch bootstrap..."
        tar -xpf "archlinux-bootstrap-x86_64.tar.zst"
    fi

    # CRITICAL: bind-mount the root dir to itself so arch-chroot sees it as a mountpoint
    log_info "Setting up bind mount for arch-chroot..."
    mount --bind "$ROOT_DIR" "$ROOT_DIR"

    # Disable CheckSpace in pacman.conf to avoid mountpoint errors
    sed -i 's/^CheckSpace/#CheckSpace/' "$ROOT_DIR/etc/pacman.conf"

    # Configure pacman mirrorlist in bootstrap
    log_info "Configuring pacman mirrorlist..."
    cat > "$ROOT_DIR/etc/pacman.d/mirrorlist" <<EOF
Server = ${ARCH_MIRROR}/\$repo/os/\$arch
Server = https://mirror.rackspace.com/archlinux/\$repo/os/\$arch
Server = https://mirrors.edge.kernel.org/archlinux/\$repo/os/\$arch
EOF

    # Copy resolv.conf for network access in chroot
    cp /etc/resolv.conf "$ROOT_DIR/etc/resolv.conf"

    # Initialize pacman keyring INSIDE chroot
    log_info "Initializing pacman keyring inside chroot..."
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman-key --init
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman-key --populate archlinux

    # Update bootstrap and install build dependencies FIRST (WITHOUT CachyOS repo)
    log_info "Updating bootstrap packages and installing build dependencies..."
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman -Syu --noconfirm base-devel git archiso pyside6 python-pyqt6 qt6-base

    # Import CachyOS signing key BEFORE adding repo
    log_info "Importing CachyOS signing key..."
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman-key --recv-keys F3B607488DB35A47 --keyserver keyserver.ubuntu.com
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman-key --lsign-key F3B607488DB35A47

    # Add CachyOS binary repository for linux-cachyos (avoids kernel compilation!)
    log_info "Adding CachyOS binary repository for linux-cachyos..."
    cat > "$ROOT_DIR/etc/pacman.d/cachyos-mirrorlist" <<EOF
Server = https://mirror.cachyos.org/repo/\$arch/\$repo
EOF

    cat >> "$ROOT_DIR/etc/pacman.conf" <<EOF

[cachyos]
Include = /etc/pacman.d/cachyos-mirrorlist
SigLevel = Required DatabaseOptional
EOF

    # Update to include CachyOS repo
    log_info "Updating to include CachyOS repo..."
    "$ROOT_DIR/usr/bin/arch-chroot" "$ROOT_DIR" pacman -Sy --noconfirm

    # Create marker file to indicate bootstrap is ready
    touch "${MARKER_FILE}"
    log_success "Arch bootstrap ready at ${BOOTSTRAP_DIR}/root.x86_64 (cached for future runs)"
}

# Cleanup bootstrap on exit
cleanup_bootstrap() {
    local ROOT_DIR="${BOOTSTRAP_DIR}/root.x86_64"
    if mountpoint -q "$ROOT_DIR" 2>/dev/null; then
        umount -R "$ROOT_DIR" 2>/dev/null || true
    fi
}

# Run command in Arch chroot
run_in_chroot() {
    "${BOOTSTRAP_DIR}/root.x86_64/usr/bin/arch-chroot" "${BOOTSTRAP_DIR}/root.x86_64" /bin/bash -c "$*"
}

# Build a single package
build_package() {
    local pkg_dir="$1"
    local pkg_name=$(basename "$pkg_dir")

    log_info "Building package: $pkg_name"

    # Ensure repo directory exists in chroot
    run_in_chroot "mkdir -p /greatyiso/build/repo"

    # Add local repo to chroot pacman.conf if not already present
    run_in_chroot "grep -q '^\[greatyiso\]' /etc/pacman.conf || cat >> /etc/pacman.conf <<'EOF'

[greatyiso]
SigLevel = Optional TrustAll
Server = file:///greatyiso/build/repo
EOF
"

    # Copy package directory to chroot
    local chroot_pkg_dir="/greatyiso/packages/${pkg_name}"
    run_in_chroot "mkdir -p ${chroot_pkg_dir}"
    run_in_chroot "rsync -a ${chroot_pkg_dir}/ ${chroot_pkg_dir}/" 2>/dev/null || true

    # Actually copy the package files from host
    run_in_chroot "rm -rf ${chroot_pkg_dir}"
    run_in_chroot "mkdir -p ${chroot_pkg_dir}"
    tar -C "${PACKAGES_DIR}" -cf - "${pkg_name}" | run_in_chroot "tar -C /greatyiso/packages -xf -"

    # Create build user in chroot for makepkg (cannot run as root)
    run_in_chroot "id -u builduser >/dev/null 2>&1 || useradd -m -G wheel -s /bin/bash builduser"
    run_in_chroot "echo 'builduser ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/builduser"
    run_in_chroot "chown -R builduser:builduser ${chroot_pkg_dir}"

    # Build package in chroot as builduser
    run_in_chroot "cd ${chroot_pkg_dir} && sudo -u builduser makepkg -s --noconfirm --skippgpcheck"

    # Copy built packages to repo and refresh local repo DB
    local built_pkgs=$(run_in_chroot "ls ${chroot_pkg_dir}/*.pkg.tar.zst 2>/dev/null || true")
    for pkg in ${built_pkgs}; do
        if [[ -n "$pkg" ]]; then
            run_in_chroot "cp ${pkg} /greatyiso/build/repo/"
            log_success "Copied $(basename ${pkg}) to repository"
        fi
    done
    # Refresh local repo DB inside chroot so subsequent builds see new packages
    run_in_chroot "cd /greatyiso/build/repo && repo-add ${REPO_NAME}.db.tar.gz *.pkg.tar.zst"
    run_in_chroot "pacman -Sy --noconfirm"
}

# Build all packages in dependency order (skip linux-cachyos - it's in CachyOS repo!)
# quickshell is now installed from CachyOS binary repo (quickshell-git)
# Skips packages that already exist in build/repo/
build_all_packages() {
    log_info "Building all packages in Arch chroot..."

    # Build dependencies first (serpantinum components + calamares)
    local deps=(
        "serpantinum-core"
        "serpantinum-gamma"
        "serpantinum-audio"
        "calamares"
    )

    # Independent packages (yay built from source, bibata-cursor-theme from CachyOS repo)
    local independent=(
        "yay"
    )

    # Main package (depends on all deps)
    local main_pkg="serpantinum"

    local all_pkgs=("${deps[@]}" "${independent[@]}" "${main_pkg}")

    # Build all packages, skipping those already in repo
    for pkg in "${all_pkgs[@]}"; do
        if [[ ! -d "${PACKAGES_DIR}/${pkg}" ]]; then
            log_warn "Package directory not found: ${PACKAGES_DIR}/${pkg}"
            continue
        fi

        # Check if package already exists in repo (by pkgname-version)
        local existing=$(run_in_chroot "ls /greatyiso/build/repo/${pkg}-*.pkg.tar.zst 2>/dev/null | head -1")
        if [[ -n "${existing}" ]]; then
            log_info "Package ${pkg} already exists in repo, skipping build"
            continue
        fi

        log_info "Building package: ${pkg}"
        build_package "${PACKAGES_DIR}/${pkg}"
    done
}

# Create local repository
create_repo() {
    log_info "Creating local package repository..."

    run_in_chroot "cd /greatyiso/build/repo && repo-add ${REPO_NAME}.db.tar.gz *.pkg.tar.zst"

    # Sign if GPG key is set
    if [[ -n "${GPG_KEY}" ]]; then
        run_in_chroot "cd /greatyiso/build/repo && gpg --detach-sign --use-agent ${REPO_NAME}.db.tar.gz"
        run_in_chroot "cd /greatyiso/build/repo && gpg --detach-sign --use-agent ${REPO_NAME}.files.tar.gz"
        for pkg in $(run_in_chroot "ls /greatyiso/build/repo/*.pkg.tar.zst"); do
            run_in_chroot "gpg --detach-sign --use-agent ${pkg}"
        done
    fi

    log_success "Repository created"
}

# Prepare archiso profile with local repo
prepare_archiso() {
    log_info "Preparing archiso profile..."

    # Add local repo to pacman.conf in profile
    local pacman_conf="${ARCHISO_PROFILE}/airootfs/etc/pacman.conf"
    local repo_conf="${ARCHISO_PROFILE}/airootfs/etc/pacman.d/greatyiso-repo.conf"

    cat > "${repo_conf}" <<EOF
[greatyiso]
SigLevel = Optional TrustAll
Server = file:///var/cache/pacman/pkg
EOF

    # Include in pacman.conf if not already present
    if ! grep -q "greatyiso-repo.conf" "${pacman_conf}" 2>/dev/null; then
        echo "Include = /etc/pacman.d/greatyiso-repo.conf" >> "${pacman_conf}"
    fi

    # Also add CachyOS repo to archiso profile so installed system has it
    local archiso_pacman_conf="${ARCHISO_PROFILE}/airootfs/etc/pacman.conf"
    if ! grep -q "\[cachyos\]" "${archiso_pacman_conf}" 2>/dev/null; then
        cat >> "${archiso_pacman_conf}" <<EOF

[cachyos]
Include = /etc/pacman.d/cachyos-mirrorlist
SigLevel = Required DatabaseOptional
EOF
        # Copy cachyos mirrorlist to airootfs
        cp "${BOOTSTRAP_DIR}/root.x86_64/etc/pacman.d/cachyos-mirrorlist" "${ARCHISO_PROFILE}/airootfs/etc/pacman.d/cachyos-mirrorlist"
    fi

    # Copy repo to airootfs for installation
    mkdir -p "${ARCHISO_PROFILE}/airootfs/var/cache/pacman/pkg"
    run_in_chroot "cp /greatyiso/build/repo/*.pkg.tar.zst /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    # Copy repo database
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.db.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.files.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    # Local repo (build/repo) already contains DE/WM packages from build_iso stage.
    # Copy it to airootfs/opt/greatyiso-repo/ for offline install capability.
    log_info "Copying local repo to airootfs/opt/greatyiso-repo/..."
    run_in_chroot "mkdir -p /greatyiso/archiso/profile/airootfs/opt/greatyiso-repo"
    run_in_chroot "cp -a /greatyiso/build/repo/* /greatyiso/archiso/profile/airootfs/opt/greatyiso-repo/" 2>/dev/null || true
    log_success "Local repo copied to airootfs/opt/greatyiso-repo/" || true

    log_success "Archiso profile prepared"
}

# Build ISO using mkarchiso
build_iso() {
    log_info "Building ISO with mkarchiso..."

    # Use chroot-internal paths for mkarchiso
    local chroot_work_dir="/greatyiso/build/work"
    local chroot_out_dir="/greatyiso/build/iso"

    run_in_chroot "mkdir -p ${chroot_work_dir} ${chroot_out_dir}"

    # Copy archiso profile to chroot (only if not already there or if profile changed)
    run_in_chroot "rm -rf /greatyiso/archiso/profile"
    run_in_chroot "mkdir -p /greatyiso/archiso/profile"
    tar -C "${PROJECT_ROOT}" -cf - "archiso/profile" | run_in_chroot "tar -C /greatyiso -xf -"

    # Copy local repo packages to chroot airootfs
    run_in_chroot "mkdir -p /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg"
    run_in_chroot "cp /greatyiso/build/repo/*.pkg.tar.zst /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.db.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.files.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    # Download DE/WM packages into our LOCAL REPO (build/repo) so they persist in ISO
    # and can be used by greatyiso_apply for offline installation.
    log_info "Downloading DE/WM packages into local repo (build/repo) for offline use..."
    cat > "${BOOTSTRAP_DIR}/root.x86_64/tmp/greatyiso-de-cache.txt" <<'PKGS'
sway
swaybg
swayidle
swaylock
waybar
foot
wofi
fuzzel
grim
slurp
wl-clipboard
mako
polkit-gnome
xorg-xwayland
xdg-desktop-portal-wlr
xdg-desktop-portal-gtk
qt5-wayland
qt6-wayland
hyprland
hyprpaper
hyprlock
hypridle
xdg-desktop-portal-hyprland
rofi-wayland
niri
xfce4
xfce4-goodies
lightdm
lightdm-gtk-greeter
xorg-server
xorg-xinit
plasma-meta
konsole
dolphin
kate
kde-system-meta
sddm
mangowm
umbriel
pipewire
wireplumber
libnotify
brightnessctl
playerctl
pamixer
cliphist
xdg-desktop-portal
quickshell-git
quickshell
serpantinum
serpantinum-core
serpantinum-gamma
serpantinum-audio
linux
linux-headers
linux-cachyos
linux-cachyos-headers
linux-lts
linux-lts-headers
linux-zen
linux-zen-headers
PKGS
    run_in_chroot "mkdir -p /greatyiso/build/repo"
    run_in_chroot "while IFS= read -r pkg; do [ -z \"\$pkg\" ] && continue; pacman -Sw --noconfirm --cachedir /greatyiso/build/repo \"\$pkg\" || echo \"[WARN] Could not predownload: \$pkg\"; done < /tmp/greatyiso-de-cache.txt" || true
    # Register packages in local repo DB
    run_in_chroot "cd /greatyiso/build/repo && repo-add ${REPO_NAME}.db.tar.gz *.pkg.tar.zst" || true
    # Copy local repo to airootfs/opt/ (mkarchiso does NOT clean /opt)
    run_in_chroot "mkdir -p /greatyiso/archiso/profile/airootfs/opt/greatyiso-repo"
    run_in_chroot "cp -a /greatyiso/build/repo/* /greatyiso/archiso/profile/airootfs/opt/greatyiso-repo/" || true
    log_success "Local repo with DE/WM packages copied to airootfs/opt/greatyiso-repo/"

    # Copy our mkinitcpio.conf to bootstrap's /etc/mkinitcpio.conf so mkarchiso uses our hooks
    run_in_chroot "cp /greatyiso/archiso/profile/airootfs/etc/mkinitcpio.conf /etc/mkinitcpio.conf"

    # Remove extra kernel preset files that would override our clean presets
    run_in_chroot "rm -f /etc/mkinitcpio.d/linux-cachyos.preset /etc/mkinitcpio.d/linux-lts.preset /etc/mkinitcpio.d/linux-zen.preset"

    # NoExtract in pacman.conf prevents kernel packages from installing their preset files
    # Our clean preset files in airootfs/etc/mkinitcpio.d/ will be used instead

    # Run mkarchiso with chroot-internal paths
    run_in_chroot "mkarchiso -v -w ${chroot_work_dir} -o ${chroot_out_dir} /greatyiso/archiso/profile"

    # Find the built ISO
    local iso_file=$(run_in_chroot "find ${chroot_out_dir} -name '*.iso' -type f | head -1")

    if [[ -n "$iso_file" ]]; then
        # Copy ISO out of chroot
        run_in_chroot "cp ${iso_file} /greatyiso/build/iso/"
        run_in_chroot "cp ${iso_file}.sha256sum /greatyiso/build/iso/" 2>/dev/null || true

        local host_iso="${ISO_DIR}/$(basename ${iso_file})"
        log_success "ISO built successfully: ${host_iso}"

        # Generate checksums on host
        sha256sum "${host_iso}" > "${host_iso}.sha256sum"
        log_success "SHA256 checksum generated"

        # Sign ISO if GPG key is set
        if [[ -n "${GPG_KEY}" ]]; then
            gpg --detach-sign --use-agent "${host_iso}"
            log_success "ISO signed"
        fi
    else
        log_error "ISO build failed - no ISO file found"
        return 1
    fi
}

# Clean build directory (preserves bootstrap cache at /var/cache/greatyiso-bootstrap)
clean_build() {
    log_info "Cleaning build directory..."
    if [[ -d "${BUILD_DIR}" ]]; then
        # Unmount any mounted filesystems in build directory
        find "${BUILD_DIR}" -name "var/cache/pacman/pkg" -type d 2>/dev/null | while read mnt; do
            umount -l "$mnt" 2>/dev/null || true
        done
        timeout 5 findmnt -R "${BUILD_DIR}" -n -o TARGET 2>/dev/null | while read mnt; do
            umount -l "$mnt" 2>/dev/null || true
        done || true
        sleep 1
        rm -rf "${BUILD_DIR}"
    fi
    mkdir -p "${REPO_DIR}" "${ISO_DIR}"
}

# Main build process
main() {
    log_info "Starting GreatyISO build process..."
    log_info "Host OS: $(cat /etc/os-release | grep PRETTY_NAME | cut -d= -f2 | tr -d '\"')"

    # Check if we're in Arch chroot already
    if in_arch_chroot; then
        log_info "Running inside Arch Linux - using native tools"
        NATIVE_BUILD=true
    else
        log_info "Running on non-Arch system - will use Arch bootstrap"
        NATIVE_BUILD=false
    fi

    # Check dependencies for native build
    if [[ "${NATIVE_BUILD}" == true ]]; then
        local deps=(mkarchiso repo-add gpg makepkg)
        for dep in "${deps[@]}"; do
            if ! command -v "$dep" &>/dev/null; then
                log_error "Required dependency not found: $dep"
                exit 1
            fi
        done

        # Check if running as root (required for mkarchiso)
        if [[ $EUID -ne 0 ]]; then
            log_warn "Not running as root. mkarchiso requires root privileges."
            log_warn "You may be prompted for sudo password."
        fi
    fi

    # Trap cleanup
    trap cleanup_bootstrap EXIT

    clean_build

    if [[ "${NATIVE_BUILD}" == true ]]; then
        # Native Arch build
        build_all_packages_native
        create_repo_native
        prepare_archiso
        build_iso_native
    else
        # Bootstrap build
        setup_arch_bootstrap
        build_all_packages
        create_repo
        prepare_archiso
        build_iso
    fi

    log_success "Build completed successfully!"
    log_info "ISO location: ${ISO_DIR}"
    ls -la "${ISO_DIR}"/*.iso 2>/dev/null || true
}

# Native build functions (when running on Arch)
# quickshell is installed from CachyOS binary repo (quickshell-git)
build_all_packages_native() {
    log_info "Building all packages natively..."

    local packages=(
        "serpantinum"
        "serpantinum-gamma"
        "serpantinum-audio"
        "serpantinum-core"
        "yay"
    )

    for pkg in "${packages[@]}"; do
        if [[ -d "${PACKAGES_DIR}/${pkg}" ]]; then
            log_info "Building package: ${pkg}"
            cd "${PACKAGES_DIR}/${pkg}"
            makepkg -s --noconfirm --skippgpcheck
            # Copy built packages to repo
            local built_pkgs=(*.pkg.tar.zst)
            for pkg_file in "${built_pkgs[@]}"; do
                if [[ -f "${pkg_file}" ]]; then
                    cp "${pkg_file}" "${REPO_DIR}/"
                    log_success "Copied ${pkg_file} to repository"
                fi
            done
        else
            log_warn "Package directory not found: ${PACKAGES_DIR}/${pkg}"
        fi
    done
}

create_repo_native() {
    log_info "Creating local package repository..."
    cd "${REPO_DIR}"
    repo-add "${REPO_NAME}.db.tar.gz" *.pkg.tar.zst

    if [[ -n "${GPG_KEY}" ]]; then
        gpg --detach-sign --use-agent "${REPO_NAME}.db.tar.gz"
        gpg --detach-sign --use-agent "${REPO_NAME}.files.tar.gz"
        for pkg in *.pkg.tar.zst; do
            gpg --detach-sign --use-agent "$pkg"
        done
    fi
    log_success "Repository created at ${REPO_DIR}"
}

build_iso_native() {
    log_info "Building ISO with mkarchiso (native)..."

    local work_dir="${BUILD_DIR}/work"
    local out_dir="${ISO_DIR}"

    mkdir -p "${work_dir}" "${out_dir}"

    sudo mkarchiso -v -w "${work_dir}" -o "${out_dir}" "${ARCHISO_PROFILE}"

    local iso_file=$(find "${out_dir}" -name "*.iso" -type f | head -1)

    if [[ -n "$iso_file" && -f "$iso_file" ]]; then
        log_success "ISO built successfully: ${iso_file}"

        if [[ -n "${GPG_KEY}" ]]; then
            gpg --detach-sign --use-agent "${iso_file}"
            log_success "ISO signed"
        fi

        sha256sum "${iso_file}" > "${iso_file}.sha256sum"
        log_success "SHA256 checksum generated"
    else
        log_error "ISO build failed - no ISO file found"
        return 1
    fi
}

# Run main if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi