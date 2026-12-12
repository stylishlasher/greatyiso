# GreatyISO

> Arch-based Linux distribution with pre-configured desktop environments, Calamares installer, and Serpantinum shell.
> Built as a hybrid of Arch Linux, CachyOS, and EndeavourOS concepts.

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL_3.0-blue.svg)](LICENSE)
[![Arch Linux](https://img.shields.io/badge/Base-Arch_Linux-1793D1?logo=archlinux&logoColor=white)]()
[![CachyOS](https://img.shields.io/badge/Kernel-CachyOS-5898E2)]()

---

## Overview

GreatyISO is a local Arch-based distribution featuring:
- **Calamares installer** with 16 modules for guided installation
- **7 Desktop Environments / Window Managers** pre-configured
- **Serpantinum shell** (core, gamma, audio daemons) for Wayland compositors
- **CachyOS binary repositories** for optimized kernels and packages
- **Bootstrap-based build** supporting non-Arch hosts (Void Linux, etc.)

## Supported Desktop Environments

| Type | Environments |
|------|-------------|
| **Desktop Environments** | KDE Plasma (default live), XFCE |
| **Wayland Compositors** | Hyprland, Sway, Niri, Mangowm, Umbriel |

All Wayland compositors include optional **Serpantinum shell** installation with compositor-specific configurations.

## Calamares Installer Modules (16 Steps)

1. **Hardware Check** — CPU/RAM/GPU/Disk assessment with DE/WM suitability verdict
2. **Partitioning** — Manual, alongside, replace, wipe modes
   - **ext4**: no swap / with swap (auto-sized) / with hibernation (RAM + reserve)
   - **btrfs**: same swap options + auto subvolumes (`@`, `@home`, `@cache`, `@log`, `@snapshots`) + snapper/timeshift + grub-btrfs
3. **Bootloader** — GRUB only (no systemd-boot/rEFInd)
4. **Kernel Selection** — `linux`, `linux-cachyos`, `linux-lts`, `linux-zen` with GRUB ordering
5. **NVIDIA Drivers** — Auto-detect + proprietary/open variants (`nvidia-dkms`, `nvidia-open-dkms`)
6. **Desktop Environment** — KDE Plasma, XFCE, Hyprland, Sway, Niri, Mangowm, Umbriel (+ Serpantinum shell checkbox)
7. **Terminal** — `foot`, `kitty`, `ghostty`, `alacritty` (auto-configured in WM/DE bindings)
8. **Cursor Theme** — `bibata-cursor-theme` (Modern/Original, Ice/Classic/Amber) applied globally
9. **Monitor** — Auto-detect max refresh rate (Hz) for all displays
10. **Shell** — `bash` (with plugins), `fish` (with plugins), `zsh` (with plugins) + Starship/Tide/Powerlevel10k
11. **Fastfetch** — Minimal config with Arch/CachyOS/EndeavourOS logo, compact fields
12. **Firewall** — `ufw` or `firewalld` with service enabled
13. **AUR Helpers** — `yay` and `paru` pre-installed
14. **Software Selection** — Telegram, Discord/Vesktop, browsers (Helium/LibreWolf/Firefox), Spotify, Neovim + LazyVim
15. **Summary** — Review all choices
16. **Install** — Execute installation

## Serpantinum Shell

GreatyISO includes a rewritten, non-interactive version of **Serpantinum** (AGPL-3.0):

| Package | Description |
|---------|-------------|
| `serpantinum-core` | Core Wayland daemon (DBus service) |
| `serpantinum-gamma` | Display temperature/brightness/gamma control (Rust) |
| `serpantinum-audio` | PipeWire audio daemon with DSP (C++) |
| `serpantinum` | Main scripts, configs, compositor presets, Calamares integration |

- **Upstream sources**: `upstream/serpantinum`, `upstream/serpantinum-gamma`, `upstream/serpantinum-audio`
- **Local PKGBUILDs**: `packages/serpantinum*/` (built via `makepkg` in chroot)
- **Non-interactive installer**: `serpantinum-greatyiso-install` (CLI flags / Calamares config)

## Building the ISO

### On Arch Linux (Native)
```bash
# Install dependencies
sudo pacman -S base-devel git archiso

# Clone and build
git clone https://github.com/stylishlasher/greatyiso
cd greatyiso
./scripts/build.sh
```

### On Void Linux / Non-Arch (Bootstrap Chroot)
```bash
# Install bootstrap dependencies
sudo xbps-install -Sy zstd rsync curl

# Clone and build (uses cached bootstrap at /var/cache/greatyiso-bootstrap)
git clone https://github.com/stylishlasher/greatyiso
cd greatyiso
echo "your_sudo_password" | sudo -S ./scripts/build.sh
```

**Build Process:**
1. Downloads/updates Arch bootstrap at `/var/cache/greatyiso-bootstrap` (cached across runs)
2. Configures pacman with CachyOS repo (linux-cachyos kernel, quickshell-git, paru, bibata-cursor-theme)
3. Builds local packages in dependency order:
   - `serpantinum-core` → `serpantinum-gamma` → `serpantinum-audio` → `yay` → `serpantinum`
4. Creates local repository (`greatyiso.db.tar.gz`)
5. Prepares archiso profile with local repo + CachyOS repo
6. Runs `mkarchiso` inside chroot
7. Outputs ISO to `build/iso/greatyiso-YYYY.MM.DD-x86_64.iso`

**Output**: `build/iso/greatyiso-<date>-x86_64.iso` (~6.5 GB)

## Repository Structure

```
greatyiso/
├── archiso/profile/          # Archiso profile (packages.x86_64, pacman.conf, airootfs, bootloader)
├── calamares/modules/        # 16 Calamares modules (hardwarecheck → finished)
├── packages/                 # Local PKGBUILDs
│   ├── serpantinum/
│   ├── serpantinum-core/
│   ├── serpantinum-gamma/
│   ├── serpantinum-audio/
│   └── yay/
├── upstream/                 # Serpantinum upstream sources (git submodules)
│   ├── serpantinum/
│   ├── serpantinum-gamma/
│   └── serpantinum-audio/
├── scripts/
│   └── build.sh             # Main build script (bootstrap + chroot + mkarchiso)
├── LICENSE                  # GNU AGPL-3.0
└── README.md
```

## License

**GNU AGPL-3.0-or-later** — All project files, forks, and rewritten scripts.

```
Copyright (C) 2026 Illia Miroshnichenko
```

Serpantinum components retain original copyrights per AGPL-3.0 requirements.

## Credits

- **Arch Linux** — Base distribution
- **CachyOS** — Optimized kernels, binary repositories
- **EndeavourOS** — Calamares modules reference
- **Serpantinum** (ilyamiro) — Wayland shell, gamma/audio daemons
- **Calamares** — Installer framework

---

*Built with ❤️ for the Arch community*