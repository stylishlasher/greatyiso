# GreatyISO Zsh Configuration
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

# Enable Powerlevel10k instant prompt
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

# Path
export PATH="$HOME/.local/bin:$PATH"

# Oh My Zsh path
export ZSH="$HOME/.oh-my-zsh"

# Theme
ZSH_THEME="powerlevel10k/powerlevel10k"

# Plugins
plugins=(
    git
    sudo
    archlinux
    systemd
    docker
    docker-compose
    kubectl
    fzf
    zoxide
    zsh-autosuggestions
    zsh-syntax-highlighting
    fast-syntax-highlighting
    zsh-history-substring-search
    you-should-use
    aliases
    command-not-found
    colored-man-pages
    colorize
    cp
    extract
    jsontools
    web-search
)

# Oh My Zsh
source $ZSH/oh-my-zsh.sh

# History settings
HISTSIZE=100000
SAVEHIST=100000
HISTFILE="$HOME/.zsh_history"
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_SAVE_NO_DUPS
setopt HIST_REDUCE_BLANKS
setopt INC_APPEND_HISTORY
setopt EXTENDED_HISTORY
setopt HIST_FIND_NO_DUPS
setopt HIST_IGNORE_SPACE

# Completion
autoload -Uz compinit
compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"

# Modern tool replacements
if command -v eza &>/dev/null; then
    alias ls='eza --icons --group-directories-first'
    alias ll='eza -alF --icons --group-directories-first'
    alias la='eza -A --icons --group-directories-first'
    alias lt='eza --tree --icons --group-directories-first'
fi

if command -v bat &>/dev/null; then
    alias cat='bat --style=plain --paging=never'
    alias less='bat --paging=always'
fi

if command -v fd &>/dev/null; then
    alias find='fd'
fi

if command -v rg &>/dev/null; then
    alias grep='rg'
fi

# Git aliases
alias gs='git status'
alias ga='git add'
alias gc='git commit'
alias gp='git push'
alias gl='git log --oneline -10'
alias gd='git diff'

# System aliases
alias update='sudo pacman -Syu'
alias install='sudo pacman -S'
alias remove='sudo pacman -Rns'
alias search='pacman -Ss'
alias orphans='pacman -Qtdq'

# AUR helpers
if command -v yay &>/dev/null; then
    alias yay='yay --aur'
    alias yays='yay -Ss'
    alias yaya='yay -S'
fi

if command -v paru &>/dev/null; then
    alias paru='paru --aur'
    alias paruS='paru -Ss'
    alias parua='paru -S'
fi

# Directory navigation
if command -v zoxide &>/dev/null; then
    eval "$(zoxide init zsh)"
    alias cd='z'
fi

# FZF integration
if command -v fzf &>/dev/null; then
    source /usr/share/fzf/key-bindings.zsh
    source /usr/share/fzf/completion.zsh
fi

# Key bindings
bindkey '^[[A' history-substring-search-up
bindkey '^[[B' history-substring-search-down
bindkey '^R' fzf-history-widget
bindkey '^T' fzf-file-widget
bindkey '^[[C' forward-word
bindkey '^[[D' backward-word

# Editor
export EDITOR=nvim
export VISUAL=nvim

# Pager
export PAGER=less
export LESS='-R -i -M -x4'

# Locale
export LANG=en_US.UTF-8
export LC_ALL=en_US.UTF-8

# GTK/Qt theme
export GTK_THEME=Adwaita:dark
export QT_QPA_PLATFORMTHEME=qt5ct

# Wayland
export MOZ_ENABLE_WAYLAND=1
export QT_QPA_PLATFORM=wayland
export SDL_VIDEODRIVER=wayland
export _JAVA_AWT_WM_NONREPARENTING=1

# Powerlevel10k configuration
if [[ -f ~/.p10k.zsh ]]; then
    source ~/.p10k.zsh
fi

# Fastfetch on startup
if command -v fastfetch &>/dev/null && [ -t 1 ]; then
    fastfetch
fi

# Enable correction
setopt CORRECT
setopt CORRECT_ALL

# Enable extended glob
setopt EXTENDED_GLOB

# Disable beep
unsetopt BEEP

# Auto cd
setopt AUTO_CD

# Pushd
setopt AUTO_PUSHD
setopt PUSHD_IGNORE_DUPS
setopt PUSHD_SILENT

# Directory stack
DIRSTACKSIZE=20