#!/usr/bin/env bash
# GreatyISO Build Script
# Builds local package repository and creates the Live ISO
# Supports building from Void Linux using Arch bootstrap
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
BOOTSTRAP_DIR="${BUILD_DIR}/arch-bootstrap"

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

# Setup Arch bootstrap environment
setup_arch_bootstrap() {
    log_info "Setting up Arch Linux bootstrap environment..."

    mkdir -p "${BOOTSTRAP_DIR}"
    cd "${BOOTSTRAP_DIR}"

    if [[ ! -f "archlinux-bootstrap-x86_64.tar.zst" ]]; then
        log_info "Downloading Arch bootstrap..."
        curl -L -o "archlinux-bootstrap-x86_64.tar.zst" "${BOOTSTRAP_URL}"
    fi

    if [[ ! -d "root.x86_64" ]]; then
        log_info "Extracting Arch bootstrap..."
        tar -xpf "archlinux-bootstrap-x86_64.tar.zst"
    fi

    # Copy project files to bootstrap
    log_info "Copying project files to bootstrap..."
    mkdir -p "root.x86_64/greatyiso"
    rsync -a --exclude='build' --exclude='upstream/.git' "${PROJECT_ROOT}/" "root.x86_64/greatyiso/"

    # Configure pacman in bootstrap
    log_info "Configuring pacman in bootstrap..."
    cat > "root.x86_64/etc/pacman.d/mirrorlist" <<EOF
Server = ${ARCH_MIRROR}/\$repo/os/\$arch
Server = https://mirror.rackspace.com/archlinux/\$repo/os/\$arch
Server = https://mirrors.edge.kernel.org/archlinux/\$repo/os/\$arch
EOF

    # Initialize keyring
    log_info "Initializing pacman keyring..."
    arch-chroot "root.x86_64" pacman-key --init
    arch-chroot "root.x86_64" pacman-key --populate archlinux

    # Update bootstrap
    log_info "Updating bootstrap packages..."
    arch-chroot "root.x86_64" pacman -Syu --noconfirm

    # Install build dependencies
    log_info "Installing build dependencies..."
    arch-chroot "root.x86_64" pacman -S --noconfirm base-devel git archiso python-pyside6 python-pyqt6 qt6-base

    log_success "Arch bootstrap ready at ${BOOTSTRAP_DIR}/root.x86_64"
}

# Run command in Arch chroot
run_in_chroot() {
    arch-chroot "${BOOTSTRAP_DIR}/root.x86_64" /bin/bash -c "$*"
}

# Build a single package
build_package() {
    local pkg_dir="$1"
    local pkg_name=$(basename "$pkg_dir")

    log_info "Building package: $pkg_name"

    # Copy package directory to chroot
    local chroot_pkg_dir="/greatyiso/packages/${pkg_name}"
    run_in_chroot "mkdir -p ${chroot_pkg_dir}"
    run_in_chroot "rsync -a ${chroot_pkg_dir}/ ${chroot_pkg_dir}/" 2>/dev/null || true

    # Actually copy the package files
    run_in_chroot "rm -rf ${chroot_pkg_dir}"
    run_in_chroot "mkdir -p ${chroot_pkg_dir}"
    # We need to copy from the host
    tar -C "${PACKAGES_DIR}" -cf - "${pkg_name}" | run_in_chroot "tar -C /greatyiso/packages -xf -"

    # Build package in chroot
    run_in_chroot "cd ${chroot_pkg_dir} && makepkg -s --noconfirm --skippgpcheck"

    # Copy built packages to repo
    local built_pkgs=$(run_in_chroot "ls ${chroot_pkg_dir}/*.pkg.tar.zst 2>/dev/null || true")
    for pkg in ${built_pkgs}; do
        if [[ -n "$pkg" ]]; then
            run_in_chroot "cp ${pkg} /greatyiso/build/repo/"
            log_success "Copied $(basename ${pkg}) to repository"
        fi
    done
}

# Build all packages
build_all_packages() {
    log_info "Building all packages in Arch chroot..."

    local packages=(
        "serpantinum"
        "serpantinum-gamma"
        "serpantinum-audio"
        "yay"
        "paru"
        "linux-cachyos"
        "bibata-cursor-theme"
    )

    for pkg in "${packages[@]}"; do
        if [[ -d "${PACKAGES_DIR}/${pkg}" ]]; then
            build_package "${PACKAGES_DIR}/${pkg}"
        else
            log_warn "Package directory not found: ${PACKAGES_DIR}/${pkg}"
        fi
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

    # Copy repo to airootfs for installation
    mkdir -p "${ARCHISO_PROFILE}/airootfs/var/cache/pacman/pkg"
    run_in_chroot "cp /greatyiso/build/repo/*.pkg.tar.zst /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    # Copy repo database
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.db.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true
    run_in_chroot "cp /greatyiso/build/repo/${REPO_NAME}.files.tar.gz /greatyiso/archiso/profile/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    log_success "Archiso profile prepared"
}

# Build ISO using mkarchiso
build_iso() {
    log_info "Building ISO with mkarchiso..."

    local work_dir="${BUILD_DIR}/work"
    local out_dir="${ISO_DIR}"

    run_in_chroot "mkdir -p ${work_dir} ${out_dir}"

    # Run mkarchiso
    run_in_chroot "mkarchiso -v -w ${work_dir} -o ${out_dir} /greatyiso/archiso/profile"

    # Find the built ISO
    local iso_file=$(run_in_chroot "find ${out_dir} -name '*.iso' -type f | head -1")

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

# Clean build directory
clean_build() {
    log_info "Cleaning build directory..."
    rm -rf "${BUILD_DIR}"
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

    clean_build

    if [[ "${NATIVE_BUILD}" == true ]]; then
        # Native Arch build
        build_all_packages_native
        create_repo_native
        prepare_archiso
        build_iso_native
    else:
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
build_all_packages_native() {
    log_info "Building all packages natively..."

    local packages=(
        "serpantinum"
        "serpantinum-gamma"
        "serpantinum-audio"
        "yay"
        "paru"
        "linux-cachyos"
        "bibata-cursor-theme"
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