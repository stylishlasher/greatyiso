#!/usr/bin/env bash
# GreatyISO Serpantinum Non-Interactive Installer
# This script is called from Calamares with CLI arguments to deploy Serpantinum configs
# without any interactive prompts.
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

set -euo pipefail

# Default values
COMPOSITORS=()
TERMINAL="foot"
CURSOR_THEME="Bibata-Modern-Ice"
CURSOR_SIZE=24
MONITOR_REFRESH_RATE="max"
ENABLE_SERPANTINUM_SHELL=true
TARGET_USER="${SUDO_USER:-$USER}"
TARGET_HOME=$(getent passwd "$TARGET_USER" | cut -d: -f6)
XDG_CONFIG_HOME="${TARGET_HOME}/.config"
XDG_DATA_HOME="${TARGET_HOME}/.local/share"
XDG_STATE_HOME="${TARGET_HOME}/.local/state"
SERPANTINUM_SHARE="/usr/share/serpantinum"
SERPANTINUM_LIBEXEC="/usr/lib/serpantinum"
DRY_RUN=false
VERBOSE=false

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

GreatyISO Serpantinum Non-Interactive Installer

OPTIONS:
    --compositors LIST        Comma-separated list of compositors to configure
                              (hyprland,niri,sway,mangowm,umbriel)
    --terminal TERMINAL       Terminal emulator (foot,kitty,ghostty,alacritty)
    --cursor-theme THEME      Bibata cursor theme variant
                              (Bibata-Modern-Ice, Bibata-Modern-Classic, Bibata-Modern-Amber,
                               Bibata-Original-Ice, Bibata-Original-Classic, Bibata-Original-Amber)
    --cursor-size SIZE        Cursor size (default: 24)
    --refresh-rate RATE       Monitor refresh rate: "max" or specific Hz (e.g., "144")
    --enable-shell BOOL       Enable Serpantinum shell for Wayland compositors (true/false)
    --target-user USER        Target user (default: current user)
    --dry-run                 Show what would be done without making changes
    --verbose                 Verbose output
    -h, --help                Show this help

EXAMPLES:
    $0 --compositors hyprland,niri,sway --terminal kitty --cursor-theme Bibata-Modern-Ice --refresh-rate max
    $0 --compositors sway --terminal foot --cursor-theme Bibata-Original-Classic --refresh-rate 144 --enable-shell false

EOF
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --compositors)
                IFS=',' read -ra COMPOSITORS <<< "$2"
                shift 2
                ;;
            --terminal)
                TERMINAL="$2"
                shift 2
                ;;
            --cursor-theme)
                CURSOR_THEME="$2"
                shift 2
                ;;
            --cursor-size)
                CURSOR_SIZE="$2"
                shift 2
                ;;
            --refresh-rate)
                MONITOR_REFRESH_RATE="$2"
                shift 2
                ;;
            --enable-shell)
                ENABLE_SERPANTINUM_SHELL="$2"
                shift 2
                ;;
            --target-user)
                TARGET_USER="$2"
                TARGET_HOME=$(getent passwd "$TARGET_USER" | cut -d: -f6)
                XDG_CONFIG_HOME="${TARGET_HOME}/.config"
                XDG_DATA_HOME="${TARGET_HOME}/.local/share"
                XDG_STATE_HOME="${TARGET_HOME}/.local/state"
                shift 2
                ;;
            --dry-run)
                DRY_RUN=true
                shift
                ;;
            --verbose)
                VERBOSE=true
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                usage
                exit 1
                ;;
        esac
    done

    # Validate compositors
    local valid_compositors=("hyprland" "niri" "sway" "mangowm" "umbriel")
    for comp in "${COMPOSITORS[@]}"; do
        local valid=false
        for vcomp in "${valid_compositors[@]}"; do
            if [[ "$comp" == "$vcomp" ]]; then
                valid=true
                break
            fi
        done
        if [[ "$valid" == false ]]; then
            log_error "Invalid compositor: $comp. Valid: ${valid_compositors[*]}"
            exit 1
        fi
    done

    # Validate terminal
    local valid_terminals=("foot" "kitty" "ghostty" "alacritty")
    local term_valid=false
    for term in "${valid_terminals[@]}"; do
        if [[ "$TERMINAL" == "$term" ]]; then
            term_valid=true
            break
        fi
    done
    if [[ "$term_valid" == false ]]; then
        log_error "Invalid terminal: $TERMINAL. Valid: ${valid_terminals[*]}"
        exit 1
    fi

    # Validate cursor theme
    local valid_cursors=(
        "Bibata-Modern-Ice" "Bibata-Modern-Classic" "Bibata-Modern-Amber"
        "Bibata-Original-Ice" "Bibata-Original-Classic" "Bibata-Original-Amber"
    )
    local cursor_valid=false
    for cursor in "${valid_cursors[@]}"; do
        if [[ "$CURSOR_THEME" == "$cursor" ]]; then
            cursor_valid=true
            break
        fi
    done
    if [[ "$cursor_valid" == false ]]; then
        log_error "Invalid cursor theme: $CURSOR_THEME"
        exit 1
    fi

    # Validate enable-shell
    if [[ "$ENABLE_SERPANTINUM_SHELL" != "true" && "$ENABLE_SERPANTINUM_SHELL" != "false" ]]; then
        log_error "Invalid value for --enable-shell: $ENABLE_SERPANTINUM_SHELL (must be true or false)"
        exit 1
    fi
}

run_cmd() {
    if [[ "$DRY_RUN" == true ]]; then
        log_info "[DRY-RUN] $*"
    else {
        if [[ "$VERBOSE" == true ]]; then
            log_info "Running: $*"
        fi
        eval "$@"
    } fi
}

deploy_compositor_config() {
    local comp="$1"
    local src_dir="${SERPANTINUM_SHARE}/compositors/${comp}"
    local target_dir="${XDG_CONFIG_HOME}/${comp}"
    local backup_dir="${XDG_CONFIG_HOME}/${comp}_backup/backup_$(date +%Y%m%d_%H%M%S)"

    if [[ ! -d "$src_dir" ]]; then
        log_warn "Source config directory not found: $src_dir"
        return 0
    fi

    log_info "Deploying $comp configuration..."

    # Backup existing config
    if [[ -d "$target_dir" && -n "$(ls -A "$target_dir" 2>/dev/null)" ]]; then
        run_cmd "mkdir -p \"$backup_dir\""
        run_cmd "cp -a \"$target_dir/.\" \"$backup_dir/\""
        log_info "Backed up existing $comp config to $backup_dir"
    elif [[ -f "$target_dir" ]]; then
        run_cmd "mkdir -p \"$backup_dir\""
        run_cmd "cp -aL \"$target_dir\" \"$backup_dir/\""
        log_info "Backed up existing $comp config file to $backup_dir"
    fi

    # Deploy new config
    run_cmd "mkdir -p \"$target_dir\""
    run_cmd "cp -r \"$src_dir/.\" \"$target_dir/\""

    # Apply terminal substitution
    apply_terminal_substitution "$target_dir" "$comp"

    # Apply cursor theme substitution
    apply_cursor_substitution "$target_dir" "$comp"

    # Apply monitor refresh rate
    apply_refresh_rate "$target_dir" "$comp"

    log_success "Deployed $comp configuration"
}

apply_terminal_substitution() {
    local config_dir="$1"
    local comp="$2"
    local terminal_cmd=""

    case "$TERMINAL" in
        foot) terminal_cmd="foot" ;;
        kitty) terminal_cmd="kitty" ;;
        ghostty) terminal_cmd="ghostty" ;;
        alacritty) terminal_cmd="alacritty" ;;
    esac

    log_info "Applying terminal substitution for $comp: $terminal_cmd"

    # Find and replace terminal commands in config files
    find "$config_dir" -type f \( -name "*.conf" -o -name "*.toml" -o -name "*.yaml" -o -name "*.json" -o -name "*.sh" -o -name "config" \) | while read -r file; do
        if grep -qE "(foot|kitty|ghostty|alacritty|terminal)" "$file" 2>/dev/null; then
            run_cmd "sed -i 's/\\bfoot\\b/$terminal_cmd/g; s/\\bkitty\\b/$terminal_cmd/g; s/\\bghostty\\b/$terminal_cmd/g; s/\\balacritty\\b/$terminal_cmd/g' \"$file\""
        fi
    done

    # Sway-specific terminal binding
    if [[ "$comp" == "sway" ]]; then
        local sway_config="${config_dir}/config"
        if [[ -f "$sway_config" ]]; then
            # Replace terminal binding in sway config
            run_cmd "sed -i \"s/bindsym \\\$mod+Return exec .*/bindsym \\\$mod+Return exec $terminal_cmd/\" \"$sway_config\""
            run_cmd "sed -i \"s/bindsym \\\$mod+Shift+Return exec .*/bindsym \\\$mod+Shift+Return exec $terminal_cmd/\" \"$sway_config\""
        fi
    fi
}

apply_cursor_substitution() {
    local config_dir="$1"
    local comp="$2"

    log_info "Applying cursor theme for $comp: $CURSOR_THEME (size: $CURSOR_SIZE)"

    # GTK settings (global)
    local gtk3_settings="${XDG_CONFIG_HOME}/gtk-3.0/settings.ini"
    local gtk4_settings="${XDG_CONFIG_HOME}/gtk-4.0/settings.ini"
    local kde_globals="${XDG_CONFIG_HOME}/kdeglobals"

    run_cmd "mkdir -p \"$(dirname "$gtk3_settings")\""
    run_cmd "mkdir -p \"$(dirname "$gtk4_settings")\""

    # GTK3
    if [[ -f "$gtk3_settings" ]]; then
        run_cmd "sed -i 's/^gtk-cursor-theme-name=.*/gtk-cursor-theme-name=$CURSOR_THEME/' \"$gtk3_settings\""
        run_cmd "sed -i 's/^gtk-cursor-theme-size=.*/gtk-cursor-theme-size=$CURSOR_SIZE/' \"$gtk3_settings\""
    else
        run_cmd "cat > \"$gtk3_settings\" <<'GTKEOF'
[Settings]
gtk-cursor-theme-name=$CURSOR_THEME
gtk-cursor-theme-size=$CURSOR_SIZE
GTKEOF"
    fi

    # GTK4
    if [[ -f "$gtk4_settings" ]]; then
        run_cmd "sed -i 's/^gtk-cursor-theme-name=.*/gtk-cursor-theme-name=$CURSOR_THEME/' \"$gtk4_settings\""
        run_cmd "sed -i 's/^gtk-cursor-theme-size=.*/gtk-cursor-theme-size=$CURSOR_SIZE/' \"$gtk4_settings\""
    else
        run_cmd "cat > \"$gtk4_settings\" <<'GTKEOF'
[Settings]
gtk-cursor-theme-name=$CURSOR_THEME
gtk-cursor-theme-size=$CURSOR_SIZE
GTKEOF"
    fi

    # KDE
    if [[ -f "$kde_globals" ]]; then
        run_cmd "sed -i '/^\[KDE\]/,/^\[/ s/^cursorTheme=.*/cursorTheme=$CURSOR_THEME/' \"$kde_globals\""
        run_cmd "sed -i '/^\[KDE\]/,/^\[/ s/^cursorSize=.*/cursorSize=$CURSOR_SIZE/' \"$kde_globals\""
    else
        run_cmd "cat > \"$kde_globals\" <<'KDEEOF'
[KDE]
cursorTheme=$CURSOR_THEME
cursorSize=$CURSOR_SIZE
KDEEOF"
    fi

    # Environment variables for Wayland
    local env_file="${XDG_CONFIG_HOME}/environment.d/99-cursor.conf"
    run_cmd "mkdir -p \"$(dirname "$env_file")\""
    run_cmd "cat > \"$env_file\" <<'ENVEOF'
XCURSOR_THEME=$CURSOR_THEME
XCURSOR_SIZE=$CURSOR_SIZE
WAYLAND_CURSOR_THEME=$CURSOR_THEME
WAYLAND_CURSOR_SIZE=$CURSOR_SIZE
ENVEOF"

    # Compositor-specific cursor config
    case "$comp" in
        hyprland)
            local hypr_cursor="${XDG_CONFIG_HOME}/hypr/cursor.conf"
            run_cmd "mkdir -p \"$(dirname "$hypr_cursor")\""
            run_cmd "cat > \"$hypr_cursor\" <<'HYPREOF'
