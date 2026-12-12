#!/usr/bin/env bash
# GreatyISO Archiso Profile Definition
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

# Profile name
iso_name="greatyiso"
iso_label="GREATYISO_$(date +%Y%m)"
iso_publisher="GreatyISO <https://github.com/ilyamiro/greatyiso>"
iso_application="GreatyISO Live/Rescue CD"

# Architecture
arch="x86_64"

# Installation directory (used by mkarchiso for kernel/initramfs paths)
install_dir="arch"

# ISO version
iso_version="$(date +%Y.%m.%d)"

# Boot modes (using modern boot mode names from releng)
bootmodes=('bios.syslinux' 'uefi.systemd-boot')

# Packages are defined in packages.x86_64 file
# AUR packages (built separately and added to local repo)
aur_packages=(
    'helium-browser-bin'
    'librewolf-bin'
    'serpantinum'
    'serpantinum-gamma'
    'serpantinum-audio'
    'serpantinum-core'
    'quickshell'
    'yay'
    'paru'
    'bibata-cursor-theme'
    'linux-cachyos'
)

# Services to enable
services=(
    'NetworkManager'
    'sddm'
    'bluetooth'
    'cups'
    'tlp'
    'thermald'
    'systemd-timesyncd'
    'systemd-resolved'
    'fstrim.timer'
    'pipewire'
    'wireplumber'
)

# pacman.conf path
pacman_conf="/etc/pacman.conf"

# File permissions for specific files in the ISO
file_permissions=(
    ["/usr/local/bin/greatyiso-setup-wizard"]="0:0:755"
)

# Environment variables
export ISO_NAME="${iso_name}"
export ISO_LABEL="${iso_label}"
export ISO_PUBLISHER="${iso_publisher}"
export ISO_APPLICATION="${iso_application}"
export ARCH="${arch}"
export ISO_VERSION="${iso_version}"