# GreatyISO - Arch-based Linux Distribution

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL%203.0-blue.svg)](LICENSE)
[![Arch Linux](https://img.shields.io/badge/Base-Arch%20Linux-1793D1.svg)](https://archlinux.org)
[![Calamares](https://img.shields.io/badge/Installer-Calamares-0D74B5.svg)](https://calamares.io)

GreatyISO is a modern, Arch-based Linux distribution inspired by Omarchy and FurrOS. It provides a clean Arch Linux experience with a user-friendly graphical installer (Calamares) and pre-configured desktop environments.

## Features

### 🎯 Core Philosophy
- **Pure Arch**: Based on Arch Linux with no downstream modifications to core packages
- **Graphical Installer**: Calamares-based installer with comprehensive hardware detection
- **Multiple Desktop Environments**: KDE Plasma (default), XFCE, and Wayland compositors
- **Modern Tooling**: Pre-configured with modern CLI tools (eza, bat, fd, ripgrep, zoxide, fzf)

### 🖥️ Desktop Environments
| Environment | Type | Description |
|-------------|------|-------------|
| **KDE Plasma** | DE | Feature-rich, customizable (default) |
| **XFCE** | DE | Lightweight, traditional desktop |
| **Hyprland** | WM | Dynamic tiling Wayland compositor |
| **Niri** | WM | Scrollable-tiling Wayland compositor |
| **Mangowm** | WM | Minimalist Rust-based Wayland compositor |
| **Umbriel** | WM | Lightweight dynamic tiling Wayland compositor |

### 🐚 Serpantinum Shell
All Wayland compositors support the optional **Serpantinum Shell** - a beautiful, feature-rich shell built with QuickShell providing:
- Dynamic workspaces with animations
- System monitoring widgets
- Media controls
- Notification center
- Quick settings panel

### ⚙️ Installer Features (Calamares)
1. **Hardware Assessment** - CPU/RAM/GPU analysis with DE/WM recommendations
2. **Smart Partitioning** - ext4/btrfs with automatic subvolumes, swap calculation
3. **Hibernation Support** - Automatic swap sizing (RAM + 2GB) with resume parameter
4. **Btrfs Snapshots** - Snapper + grub-btrfs + snap-pac integration
5. **Kernel Selection** - linux, linux-cachyos, linux-lts, linux-zen with boot priority
6. **NVIDIA Drivers** - Auto-detection with DKMS/Open/Proprietary options
7. **Terminal Selection** - foot, kitty, ghostty, alacritty with auto-configuration
8. **Cursor Themes** - Bibata variants (Modern/Original × Ice/Classic/Amber)
9. **Monitor Refresh Rate** - Auto-detect maximum Hz or manual selection
10. **Shell Selection** - bash/fish/zsh with Starship/Tide/Powerlevel10k prompts
11. **Fastfetch** - Minimal Arch-themed system info on shell startup
12. **Firewall** - ufw or firewalld with default rules
13. **Additional Software** - Telegram, Discord/Vesktop, browsers, Spotify, Neovim+LazyVim

### 📦 Pre-installed Packages
- **AUR Helpers**: yay, paru
- **Terminals**: foot, kitty, ghostty, alacritty
- **Editors**: Neovim (LazyVim), nano, micro
- **System Tools**: htop, btop, fastfetch, eza, bat, fd, ripgrep, zoxide, fzf
- **Development**: git, docker, podman, lazydocker, lazgit
- **Media**: Firefox, Thunderbird, Telegram, Vesktop, Spotify

## Building the ISO

### Prerequisites
- Arch Linux or Arch-based distribution
- Root/sudo access
- ~20GB free disk space

### Build Process
```bash
# Clone the repository
git clone https://github.com/ilyamiro/greatyiso
cd greatyiso

# Run the build script (requires sudo)
sudo ./scripts/build.sh
```

The build script will:
1. Create a clean build directory
2. Build all custom packages (serpantinum, serpantinum-gamma, serpantinum-audio, yay, paru, linux-cachyos, bibata-cursor-theme)
3. Create a local package repository
4. Prepare the archiso profile with the local repo
5. Build the ISO using mkarchiso

### Output
The resulting ISO will be in `build/iso/` with:
- `greatyiso-YYYY.MM.DD-x86_64.iso` - The bootable ISO
- `greatyiso-YYYY.MM.DD-x86_64.iso.sha256sum` - SHA256 checksum

## Project Structure

```
greatyiso/
├── AGENTS.md                 # Project specification
├── LICENSE                   # AGPL-3.0 license
├── README.md                 # This file
├── upstream/                 # Upstream source repositories
│   ├── serpantinum/
│   ├── serpantinum-gamma/
│   └── serpantinum-audio/
├── packages/                 # PKGBUILDs for custom packages
│   ├── serpantinum/
│   ├── serpantinum-gamma/
│   ├── serpantinum-audio/
│   ├── yay/
│   ├── paru/
│   ├── linux-cachyos/
│   └── bibata-cursor-theme/
├── dotfiles/                 # User configuration templates
│   ├── fastfetch/
│   ├── bash/
│   ├── fish/
│   ├── zsh/
│   ├── terminals/
│   ├── cursors/
│   ├── shell/
│   └── neovim/
├── calamares/                # Calamares installer configuration
│   ├── modules/             # Custom Calamares modules
│   ├── branding/            # GreatyISO branding
│   └── settings.conf        # Main Calamares settings
├── archiso/                  # Archiso profile for ISO building
│   └── profile/             # archiso profile definition
│       ├── airootfs/        # Live system root filesystem
│       ├── packages.x86_64  # Package list
│       ├── profiledef.sh    # Profile definition
│       └── pacman.conf      # Pacman configuration
└── scripts/                  # Build and utility scripts
    └── build.sh             # Main build script
```

## Customization

### Adding Packages
1. Add PKGBUILD to `packages/`
2. Add package name to `archiso/profile/packages.x86_64`
3. Rebuild with `./scripts/build.sh`

### Modifying Calamares Modules
Modules are in `calamares/modules/`. Each module has:
- `module.desc` - Module metadata and configuration
- `main.py` - Module implementation (PySide6/Qt)

### Changing Default Desktop
Edit `archiso/profile/packages.x86_64` to modify the default desktop environment packages.

## License

GreatyISO is licensed under the **GNU Affero General Public License v3.0** (AGPL-3.0). All upstream Serpantinum components retain their original copyright (C) 2026 Illia Miroshnichenko.

See [LICENSE](LICENSE) for full license text.

## Credits

- **Arch Linux** - The best Linux distribution
- **Calamares** - Universal installer framework
- **Serpantinum** - Beautiful Wayland shell (by Illia Miroshnichenko)
- **Omarchy/FurrOS** - Inspiration for the distribution concept
- **Catppuccin** - Beautiful color palette used throughout
- **All the amazing open-source projects** that make this possible

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with signed commits
4. Submit a pull request

All contributions must be licensed under AGPL-3.0 and maintain original copyright notices.

---

**GreatyISO** - *Pure Arch, Made Beautiful* 🌟