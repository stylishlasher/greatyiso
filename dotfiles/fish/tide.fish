# GreatyISO Tide Configuration for Fish
# Minimal prompt configuration
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

# Tide prompt configuration
tide configure --auto --style=Lean --prompt_colors='True' --classic_prompt_color=0 --show_time='No' --lean_prompt_height='One' --prompt_connection='Disconnected' --prompt_spacing='Sparse' --icons='Many' --transient=Yes

# Tide options
set -g tide_left_prompt_items 'os_icon user host dir git_branch git_status'
set -g tide_right_prompt_items 'status command_execution_time background_jobs time'
set -g tide_prompt_char '❯'
set -g tide_prompt_char_vi_normal '❮'
set -g tide_prompt_char_error '❯'
set -g tide_prompt_char_vi_normal_error '❮'
set -g tide_user_color '4'
set -g tide_host_color '3'
set -g tide_dir_color '6'
set -g tide_git_branch_color '5'
set -g tide_git_status_clean_color '2'
set -g tide_git_status_dirty_color '1'
set -g tide_time_format '%H:%M'
set -g tide_transient_prompt 'yes'
set -g tide_instant_prompt 'yes'