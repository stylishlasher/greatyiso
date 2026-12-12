#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Terminal Selection Module
# Select default terminal emulator and auto-configure in DE/WM
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QFrame
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class TerminalWidget(QWidget):
    """Terminal selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'terminals': [
                {
                    'id': 'foot',
                    'name': 'foot',
                    'label': 'foot',
                    'description': 'Fast, lightweight, modern Wayland-native terminal',
                    'default': True,
                    'recommended_for': ['wayland'],
                    'config_file': 'foot.ini'
                },
                {
                    'id': 'kitty',
                    'name': 'kitty',
                    'label': 'kitty',
                    'description': 'GPU-accelerated, feature-rich terminal with ligatures support',
                    'default': False,
                    'recommended_for': ['wayland', 'x11'],
                    'config_file': 'kitty.conf'
                },
                {
                    'id': 'ghostty',
                    'name': 'ghostty',
                    'label': 'ghostty',
                    'description': 'Fast, native, cross-platform terminal with GPU acceleration',
                    'default': False,
                    'recommended_for': ['wayland', 'x11'],
                    'config_file': 'ghostty/config'
                },
                {
                    'id': 'alacritty',
                    'name': 'alacritty',
                    'label': 'alacritty',
                    'description': 'GPU-accelerated terminal with simple configuration',
                    'default': False,
                    'recommended_for': ['wayland', 'x11'],
                    'config_file': 'alacritty.toml'
                }
            ],
            'auto_configure': True
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Default Terminal")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select your preferred terminal emulator. The selected terminal will be "
            "automatically configured in your desktop environment or window manager."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self.terminal_buttons = QButtonGroup(self)

        for i, term in enumerate(self.config['terminals']):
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
            rb.setProperty("terminal_id", term['id'])
            rb.setProperty("terminal_name", term['name'])
            rb.setProperty("terminal_config", term['config_file'])
            if term['default']:
                rb.setChecked(True)
            self.terminal_buttons.addButton(rb, i)
            frame_layout.addWidget(rb, 0, 0, 2, 1, Qt.AlignTop | Qt.AlignLeft)

            name_label = QLabel(term['label'])
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
            frame_layout.addWidget(name_label, 0, 1)

            desc_label = QLabel(term['description'])
            desc_label.setStyleSheet("color: #a6adc8;")
            desc_label.setWordWrap(True)
            frame_layout.addWidget(desc_label, 1, 1)

            # Recommended badge
            rec_text = "Recommended for: " + ", ".join(term['recommended_for']).upper()
            rec_label = QLabel(rec_text)
            rec_label.setStyleSheet("color: #89b4fa; font-size: 11px;")
            frame_layout.addWidget(rec_label, 2, 1)

            layout.addWidget(frame)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.terminal_buttons.checkedButton()
        if not checked_button:
            return {}

        terminal_id = checked_button.property("terminal_id")
        terminal_name = checked_button.property("terminal_name")
        terminal_config = checked_button.property("terminal_config")

        return {
            'selected_terminal': terminal_id,
            'terminal_name': terminal_name,
            'terminal_config': terminal_config,
            'auto_configure': self.config['auto_configure']
        }


class TerminalModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = TerminalWidget()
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
    return TerminalModule()