#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Cursor Theme Selection Module
# Select and configure Bibata cursor theme globally
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QFrame, QSpinBox
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class CursorWidget(QWidget):
    """Cursor theme selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'cursor_theme': 'bibata-cursor-theme',
            'variants': [
                {
                    'id': 'Bibata-Modern-Ice',
                    'name': 'Bibata-Modern-Ice',
                    'label': 'Bibata Modern Ice',
                    'description': 'Modern style with cool blue tones',
                    'default': True
                },
                {
                    'id': 'Bibata-Modern-Classic',
                    'name': 'Bibata-Modern-Classic',
                    'label': 'Bibata Modern Classic',
                    'description': 'Modern style with classic white tones',
                    'default': False
                },
                {
                    'id': 'Bibata-Modern-Amber',
                    'name': 'Bibata-Modern-Amber',
                    'label': 'Bibata Modern Amber',
                    'description': 'Modern style with warm amber tones',
                    'default': False
                },
                {
                    'id': 'Bibata-Original-Ice',
                    'name': 'Bibata-Original-Ice',
                    'label': 'Bibata Original Ice',
                    'description': 'Original style with cool blue tones',
                    'default': False
                },
                {
                    'id': 'Bibata-Original-Classic',
                    'name': 'Bibata-Original-Classic',
                    'label': 'Bibata Original Classic',
                    'description': 'Original style with classic white tones',
                    'default': False
                },
                {
                    'id': 'Bibata-Original-Amber',
                    'name': 'Bibata-Original-Amber',
                    'label': 'Bibata Original Amber',
                    'description': 'Original style with warm amber tones',
                    'default': False
                }
            ],
            'cursor_size': 24,
            'apply_globally': True
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Cursor Theme")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select your preferred cursor theme variant. The cursor will be applied "
            "globally across GTK, Qt, Wayland, and X11 applications."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Cursor size
        size_group = QGroupBox("Cursor Size")
        size_layout = QGridLayout(size_group)

        size_layout.addWidget(QLabel("Size (pixels):"), 0, 0)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(16, 64)
        self.size_spin.setValue(self.config['cursor_size'])
        self.size_spin.setSingleStep(2)
        size_layout.addWidget(self.size_spin, 0, 1)

        layout.addWidget(size_group)

        # Variants
        self.variant_buttons = QButtonGroup(self)

        for i, variant in enumerate(self.config['variants']):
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
            rb.setProperty("variant_id", variant['id'])
            rb.setProperty("variant_name", variant['name'])
            if variant['default']:
                rb.setChecked(True)
            self.variant_buttons.addButton(rb, i)
            frame_layout.addWidget(rb, 0, 0, 2, 1, Qt.AlignTop | Qt.AlignLeft)

            name_label = QLabel(variant['label'])
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
            frame_layout.addWidget(name_label, 0, 1)

            desc_label = QLabel(variant['description'])
            desc_label.setStyleSheet("color: #a6adc8;")
            frame_layout.addWidget(desc_label, 1, 1)

            layout.addWidget(frame)

        # Global apply option
        global_group = QGroupBox("Application Scope")
        global_layout = QVBoxLayout(global_group)

        self.global_check = QCheckBox("Apply globally (GTK, Qt, Wayland, X11, SDDM)")
        self.global_check.setChecked(self.config['apply_globally'])
        self.global_check.setToolTip("Applies cursor theme to all graphical environments")
        global_layout.addWidget(self.global_check)

        layout.addWidget(global_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.variant_buttons.checkedButton()
        if not checked_button:
            return {}

        variant_id = checked_button.property("variant_id")
        variant_name = checked_button.property("variant_name")

        return {
            'cursor_theme': self.config['cursor_theme'],
            'selected_variant': variant_id,
            'variant_name': variant_name,
            'cursor_size': self.size_spin.value(),
            'apply_globally': self.global_check.isChecked()
        }


class CursorModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = CursorWidget()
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
    return CursorModule()