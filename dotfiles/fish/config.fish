# GreatyISO Fish Configuration
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

# Enable vi key bindings
fish_vi_key_bindings

# Modern tool replacements
if type -q eza
    alias ls 'eza --icons --group-directories-first'
    alias ll 'eza -alF --icons --group-directories-first'
    alias la 'eza -A --icons --group-directories-first'
    alias lt 'eza --tree --icons --group-directories-first'
end

if type -q bat
    alias cat 'bat --style=plain --paging=never'
    alias less 'bat --paging=always'
end

if type -q fd
    alias find 'fd'
end

if type -q rg
    alias grep 'rg'
end

# Git aliases
alias gs 'git status'
alias ga 'git add'
alias gc 'git commit'
alias gp 'git push'
alias gl 'git log --oneline -10'
alias gd 'git diff'

# System aliases
alias update 'sudo pacman -Syu'
alias install 'sudo pacman -S'
alias remove 'sudo pacman -Rns'
alias search 'pacman -Ss'
alias orphans 'pacman -Qtdq'

# AUR helpers
if type -q yay
    alias yay 'yay --aur'
    alias yays 'yay -Ss'
    alias yaya 'yay -S'
end

if type -q paru
    alias paru 'paru --aur'
    alias paruS 'paru -Ss'
    alias parua 'paru -S'
end

# Directory navigation with zoxide
if type -q zoxide
    zoxide init fish | source
    alias cd 'z'
end

# FZF integration
if type -q fzf
    source /usr/share/fzf/key-bindings.fish
    source /usr/share/fzf/completion.fish
end

# Starship prompt
if type -q starship
    starship init fish | source
end

# Tide prompt (alternative to starship for fish)
if type -q tide
    tide configure --auto --style=Lean --prompt_colors='True' --classic_prompt_color=0 --show_time='No' --lean_prompt_height='One' --prompt_connection='Disconnected' --prompt_spacing='Sparse' --icons='Many' --transient=Yes
end

# Fastfetch on startup (only in interactive shells)
if type -q fastfetch
    if status is-interactive
        fastfetch
    end
end

# Path
set -gx PATH $HOME/.local/bin $PATH

# Editor
set -gx EDITOR nvim
set -gx VISUAL nvim

# Pager
set -gx PAGER less
set -gx LESS '-R -i -M -x4'

# Locale
set -gx LANG en_US.UTF-8
set -gx LC_ALL en_US.UTF-8

# GTK/Qt theme
set -gx GTK_THEME Adwaita:dark
set -gx QT_QPA_PLATFORMTHEME qt5ct

# Wayland
set -gx MOZ_ENABLE_WAYLAND 1
set -gx QT_QPA_PLATFORM wayland
set -gx SDL_VIDEODRIVER wayland
set -gx _JAVA_AWT_WM_NONREPARENTING 1

# Fish options
set fish_greeting ""
set fish_color_autosuggestion 555
set fish_color_command 00ffff
set fish_color_comment 888
set fish_color_match 00ffff
set fish_color_param 00ffff
set fish_color_quote 00ffff
set fish_color_redirection 00ffff
set fish_color_end 00ffff
set fish_color_error ff0000
set fish_color_cancel ff0000
set fish_color_search_match --background=00ffff
set fish_color_selection --background=00ffff
set fish_color_operator 00ffff
set fish_color_escape 00ffff
set fish_color_cwd 00ffff
set fish_color_cwd_root ff0000
set fish_color_user ff0000
set fish_color_host 00ffff
set fish_color_cancel -r