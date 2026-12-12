#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Desktop Environment Selection Module
# Select DE/WM with Serpantinum shell option for Wayland compositors
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QCheckBox, QScrollArea, QFrame,
    QHBoxLayout
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class DesktopWidget(QWidget):
    """Desktop environment selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'environments': [
                {
                    'id': 'kde-plasma',
                    'name': 'plasma',
                    'label': 'KDE Plasma',
                    'type': 'de',
                    'description': 'Feature-rich, customizable desktop environment with modern look and feel',
                    'packages': ['plasma-meta', 'konsole', 'dolphin', 'kate', 'kde-system-meta', 'sddm'],
                    'default': True,
                    'recommended_for': ['high-end', 'medium'],
                    'provides_wayland': True,
                    'serpantinum_shell': False
                },
                {
                    'id': 'xfce',
                    'name': 'xfce4',
                    'label': 'XFCE',
                    'type': 'de',
                    'description': 'Lightweight, fast, and stable traditional desktop environment',
                    'packages': ['xfce4', 'xfce4-goodies', 'lightdm', 'lightdm-gtk-greeter'],
                    'default': False,
                    'recommended_for': ['low-end', 'medium', 'high-end'],
                    'provides_wayland': False,
                    'serpantinum_shell': False
                },
                {
                    'id': 'hyprland',
                    'name': 'hyprland',
                    'label': 'Hyprland',
                    'type': 'wm',
                    'description': 'Dynamic tiling Wayland compositor with animations and eye-candy',
                    'packages': ['hyprland', 'waybar', 'rofi-wayland', 'hyprpaper', 'hyprlock', 'hypridle', 'xdg-desktop-portal-hyprland', 'qt5-wayland', 'qt6-wayland'],
                    'default': False,
                    'recommended_for': ['high-end', 'medium'],
                    'provides_wayland': True,
                    'serpantinum_shell': True,
                    'serpantinum_label': 'Serpantinum Shell for Hyprland'
                },
                {
                    'id': 'niri',
                    'name': 'niri',
                    'label': 'Niri',
                    'type': 'wm',
                    'description': 'Scrollable-tiling Wayland compositor with unique workflow',
                    'packages': ['niri', 'waybar', 'fuzzel', 'swaybg', 'swaylock', 'swayidle', 'xdg-desktop-portal-wlr', 'qt5-wayland', 'qt6-wayland'],
                    'default': False,
                    'recommended_for': ['high-end', 'medium'],
                    'provides_wayland': True,
                    'serpantinum_shell': True,
                    'serpantinum_label': 'Serpantinum Shell for Niri'
                },
                {
                    'id': 'mangowm',
                    'name': 'mangowm',
                    'label': 'Mangowm',
                    'type': 'wm',
                    'description': 'Minimalist tiling Wayland compositor written in Rust',
                    'packages': ['mangowm', 'waybar', 'fuzzel', 'swaybg', 'swaylock', 'swayidle', 'xdg-desktop-portal-wlr', 'qt5-wayland', 'qt6-wayland'],
                    'default': False,
                    'recommended_for': ['high-end', 'medium', 'low-end'],
                    'provides_wayland': True,
                    'serpantinum_shell': True,
                    'serpantinum_label': 'Serpantinum Shell for Mangowm'
                },
                {
                    'id': 'umbriel',
                    'name': 'umbriel',
                    'label': 'Umbriel',
                    'type': 'wm',
                    'description': 'Lightweight dynamic tiling Wayland compositor',
                    'packages': ['umbriel', 'waybar', 'fuzzel', 'swaybg', 'swaylock', 'swayidle', 'xdg-desktop-portal-wlr', 'qt5-wayland', 'qt6-wayland'],
                    'default': False,
                    'recommended_for': ['high-end', 'medium', 'low-end'],
                    'provides_wayland': True,
                    'serpantinum_shell': True,
                    'serpantinum_label': 'Serpantinum Shell for Umbriel'
                }
            ],
            'wayland_common': [
                'polkit', 'pipewire', 'wireplumber', 'libnotify', 'brightnessctl',
                'playerctl', 'pamixer', 'grim', 'slurp', 'wl-clipboard', 'cliphist',
                'xdg-desktop-portal', 'xdg-desktop-portal-gtk'
            ],
            'serpantinum_packages': [
                'serpantinum', 'serpantinum-gamma', 'serpantinum-audio',
                'serpantinum-core', 'quickshell'
            ]
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Desktop Environment")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Choose your desktop environment or window manager. "
            "Wayland compositors support the optional Serpantinum shell for enhanced experience."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Scroll area for environments
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(12)

        self.env_buttons = QButtonGroup(self)
        self.serpantinum_checks = {}

        # Desktop Environments section
        de_label = QLabel("Desktop Environments")
        de_label.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 14px; margin-top: 8px;")
        scroll_layout.addWidget(de_label)

        for env in self.config['environments']:
            if env['type'] == 'de':
                self.add_environment_card(scroll_layout, env)

        # Wayland Compositors section
        wm_label = QLabel("Wayland Compositors")
        wm_label.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 14px; margin-top: 16px;")
        scroll_layout.addWidget(wm_label)

        for env in self.config['environments']:
            if env['type'] == 'wm':
                self.add_environment_card(scroll_layout, env)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

    def add_environment_card(self, parent_layout: QVBoxLayout, env: Dict):
        """Add an environment selection card"""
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

        layout = QGridLayout(frame)
        layout.setSpacing(8)
        layout.setContentsMargins(16, 16, 16, 16)

        # Radio button
        rb = QRadioButton()
        rb.setProperty("env_id", env['id'])
        rb.setProperty("env_name", env['name'])
        rb.setProperty("env_packages", env['packages'])
        rb.setProperty("env_type", env['type'])
        if env['default']:
            rb.setChecked(True)
        self.env_buttons.addButton(rb)
        layout.addWidget(rb, 0, 0, 3, 1, Qt.AlignTop | Qt.AlignLeft)

        # Label and description
        name_label = QLabel(env['label'])
        name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
        layout.addWidget(name_label, 0, 1)

        desc_label = QLabel(env['description'])
        desc_label.setStyleSheet("color: #a6adc8;")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label, 1, 1)

        # Type badge
        type_badge = QLabel(env['type'].upper())
        type_badge.setStyleSheet("""
            color: #1e1e2e;
            background-color: #89b4fa;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 10px;
            font-weight: bold;
        """)
        type_badge.setFixedWidth(60)
        layout.addWidget(type_badge, 0, 2, Qt.AlignTop | Qt.AlignRight)

        # Recommended badge
        if 'high-end' in env.get('recommended_for', []):
            rec_label = QLabel("✓ Recommended for modern hardware")
            rec_label.setStyleSheet("color: #a6e3a1; font-size: 11px;")
        elif 'low-end' in env.get('recommended_for', []):
            rec_label = QLabel("✓ Recommended for older hardware")
            rec_label.setStyleSheet("color: #f9e2af; font-size: 11px;")
        else:
            rec_label = QLabel("✓ Recommended")
            rec_label.setStyleSheet("color: #89b4fa; font-size: 11px;")
        layout.addWidget(rec_label, 2, 1)

        # Serpantinum shell checkbox (for Wayland compositors)
        if env.get('serpantinum_shell', False):
            serp_check = QCheckBox(env.get('serpantinum_label', 'Enable Serpantinum Shell'))
            serp_check.setToolTip("Install and configure Serpantinum shell for this compositor")
            serp_check.setChecked(True)
            serp_check.setProperty("env_id", env['id'])
            serp_check.setEnabled(rb.isChecked())
            serp_check.setStyleSheet("color: #cba6f7; font-weight: 500;")
            layout.addWidget(serp_check, 3, 1, 1, 2)
            self.serpantinum_checks[env['id']] = serp_check

            # Connect radio button to enable/disable checkbox
            rb.toggled.connect(lambda checked, eid=env['id']: self.on_env_toggled(checked, eid))

        parent_layout.addWidget(frame)

    def on_env_toggled(self, checked: bool, env_id: str):
        """Enable/disable Serpantinum checkbox based on environment selection"""
        if env_id in self.serpantinum_checks:
            self.serpantinum_checks[env_id].setEnabled(checked)
            if not checked:
                self.serpantinum_checks[env_id].setChecked(False)

    def get_configuration(self) -> Dict:
        checked_button = self.env_buttons.checkedButton()
        if not checked_button:
            return {}

        env_id = checked_button.property("env_id")
        env_name = checked_button.property("env_name")
        env_packages = checked_button.property("env_packages")
        env_type = checked_button.property("env_type")

        # Find full env config
        env_config = None
        for env in self.config['environments']:
            if env['id'] == env_id:
                env_config = env
                break

        serpantinum_enabled = False
        if env_id in self.serpantinum_checks:
            serpantinum_enabled = self.serpantinum_checks[env_id].isChecked()

        packages = list(env_packages) if env_packages else []

        # Add Wayland common packages for Wayland compositors
        if env_type == 'wm':
            packages.extend(self.config['wayland_common'])

        # Add Serpantinum packages if enabled
        if serpantinum_enabled:
            packages.extend(self.config['serpantinum_packages'])

        return {
            'selected_environment': env_id,
            'environment_name': env_name,
            'environment_type': env_type,
            'packages': packages,
            'serpantinum_enabled': serpantinum_enabled,
            'serpantinum_compositor': env_id if serpantinum_enabled else None
        }


class DesktopModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = DesktopWidget()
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
    return DesktopModule()