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

# ISO version
iso_version="$(date +%Y.%m.%d)"

# Boot modes
bootmodes=('bios.syslinux.mbr' 'bios.syslinux.eltorito' 'uefi-x64.systemd-boot.esp' 'uefi-x64.systemd-boot.eltorito')

# Packages to install in the live environment
packages=(
    # Base system
    'base' 'linux' 'linux-firmware' 'linux-headers'
    'systemd' 'systemd-sysvcompat'

    # Bootloader
    'grub' 'efibootmgr' 'os-prober' 'syslinux'

    # Filesystems
    'btrfs-progs' 'dosfstools' 'e2fsprogs' 'f2fs-tools' 'jfsutils' 'nilfs-utils' 'reiserfsprogs' 'xfsprogs'
    'parted' 'gptfdisk' 'gdisk' 'fdisk' 'lsblk' 'cryptsetup' 'lvm2' 'mdadm'

    # Network
    'networkmanager' 'network-manager-applet' 'nm-connection-editor' 'modemmanager' 'usb_modeswitch' 'ppp' 'rp-pppoe' 'dhclient' 'dnsmasq' 'openresolv' 'iproute2' 'inetutils' 'bind' 'whois' 'traceroute' 'mtr' 'nmap' 'wireguard-tools'

    # Graphics
    'mesa' 'vulkan-icd-loader' 'vulkan-radeon' 'vulkan-intel' 'vulkan-nouveau' 'vulkan-mesa-layers' 'libva-mesa-driver' 'mesa-vdpau' 'xf86-video-amdgpu' 'xf86-video-ati' 'xf86-video-intel' 'xf86-video-nouveau' 'xf86-video-vmware' 'xf86-video-vesa' 'xf86-video-fbdev'

    # KDE Plasma (default DE for live session)
    'plasma-meta' 'konsole' 'dolphin' 'kate' 'kde-system-meta' 'sddm' 'plasma-wayland-session' 'plasma-workspace' 'plasma-desktop' 'kwin' 'kde-gtk-config' 'breeze-gtk' 'kdeplasma-addons' 'kgamma' 'kde-cli-tools' 'kinfocenter' 'kmenuedit' 'kscreen' 'ksystemstats' 'kwallet-pam' 'kwalletmanager' 'kwrited' 'oxygen' 'plasma-browser-integration' 'plasma-disks' 'plasma-firewall' 'plasma-integration' 'plasma-nm' 'plasma-pa' 'plasma-systemmonitor' 'plasma-thunderbolt' 'plasma-vault' 'plasma-welcome' 'plasma-workspace-wallpapers' 'powerdevil' 'print-manager' 'systemsettings' 'user-manager' 'xdg-desktop-portal-kde'

    # Display manager
    'sddm' 'sddm-kcm'

    # Wayland
    'wayland' 'wayland-protocols' 'qt5-wayland' 'qt6-wayland' 'xdg-desktop-portal' 'xdg-desktop-portal-kde' 'xdg-desktop-portal-gtk'

    # Audio
    'pipewire' 'wireplumber' 'pipewire-pulse' 'pipewire-alsa' 'pipewire-jack' 'libpipewire' 'gst-plugin-pipewire' 'alsa-utils' 'pavucontrol' 'pamixer' 'playerctl'

    # Input
    'libinput' 'xorg-xinput' 'xorg-xset' 'xorg-xrandr' 'xorg-setxkbmap' 'xorg-xmodmap'

    # Fonts
    'noto-fonts' 'noto-fonts-cjk' 'noto-fonts-emoji' 'noto-fonts-extra' 'ttf-dejavu' 'ttf-liberation' 'ttf-font-awesome' 'ttf-jetbrains-mono' 'ttf-nerd-fonts-symbols' 'ttf-nerd-fonts-symbols-mono' 'adobe-source-code-pro-fonts' 'adobe-source-sans-fonts' 'adobe-source-serif-fonts' 'cantarell-fonts' 'inter-font'

    # Terminals
    'foot' 'kitty' 'ghostty' 'alacritty'

    # System tools
    'htop' 'btop' 'fastfetch' 'eza' 'bat' 'fd' 'ripgrep' 'zoxide' 'fzf' 'jq' 'yq' 'curl' 'wget' 'rsync' 'git' 'vim' 'nano' 'micro' 'less' 'man-db' 'man-pages' 'which' 'sudo' 'polkit' 'accountsservice' 'hwdetect' 'pciutils' 'usbutils' 'dmidecode' 'lshw' 'smartmontools' 'hdparm' 'nvme-cli' 'udiskie' 'udisks2' 'gvfs' 'gvfs-mtp' 'gvfs-gphoto2' 'gvfs-smb' 'gvfs-nfs' 'gvfs-afc' 'thunar-archive-plugin' 'file-roller' 'ark' 'unzip' 'p7zip' 'unrar' 'tar' 'gzip' 'bzip2' 'xz' 'zstd' 'lz4' 'lzo'

    # Network tools
    'firefox' 'thunderbird' 'telegram-desktop' 'vesktop' 'spotify' 'spotify-launcher'

    # AUR helpers
    'yay' 'paru'

    # Cursor theme
    'bibata-cursor-theme'

    # Development
    'neovim' 'lazygit' 'lazydocker' 'docker' 'docker-compose' 'podman' 'buildah' 'skopeo'

    # Printing
    'cups' 'cups-pdf' 'system-config-printer' 'ghostscript' 'gutenprint' 'foomatic-db' 'foomatic-db-engine' 'foomatic-db-nonfree' 'foomatic-db-ppds'

    # Bluetooth
    'bluez' 'bluez-utils' 'bluedevil' 'bluez-hid2hci' 'bluez-plugins' 'bluez-libs' 'bluez-cups' 'pulseaudio-bluetooth'

    # Power management
    'tlp' 'tlp-rdw' 'powertop' 'thermald' 'acpid' 'upower'

    # Virtualization
    'qemu' 'libvirt' 'virt-manager' 'virt-viewer' 'dnsmasq' 'ebtables' 'iptables-nft' 'bridge-utils' 'openbsd-netcat' 'vde2' 'edk2-ovmf' 'swtpm'

    # Documentation
    'arch-wiki-docs' 'arch-wiki-lite'

    # GreatyISO packages
    'serpantinum' 'serpantinum-gamma' 'serpantinum-audio' 'serpantinum-core' 'quickshell'

    # Calamares
    'calamares' 'calamares-git'
)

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

# Environment variables
export ISO_NAME="${iso_name}"
export ISO_LABEL="${iso_label}"
export ISO_PUBLISHER="${iso_publisher}"
export ISO_APPLICATION="${iso_application}"
export ARCH="${arch}"
export ISO_VERSION="${iso_version}"