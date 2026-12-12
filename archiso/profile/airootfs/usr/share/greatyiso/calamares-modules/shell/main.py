#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Shell Selection Module
# Select default shell with plugins, prompt configuration and Fastfetch logo
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QFrame, QCheckBox, QComboBox
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class ShellWidget(QWidget):
    """Shell selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'shells': [
                {
                    'id': 'bash',
                    'name': 'bash',
                    'label': 'Bash',
                    'description': 'Classic POSIX-compliant shell with modern plugins',
                    'default': True,
                    'plugins': ['bash-completion', 'fzf', 'zoxide', 'eza', 'bat', 'fd', 'ripgrep'],
                    'prompt': 'starship',
                    'config_files': ['.bashrc', '.bash_profile', '.config/starship.toml']
                },
                {
                    'id': 'fish',
                    'name': 'fish',
                    'label': 'Fish',
                    'description': 'User-friendly shell with autosuggestions and syntax highlighting out of the box',
                    'default': False,
                    'plugins': ['tide', 'fzf', 'zoxide', 'eza', 'bat', 'fd', 'ripgrep'],
                    'prompt': 'tide',
                    'config_files': ['config.fish', 'conf.d/*.fish', '.config/starship.toml']
                },
                {
                    'id': 'zsh',
                    'name': 'zsh',
                    'label': 'Zsh',
                    'description': 'Powerful shell with extensive plugin ecosystem',
                    'default': False,
                    'plugins': ['zsh-autosuggestions', 'zsh-syntax-highlighting', 'fzf', 'zoxide', 'eza', 'bat', 'fd', 'ripgrep', 'powerlevel10k'],
                    'prompt': 'powerlevel10k',
                    'config_files': ['.zshrc', '.zprofile', '.p10k.zsh']
                }
            ],
            'fastfetch': {
                'enabled': True,
                'logos': [
                    {'id': 'arch', 'label': 'Arch Linux', 'description': 'Official Arch Linux logo (classic)'},
                    {'id': 'cachyos', 'label': 'CachyOS', 'description': 'CachyOS logo (performance-focused)'},
                    {'id': 'endeavouros', 'label': 'EndeavourOS', 'description': 'EndeavourOS logo (Arch-based, user-friendly)'}
                ],
                'default_logo': 'arch',
                'structure': ['os', 'ker', 'up', 'pkg', 'sh', 'wm', 'term', 'mem'],
                'separator': 'user@host',
                'palette': 'dots'
            }
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Default Shell")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select your preferred shell. Each comes pre-configured with modern plugins "
            "and a beautiful prompt. Fastfetch will be configured with a minimal Arch-themed layout."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Shell selection
        self.shell_buttons = QButtonGroup(self)

        for i, shell in enumerate(self.config['shells']):
            frame = QFrame()
            frame.setFrameStyle(QFrame.StyledPanel)
            frame.setStyleSheet("""
                QFrame {
                    background-color: #313244;
                    border: 2px solid #45475a;
                    border-radius: 8px;
                }
                QFrame:hover {
                    border-color: #89b4fa;
                }
            """)

            frame_layout = QGridLayout(frame)
            frame_layout.setSpacing(8)
            frame_layout.setContentsMargins(16, 16, 16, 16)

            rb = QRadioButton()
            rb.setProperty("shell_id", shell['id'])
            rb.setProperty("shell_name", shell['name'])
            rb.setProperty("shell_prompt", shell['prompt'])
            rb.setProperty("shell_plugins", shell['plugins'])
            if shell['default']:
                rb.setChecked(True)
            self.shell_buttons.addButton(rb, i)
            frame_layout.addWidget(rb, 0, 0, 3, 1, Qt.AlignTop | Qt.AlignLeft)

            name_label = QLabel(shell['label'])
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
            frame_layout.addWidget(name_label, 0, 1)

            desc_label = QLabel(shell['description'])
            desc_label.setStyleSheet("color: #a6adc8;")
            desc_label.setWordWrap(True)
            frame_layout.addWidget(desc_label, 1, 1)

            # Prompt info
            prompt_label = QLabel(f"Prompt: {shell['prompt']}")
            prompt_label.setStyleSheet("color: #89b4fa; font-size: 12px;")
            frame_layout.addWidget(prompt_label, 2, 1)

            # Plugins list
            plugins_text = "Plugins: " + ", ".join(shell['plugins'][:5])
            if len(shell['plugins']) > 5:
                plugins_text += f" and {len(shell['plugins']) - 5} more"
            plugins_label = QLabel(plugins_text)
            plugins_label.setStyleSheet("color: #6c7086; font-size: 11px;")
            plugins_label.setWordWrap(True)
            frame_layout.addWidget(plugins_label, 3, 1)

            layout.addWidget(frame)

        # Fastfetch configuration
        ff_group = QGroupBox("Fastfetch Configuration")
        ff_layout = QVBoxLayout(ff_group)

        self.fastfetch_check = QCheckBox("Enable Fastfetch on shell startup")
        self.fastfetch_check.setChecked(self.config['fastfetch']['enabled'])
        ff_layout.addWidget(self.fastfetch_check)

        # Logo selection
        logo_layout = QGridLayout()
        logo_layout.addWidget(QLabel("Logo:"), 0, 0)
        self.logo_combo = QComboBox()
        for logo in self.config['fastfetch']['logos']:
            self.logo_combo.addItem(f"{logo['label']} - {logo['description']}", logo['id'])
        self.logo_combo.setCurrentText(
            next((f"{l['label']} - {l['description']}" for l in self.config['fastfetch']['logos'] if l['id'] == self.config['fastfetch']['default_logo']), '')
        )
        logo_layout.addWidget(self.logo_combo, 0, 1)
        ff_layout.addLayout(logo_layout)

        ff_info = QLabel(
            f"Structure: {', '.join(self.config['fastfetch']['structure'])} | "
            f"Separator: {self.config['fastfetch']['separator']} | "
            f"Palette: {self.config['fastfetch']['palette']}"
        )
        ff_info.setStyleSheet("color: #6c7086; font-size: 11px;")
        ff_layout.addWidget(ff_info)

        layout.addWidget(ff_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.shell_buttons.checkedButton()
        if not checked_button:
            return {}

        shell_id = checked_button.property("shell_id")
        shell_name = checked_button.property("shell_name")
        shell_prompt = checked_button.property("shell_prompt")
        shell_plugins = checked_button.property("shell_plugins")

        return {
            'selected_shell': shell_id,
            'shell_name': shell_name,
            'prompt': shell_prompt,
            'plugins': shell_plugins,
            'fastfetch': {
                'enabled': self.fastfetch_check.isChecked(),
                'logo': self.logo_combo.currentData(),
                'structure': self.config['fastfetch']['structure'],
                'separator': self.config['fastfetch']['separator'],
                'palette': self.config['fastfetch']['palette']
            }
        }


class ShellModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = ShellWidget()
        return self.widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def validate(self):
        return True

    def getConfiguration(self):
        if self.widget:
            return self.widget.get_configuration()
        return {}


def create():
    return ShellModule()