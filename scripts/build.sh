#!/usr/bin/env bash
# GreatyISO Build Script
# Builds local package repository and creates the Live ISO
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

# Configuration
REPO_NAME="greatyiso"
GPG_KEY=""  # Set to your GPG key ID for signing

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

# Clean build directory
clean_build() {
    log_info "Cleaning build directory..."
    rm -rf "${BUILD_DIR}"
    mkdir -p "${REPO_DIR}" "${ISO_DIR}"
}

# Build a single package
build_package() {
    local pkg_dir="$1"
    local pkg_name=$(basename "$pkg_dir")

    log_info "Building package: $pkg_name"

    cd "$pkg_dir"

    # Check if PKGBUILD exists
    if [[ ! -f "PKGBUILD" ]]; then
        log_error "PKGBUILD not found in $pkg_dir"
        return 1
    fi

    # Build package in clean chroot (using makechrootpkg) or locally
    if command -v makechrootpkg &>/dev/null; then
        # Use clean chroot build
        makechrootpkg -cur "${BUILD_DIR}/chroot" -- -s --noconfirm
    else
        # Local build (less clean but works)
        makepkg -s --noconfirm --skippgpcheck
    fi

    # Copy built packages to repo
    local built_pkgs=(*.pkg.tar.zst)
    for pkg in "${built_pkgs[@]}"; do
        if [[ -f "$pkg" ]]; then
            cp "$pkg" "${REPO_DIR}/"
            log_success "Copied $pkg to repository"
        fi
    done
}

# Build all packages
build_all_packages() {
    log_info "Building all packages..."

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

    cd "${REPO_DIR}"

    # Create repo database
    repo-add "${REPO_NAME}.db.tar.gz" *.pkg.tar.zst

    # Sign if GPG key is set
    if [[ -n "${GPG_KEY}" ]]; then
        gpg --detach-sign --use-agent "${REPO_NAME}.db.tar.gz"
        gpg --detach-sign --use-agent "${REPO_NAME}.files.tar.gz"
        for pkg in *.pkg.tar.zst; do
            gpg --detach-sign --use-agent "$pkg"
        done
    fi

    log_success "Repository created at ${REPO_DIR}"
}

# Prepare archiso profile with local repo
prepare_archiso() {
    log_info "Preparing archiso profile..."

    # Add local repo to pacman.conf in profile
    local pacman_conf="${ARCHISO_PROFILE}/airootfs/etc/pacman.conf"
    local repo_conf="${ARCHISO_PROFILE}/airootfs/etc/pacman.d/greatyiso-repo.conf"

    cat > "$repo_conf" <<EOF
[greatyiso]
SigLevel = Optional TrustAll
Server = file://${REPO_DIR}
EOF

    # Include in pacman.conf if not already present
    if ! grep -q "greatyiso-repo.conf" "$pacman_conf" 2>/dev/null; then
        echo "Include = /etc/pacman.d/greatyiso-repo.conf" >> "$pacman_conf"
    fi

    # Copy repo to airootfs for installation
    mkdir -p "${ARCHISO_PROFILE}/airootfs/var/cache/pacman/pkg"
    cp "${REPO_DIR}"/*.pkg.tar.zst "${ARCHISO_PROFILE}/airootfs/var/cache/pacman/pkg/" 2>/dev/null || true

    log_success "Archiso profile prepared"
}

# Build ISO using mkarchiso
build_iso() {
    log_info "Building ISO with mkarchiso..."

    local work_dir="${BUILD_DIR}/work"
    local out_dir="${ISO_DIR}"

    mkdir -p "$work_dir" "$out_dir"

    # Run mkarchiso
    sudo mkarchiso \
        -v \
        -w "$work_dir" \
        -o "$out_dir" \
        "$ARCHISO_PROFILE"

    # Find the built ISO
    local iso_file=$(find "$out_dir" -name "*.iso" -type f | head -1)

    if [[ -n "$iso_file" && -f "$iso_file" ]]; then
        log_success "ISO built successfully: $iso_file"

        # Sign ISO if GPG key is set
        if [[ -n "${GPG_KEY}" ]]; then
            gpg --detach-sign --use-agent "$iso_file"
            log_success "ISO signed"
        fi

        # Generate checksums
        sha256sum "$iso_file" > "${iso_file}.sha256sum"
        log_success "SHA256 checksum generated"
    else
        log_error "ISO build failed - no ISO file found"
        return 1
    fi
}

# Main build process
main() {
    log_info "Starting GreatyISO build process..."

    # Check dependencies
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

    clean_build
    build_all_packages
    create_repo
    prepare_archiso
    build_iso

    log_success "Build completed successfully!"
    log_info "ISO location: ${ISO_DIR}"
}

# Run main if script is executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi