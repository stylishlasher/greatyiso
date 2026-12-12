# GreatyISO — Arch-based Linux Distribution

[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL%203.0-blue.svg)](LICENSE)
[![Arch Linux](https://img.shields.io/badge/Base-Arch%20Linux-1793D1.svg)](https://archlinux.org)
[![Calamares](https://img.shields.io/badge/Installer-Calamares-0D74B5.svg)](https://calamares.io)
[![License: AGPL-3.0](https://img.shields.io/badge/Derived%20from-Serpantinum-89b4fa.svg)](https://github.com/ilyamiro/serpantinum)

> **GreatyISO** — современный Arch-based дистрибутив, объединяющий лучшие идеи **Arch Linux**, **CachyOS** и **EndeavourOS** с удобным графическим установщиком и преднастроенными окружениями рабочего стола.

---

## 🎯 Концепция

GreatyISO создавался по принципу **Omarchy / FurrOS**: чистый Arch Linux + удобный графический установщик (Calamares) + преднастроенные среды (DE/WM) + современные утилиты «из коробки». Дистрибутив не меняет базовые пакеты Arch, а лишь собирает их в готовый к использованию Live ISO с полноценным установщиком.

---

## 🖥️ Поддерживаемые окружения (DE / WM)

| Окружение | Тип | Описание | Serpantinum Shell |
|-----------|-----|----------|-------------------|
| **KDE Plasma** | DE | Полноценный, красивый, настраиваемый DE (по умолчанию) | ❌ |
| **XFCE** | DE | Легкий, быстрый, классический DE | ❌ |
| **Hyprland** | WM | Динамический тайлинг с анимациями и eye-candy | ✅ |
| **Sway** | WM | i3-совместимый тайлинг Wayland-композитор | ✅ |
| **Niri** | WM | Скроллируемый тайлинг с уникальным workflow | ✅ |
| **Mangowm** | WM | Минималистичный тайлинг на Rust | ✅ |
| **Umbriel** | WM | Лёгкий динамический тайлинг | ✅ |

### 🐚 Serpantinum Shell (для Wayland-композиторов)
Переписанный **неинтерактивный** установщик Serpantinum (`greatyiso-install.sh`), вызываемый из Calamares. Для всех 4 Wayland-композиторов (Hyprland, Sway, Niri, Mangowm, Umbriel) доступна галочка **«Установить оболочку Serpantinum»**, которая автоматически:
- Разворачивает конфиги под выбранный терминал (`foot`, `kitty`, `ghostty`, `alacritty`)
- Применяет выбранную тему курсоров `bibata-cursor-theme` (6 вариантов: Modern/Original × Ice/Classic/Amber)
- Настраивает максимальную герцовку монитора (`output * mode auto @max` / `@144Hz` и т.д.)
- Включает `serpantinum-gamma` (wlr-gamma-control) и `serpantinum-audio` (PipeWire)

---

## ⚙️ Возможности установщика Calamares (16 модулей)

1. **Hardware Check** — анализ CPU/RAM/GPU/диска с вердиктом совместимости для каждого DE/WM (проценты + вердикт: *Отлично / Достаточно / Ниже рекомендуемого / Не рекомендуется*)
2. **Partition** — `ext4` / `btrfs` с subvolumes (`@`, `@home`, `@cache`, `@log`, `@snapshots`), умный расчет swap (оптимальный / под гибернацию = RAM + 2 GB), `snapper` + `grub-btrfs` + `snap-pac`
3. **Bootloader** — только **GRUB** (тема GreatyISO, `os-prober`, приоритет ядер)
4. **Kernel Selection** — `linux`, `linux-cachyos`, `linux-lts`, `linux-zen` (чекбоксы + drag-and-drop порядка в GRUB)
5. **NVIDIA Drivers** — авто-детект + выбор: `nvidia-dkms` (рекомендуется) / `nvidia-open-dkms` / `nvidia` + `nvidia_drm.modeset=1` + mkinitcpio hooks
6. **Desktop Environment** — 7 вариантов с карточками-описаниями + чекбокс Serpantinum Shell для Wayland
7. **Terminal** — `foot` / `kitty` / `ghostty` / `alacritty` (автозамена в конфигах DE/WM + Serpantinum)
8. **Cursor Theme** — `bibata-cursor-theme` (6 вариантов) с глобальным применением (GTK2/3/4, Qt5/6, X11, Wayland, SDDM)
9. **Monitor Refresh Rate** — авто-детект макс. Hz (`max`) или ручной выбор (60/75/120/144/165/240/custom) → прописывается в конфиги DE/WM
10. **Shell** — `bash` (Starship) / `fish` (Tide) / `zsh` (Powerlevel10k) + плагины (`fzf`, `zoxide`, `eza`, `bat`, `fd`, `rg`)
11. **Fastfetch Logo** — выбор логотипа: `arch` / `cachyos` / `endeavouros` (минималистичный конфиг: `user@host`, поля `os ker up pkg sh wm term mem`, палитра точек)
12. **Firewall** — `ufw` или `firewalld` с дефолтными правилами (SSH, DHCP, mDNS)
13. **Packages** — выбор софта: Telegram, Vesktop/Discord, Helium/LibreWolf/Firefox, Spotify, Neovim+LazyVim, Docker, утилиты (`htop`, `btop`, `eza`, `bat`, `fd`, `rg`, `zoxide`, `fzf`…)
14. **Users** — создание пользователя, группы (`wheel`, `video`, `audio`, `docker`, `libvirt`…), `sudo`, автологин (опционально)
15. **Summary** — итоговый экран с полным перечём выбранных опций
16. **Install / Finished** — прогресс-бар + пост-инсталл скрипты → перезагрузка/выключение

---

## 📦 Предустановленные пакеты

| Категория | Пакеты |
|-----------|--------|
| **AUR Helpers** | `yay`, `paru` |
| **Кернелы** | `linux`, `linux-cachyos` (из репозитория CachyOS), `linux-lts`, `linux-zen` |
| **Терминалы** | `foot`, `kitty`, `ghostty`, `alacritty` |
| **Курсоры** | `bibata-cursor-theme` (6 вариантов) |
| **Редакторы** | `neovim` (LazyVim), `nano`, `micro` |
| **Системные утилиты** | `htop`, `btop`, `fastfetch`, `eza`, `bat`, `fd`, `ripgrep`, `zoxide`, `fzf`, `jq`, `yq` |
| **Разработка** | `git`, `docker`, `docker-compose`, `podman`, `lazygit`, `lazydocker` |
| **Сеть** | `firefox`, `thunderbird`, `telegram-desktop`, `vesktop`, `spotify` |
| **Виртуализация** | `qemu`, `libvirt`, `virt-manager`, `virt-viewer` |
| **Serpantinum** | `serpantinum`, `serpantinum-gamma`, `serpantinum-audio`, `serpantinum-core`, `quickshell` |

---

## 🏗️ Сборка ISO

### На Arch Linux (нативно)
```bash
sudo ./scripts/build.sh
```

### На Void Linux (и других) — через Arch Bootstrap
```bash
sudo ./scripts/build.sh
```
Скрипт автоматически:
1. Скачивает `archlinux-bootstrap-x86_64.tar.zst`
2. Делает `mount --bind` на bootstrap-директорию (чтобы `pacman` видел её как `/`)
3. Отключает `CheckSpace` в `pacman.conf` bootstrap
4. Инициализирует keyring, ставит `base-devel git archiso` + зависимости
5. Собирает все кастомные пакеты (`serpantinum*`, `yay`, `paru`, `bibata-cursor-theme`) внутри чрута
6. Подключает бинарный репозиторий **CachyOS** для `linux-cachyos` (без компиляции ядра!)
6. Создаёт локальный репозиторий и запускает `mkarchiso`

> **Важно:** для работы `arch-chroot` на Void Linux требуется пакет `arch-install-scripts` (`xbps-install -S arch-install-scripts`).

### Результат
```
build/iso/greatyiso-YYYY.MM.DD-x86_64.iso
build/iso/greatyiso-YYYY.MM.DD-x86_64.iso.sha256sum
```

---

## 📁 Структура проекта

```
greatyiso/
├── AGENTS.md                    # Спецификация проекта
├── LICENSE                      # GNU AGPL-3.0
├── README.md                    # Этот файл
├── .gitignore
├── .gitmodules                  # Submodules: serpantinum*
├── upstream/                    # Submodules (serpantinum, serpantinum-gamma, serpantinum-audio)
├── packages/                    # PKGBUILDs кастомных пакетов
│   ├── serpantinum/             # + greatyiso-install.sh (неинтерактивный)
│   ├── serpantinum-gamma/
│   ├── serpantinum-audio/
│   ├── yay/
│   ├── paru/
│   ├── linux-cachyos/           # Только мета-PKGBUILD (бинарный из CachyOS)
│   └── bibata-cursor-theme/
├── dotfiles/                    # Шаблоны конфигов для /etc/skel
├── calamares/                   # 16 модулей Calamares (Python/Qt)
│   ├── modules/
│   ├── branding/
│   └── settings.conf
├── archiso/
│   └── profile/                 # Профиль archiso (airootfs, packages.x86_64, pacman.conf)
└── scripts/
    └── build.sh                 # Главный скрипт сборки
```

---

## ⚖️ Лицензия

Весь проект (включая форки и переписанные скрипты) распространяется строго под **GNU AGPL-3.0** (файл `LICENSE` в корне).

**Важно:** При модификации компонентов **Serpantinum** (`upstream/serpantinum*`) обязательно сохраняются оригинальные копирайты:
```
Copyright (C) 2026 Illia Miroshnichenko
```

---

## 🔗 Полезные ссылки

- [Serpantinum (upstream)](https://github.com/ilyamiro/serpantinum) — оригинальный проект оболочки
- [CachyOS](https://cachyos.org/) — оптимизированные ядра и репозиторий
- [Calamares](https://calamares.io/) — фреймворк установщика
- [Arch Linux](https://archlinux.org/) — базовый дистрибутив