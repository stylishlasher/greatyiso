#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Additional Packages Selection Module
# Select additional software to install
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QCheckBox, QGroupBox,
    QGridLayout, QScrollArea, QFrame, QPushButton, QHBoxLayout
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class PackagesWidget(QWidget):
    """Additional packages selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.package_checkboxes = {}
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'categories': [
                {
                    'id': 'communication',
                    'name': 'Communication',
                    'packages': [
                        {'id': 'telegram-desktop', 'name': 'telegram-desktop', 'label': 'Telegram Desktop', 'description': 'Official Telegram desktop client', 'default': True},
                        {'id': 'vesktop', 'name': 'vesktop', 'label': 'Vesktop (Discord)', 'description': 'Electron-based Discord client with Vencord support', 'default': True},
                        {'id': 'discord', 'name': 'discord', 'label': 'Discord', 'description': 'Official Discord client (Electron)', 'default': False}
                    ]
                },
                {
                    'id': 'browsers',
                    'name': 'Web Browsers',
                    'packages': [
                        {'id': 'helium-browser-bin', 'name': 'helium-browser-bin', 'label': 'Helium Browser', 'description': 'Privacy-focused Chromium-based browser', 'default': True},
                        {'id': 'librewolf-bin', 'name': 'librewolf-bin', 'label': 'LibreWolf', 'description': 'Privacy-focused Firefox fork', 'default': True},
                        {'id': 'firefox', 'name': 'firefox', 'label': 'Firefox', 'description': 'Mozilla Firefox web browser', 'default': False}
                    ]
                },
                {
                    'id': 'media',
                    'name': 'Media',
                    'packages': [
                        {'id': 'spotify', 'name': 'spotify', 'label': 'Spotify', 'description': 'Music streaming client', 'default': True},
                        {'id': 'spotify-launcher', 'name': 'spotify-launcher', 'label': 'Spotify Launcher', 'description': 'Spotify with automatic updates via flatpak', 'default': False}
                    ]
                },
                {
                    'id': 'development',
                    'name': 'Development',
                    'packages': [
                        {'id': 'neovim', 'name': 'neovim', 'label': 'Neovim + LazyVim', 'description': 'Modern Vim-based editor with LazyVim configuration', 'default': True},
                        {'id': 'vscode', 'name': 'code', 'label': 'Visual Studio Code', 'description': "Microsoft's code editor", 'default': False},
                        {'id': 'git', 'name': 'git', 'label': 'Git', 'description': 'Distributed version control system', 'default': True},
                        {'id': 'docker', 'name': 'docker', 'label': 'Docker', 'description': 'Container platform', 'default': False}
                    ]
                },
                {
                    'id': 'utilities',
                    'name': 'Utilities',
                    'packages': [
                        {'id': 'htop', 'name': 'htop', 'label': 'htop', 'description': 'Interactive process viewer', 'default': True},
                        {'id': 'btop', 'name': 'btop', 'label': 'btop++', 'description': 'Modern resource monitor', 'default': True},
                        {'id': 'fastfetch', 'name': 'fastfetch', 'label': 'Fastfetch', 'description': 'Fast system information tool', 'default': True},
                        {'id': 'eza', 'name': 'eza', 'label': 'eza (modern ls)', 'description': 'Modern replacement for ls', 'default': True},
                        {'id': 'bat', 'name': 'bat', 'label': 'bat (modern cat)', 'description': 'Syntax-highlighting cat clone', 'default': True},
                        {'id': 'fd', 'name': 'fd', 'label': 'fd (modern find)', 'description': 'Simple, fast find alternative', 'default': True},
                        {'id': 'ripgrep', 'name': 'ripgrep', 'label': 'ripgrep (modern grep)', 'description': 'Fast recursive search tool', 'default': True},
                        {'id': 'zoxide', 'name': 'zoxide', 'label': 'zoxide (smart cd)', 'description': 'Smarter cd command', 'default': True},
                        {'id': 'fzf', 'name': 'fzf', 'label': 'fzf (fuzzy finder)', 'description': 'Command-line fuzzy finder', 'default': True}
                    ]
                }
            ],
            'aur_helpers': ['yay', 'paru']
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Additional Software")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select additional software to install. AUR helpers (yay, paru) are always installed. "
            "You can install more packages later using the package manager."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Scroll area for categories
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(16)

        for category in self.config['categories']:
            cat_frame = QFrame()
            cat_frame.setFrameStyle(QFrame.StyledPanel)
            cat_frame.setStyleSheet("""
                QFrame {
                    background-color: #313244;
                    border: 2px solid #45475a;
                    border-radius: 8px;
                }
            """)

            cat_layout = QVBoxLayout(cat_frame)
            cat_layout.setSpacing(8)
            cat_layout.setContentsMargins(16, 16, 16, 16)

            # Category title
            cat_title = QLabel(category['name'])
            cat_title.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 14px;")
            cat_layout.addWidget(cat_title)

            # Packages in category
            for pkg in category['packages']:
                pkg_frame = QFrame()
                pkg_frame.setStyleSheet("""
                    QFrame {
                        background-color: #252538;
                        border: 1px solid #45475a;
                        border-radius: 6px;
                    }
                    QFrame:hover {
                        border-color: #585b70;
                    }
                """)

                pkg_layout = QGridLayout(pkg_frame)
                pkg_layout.setSpacing(8)
                pkg_layout.setContentsMargins(12, 10, 12, 10)

                cb = QCheckBox()
                cb.setProperty("package_id", pkg['id'])
                cb.setProperty("package_name", pkg['name'])
                cb.setChecked(pkg['default'])
                pkg_layout.addWidget(cb, 0, 0, 2, 1, Qt.AlignTop | Qt.AlignLeft)

                name_label = QLabel(pkg['label'])
                name_label.setStyleSheet("color: #cdd6f4; font-weight: 500;")
                pkg_layout.addWidget(name_label, 0, 1)

                desc_label = QLabel(pkg['description'])
                desc_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
                pkg_layout.addWidget(desc_label, 1, 1)

                cat_layout.addWidget(pkg_frame)
                self.package_checkboxes[pkg['id']] = cb

            scroll_layout.addWidget(cat_frame)

        # AUR helpers info
        aur_frame = QFrame()
        aur_frame.setFrameStyle(QFrame.StyledPanel)
        aur_frame.setStyleSheet("""
            QFrame {
                background-color: #313244;
                border: 2px solid #cba6f7;
                border-radius: 8px;
            }
        """)

        aur_layout = QVBoxLayout(aur_frame)
        aur_layout.setContentsMargins(16, 16, 16, 16)

        aur_title = QLabel("AUR Helpers (Always Installed)")
        aur_title.setStyleSheet("color: #cba6f7; font-weight: bold; font-size: 14px;")
        aur_layout.addWidget(aur_title)

        for helper in self.config['aur_helpers']:
            helper_label = QLabel(f"✓ {helper}")
            helper_label.setStyleSheet("color: #cdd6f4;")
            aur_layout.addWidget(helper_label)

        scroll_layout.addWidget(aur_frame)
        scroll_layout.addStretch()

        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Select all / none buttons
        btn_layout = QHBoxLayout()
        self.select_all_btn = QPushButton("Select All")
        self.select_all_btn.clicked.connect(self.select_all)
        self.select_none_btn = QPushButton("Select None")
        self.select_none_btn.clicked.connect(self.select_none)
        btn_layout.addWidget(self.select_all_btn)
        btn_layout.addWidget(self.select_none_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def select_all(self):
        for cb in self.package_checkboxes.values():
            cb.setChecked(True)

    def select_none(self):
        for cb in self.package_checkboxes.values():
            cb.setChecked(False)

    def get_configuration(self) -> Dict:
        selected_packages = []
        for pkg_id, cb in self.package_checkboxes.items():
            if cb.isChecked():
                selected_packages.append(cb.property("package_name"))

        return {
            'selected_packages': selected_packages,
            'aur_helpers': self.config['aur_helpers']
        }


class PackagesModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = PackagesWidget()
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
    return PackagesModule()