# Cursor configuration (auto-generated by GreatyISO)
env = XCURSOR_THEME,$CURSOR_THEME
env = XCURSOR_SIZE,$CURSOR_SIZE
cursor {
    theme = $CURSOR_THEME
    size = $CURSOR_SIZE
}
HYPREOF"
            ;;
        sway)
            local sway_config="${config_dir}/config"
            if [[ -f "$sway_config" ]]; then
                run_cmd "sed -i \"s/seat seat0 xcursor_theme .*/seat seat0 xcursor_theme $CURSOR_THEME $CURSOR_SIZE/\" \"$sway_config\""
                # Add if not present
                if ! grep -q "seat seat0 xcursor_theme" "$sway_config" 2>/dev/null; then
                    run_cmd "echo \"seat seat0 xcursor_theme $CURSOR_THEME $CURSOR_SIZE\" >> \"$sway_config\""
                fi
            fi
            ;;
        niri)
            # Niri reads from XCURSOR_THEME env var
            ;;
        mangowm|umbriel)
            # These read from XCURSOR_THEME env var
            ;;
    esac
}

apply_refresh_rate() {
    local config_dir="$1"
    local comp="$2"

    if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
        log_info "Setting monitor refresh rate to maximum available (auto-detect) for $comp"
        local refresh_file="${XDG_CONFIG_HOME}/serpantinum/monitor_refresh_rate.conf"
        run_cmd "mkdir -p \"$(dirname "$refresh_file")\""
        run_cmd "echo 'REFRESH_RATE=max' > \"$refresh_file\""
    else
        log_info "Setting monitor refresh rate to ${MONITOR_REFRESH_RATE}Hz for $comp"
        local refresh_file="${XDG_CONFIG_HOME}/serpantinum/monitor_refresh_rate.conf"
        run_cmd "mkdir -p \"$(dirname "$refresh_file")\""
        run_cmd "echo \"REFRESH_RATE=$MONITOR_REFRESH_RATE\" > \"$refresh_file\""
    fi

    # Compositor-specific refresh rate config
    case "$comp" in
        hyprland)
            local hypr_monitor="${XDG_CONFIG_HOME}/hypr/monitors.conf"
            if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
                run_cmd "cat > \"$hypr_monitor\" <<'HYPREOF'
# Monitor configuration (auto-generated by GreatyISO)
# Uses auto-detection for max refresh rate
monitor = ,preferred,auto,auto
HYPREOF"
            else
                run_cmd "cat > \"$hypr_monitor\" <<HYPREOF
# Monitor configuration (auto-generated by GreatyISO)
monitor = ,preferred,auto,${MONITOR_REFRESH_RATE}
HYPREOF"
            fi
            ;;
        sway)
            local sway_config="${config_dir}/config"
            if [[ -f "$sway_config" ]]; then
                if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
                    run_cmd "sed -i '/^output \\* mode/d' \"$sway_config\""
                    run_cmd "echo 'output * mode auto @max' >> \"$sway_config\""
                else
                    run_cmd "sed -i '/^output \\* mode/d' \"$sway_config\""
                    run_cmd "echo \"output * mode auto @${MONITOR_REFRESH_RATE}Hz\" >> \"$sway_config\""
                fi
            fi
            ;;
        niri)
            local niri_config="${config_dir}/config.kdl"
            if [[ -f "$niri_config" ]]; then
                if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
                    run_cmd "sed -i '/output .* mode/d' \"$niri_config\""
                    run_cmd "echo 'output * mode auto @max' >> \"$niri_config\""
                else
                    run_cmd "sed -i '/output .* mode/d' \"$niri_config\""
                    run_cmd "echo \"output * mode auto @${MONITOR_REFRESH_RATE}Hz\" >> \"$niri_config\""
                fi
            fi
            ;;
        mangowm)
            local mango_config="${config_dir}/config"
            if [[ -f "$mango_config" ]]; then
                if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
                    run_cmd "sed -i '/^monitor/d' \"$mango_config\""
                    run_cmd "echo 'monitor = * preferred auto max' >> \"$mango_config\""
                else
                    run_cmd "sed -i '/^monitor/d' \"$mango_config\""
                    run_cmd "echo \"monitor = * preferred auto ${MONITOR_REFRESH_RATE}\" >> \"$mango_config\""
                fi
            fi
            ;;
        umbriel)
            local umbriel_config="${config_dir}/config.toml"
            if [[ -f "$umbriel_config" ]]; then
                if [[ "$MONITOR_REFRESH_RATE" == "max" ]]; then
                    run_cmd "sed -i '/refresh_rate/d' \"$umbriel_config\""
                    run_cmd "echo 'refresh_rate = \"max\"' >> \"$umbriel_config\""
                else
                    run_cmd "sed -i '/refresh_rate/d' \"$umbriel_config\""
                    run_cmd "echo \"refresh_rate = \\\"${MONITOR_REFRESH_RATE}\\\"\" >> \"$umbriel_config\""
                fi
            fi
            ;;
    esac
}

setup_systemd_services() {
    log_info "Setting up systemd user services..."

    local services=("serpantinum-core" "serpantinum-audio" "serpantinum-gamma")
    for service in "${services[@]}"; do
        run_cmd "systemctl --user --machine=${TARGET_USER}@ enable \"$service.service\" 2>/dev/null || true"
    done
}

setup_sddm() {
    log_info "Configuring SDDM with Material You theme..."

    local sddm_conf="/etc/sddm.conf.d/10-greatyiso.conf"
    run_cmd "mkdir -p /etc/sddm.conf.d"
    run_cmd "cat > \"$sddm_conf\" <<'SDDMEOF'
[Theme]
Current=material-you
ThemeDir=/usr/share/sddm/themes

[General]
DisplayServer=wayland
GreeterEnvironment=QT_WAYLAND_DISABLE_WINDOWDECORATION=1
InputMethod=
SDDMEOF"

    # Configure SDDM cursor
    run_cmd "sed -i '/^ThemeDir=/a CursorTheme=$CURSOR_THEME' \"$sddm_conf\""
    run_cmd "sed -i '/^ThemeDir=/a CursorSize=$CURSOR_SIZE' \"$sddm_conf\""
}

create_serpantinum_settings() {
    log_info "Creating Serpantinum settings..."

    local settings_dir="${XDG_CONFIG_HOME}/serpantinum"
    run_cmd "mkdir -p \"$settings_dir\""

    local settings_file="${settings_dir}/settings.json"
    run_cmd "cat > \"$settings_file\" <<SETTINGSEOF
{
    "version": "$(cat ${SERPANTINUM_SHARE}/version.txt 2>/dev/null || echo '2.7.3')",
    "terminal": "$TERMINAL",
    "cursorTheme": "$CURSOR_THEME",
    "cursorSize": $CURSOR_SIZE,
    "monitorRefreshRate": "$MONITOR_REFRESH_RATE",
    "enableSerpantinumShell": $ENABLE_SERPANTINUM_SHELL,
    "compositors": $(printf '%s\n' "${COMPOSITORS[@]}" | jq -R . | jq -s .),
    "wallpaperDir": "${TARGET_HOME}/Pictures/Wallpapers"
}
SETTINGSEOF"
}

main() {
    parse_args "$@"

    log_info "Starting GreatyISO Serpantinum installation..."
    log_info "Target user: $TARGET_USER"
    log_info "Compositors: ${COMPOSITORS[*]}"
    log_info "Terminal: $TERMINAL"
    log_info "Cursor theme: $CURSOR_THEME (size: $CURSOR_SIZE)"
    log_info "Monitor refresh rate: $MONITOR_REFRESH_RATE"
    log_info "Enable Serpantinum shell: $ENABLE_SERPANTINUM_SHELL"

    if [[ "$DRY_RUN" == true ]]; then
        log_warn "DRY RUN MODE - No changes will be made"
    fi

    # Create Serpantinum settings
    create_serpantinum_settings

    # Deploy compositor configurations
    for comp in "${COMPOSITORS[@]}"; do
        deploy_compositor_config "$comp"
    done

    # Setup systemd services
    setup_systemd_services

    # Setup SDDM
    setup_sddm

    # Set ownership
    if [[ "$DRY_RUN" == false ]]; then
        chown -R "$TARGET_USER:$TARGET_USER" "$XDG_CONFIG_HOME/serpantinum" 2>/dev/null || true
        chown -R "$TARGET_USER:$TARGET_USER" "$XDG_DATA_HOME/serpantinum" 2>/dev/null || true
        chown -R "$TARGET_USER:$TARGET_USER" "$XDG_STATE_HOME/serpantinum" 2>/dev/null || true
        for comp in "${COMPOSITORS[@]}"; do
            chown -R "$TARGET_USER:$TARGET_USER" "$XDG_CONFIG_HOME/$comp" 2>/dev/null || true
        done
    fi

    log_success "GreatyISO Serpantinum installation completed!"
}

main "$@"