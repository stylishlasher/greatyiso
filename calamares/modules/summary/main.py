#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Summary Module
# Installation summary and confirmation
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QScrollArea, QFrame,
    QGridLayout, QTextEdit
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class SummaryWidget(QWidget):
    """Installation summary widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = {}
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Installation Summary")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Review your installation choices below. Click Install to begin."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Summary display
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)

        self.summary_widget = QWidget()
        self.summary_layout = QVBoxLayout(self.summary_widget)
        self.summary_layout.setSpacing(12)

        self.scroll.setWidget(self.summary_widget)
        layout.addWidget(self.scroll)

    def set_summary(self, config: Dict[str, Any]):
        """Update summary with configuration"""
        self.config = config

        # Clear existing
        for i in reversed(range(self.summary_layout.count())):
            child = self.summary_layout.itemAt(i).widget()
            if child:
                child.deleteLater()

        # Add sections
        sections = [
            ("Language & Keyboard", ["locale", "keyboard"]),
            ("Partitioning", ["partition"]),
            ("Bootloader", ["bootloader"]),
            ("Kernels", ["kernel"]),
            ("NVIDIA Drivers", ["nvidia"]),
            ("Desktop Environment", ["desktop"]),
            ("Terminal", ["terminal"]),
            ("Cursor Theme", ["cursor"]),
            ("Monitor Refresh Rate", ["monitor"]),
            ("Shell", ["shell"]),
            ("Firewall", ["firewall"]),
            ("Additional Packages", ["packages"]),
            ("User Account", ["users"])
        ]

        for section_title, keys in sections:
            section_data = {}
            for key in keys:
                if key in config:
                    section_data[key] = config[key]

            if section_data:
                self.add_section(section_title, section_data)

    def add_section(self, title: str, data: Dict):
        """Add a section to the summary"""
        frame = QFrame()
        frame.setFrameStyle(QFrame.StyledPanel)
        frame.setStyleSheet("""
            QFrame {
                background-color: #313244;
                border: 1px solid #45475a;
                border-radius: 8px;
            }
        """)

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        title_label = QLabel(title)
        title_label.setStyleSheet("color: #89b4fa; font-weight: bold; font-size: 13px;")
        layout.addWidget(title_label)

        for key, value in data.items():
            self.add_summary_item(layout, key, value)

        self.summary_layout.addWidget(frame)

    def add_summary_item(self, layout: QVBoxLayout, key: str, value: Any):
        """Add a summary item"""
        if isinstance(value, dict):
            for k, v in value.items():
                self.add_summary_item(layout, f"{key}.{k}", v)
        elif isinstance(value, list):
            if value:
                text = f"<b>{key.replace('_', ' ').title()}:</b> {', '.join(str(v) for v in value)}"
                label = QLabel(text)
                label.setStyleSheet("color: #cdd6f4; font-size: 12px;")
                label.setTextFormat(Qt.RichText)
                label.setWordWrap(True)
                layout.addWidget(label)
        else:
            text = f"<b>{key.replace('_', ' ').title()}:</b> {value}"
            label = QLabel(text)
            label.setStyleSheet("color: #cdd6f4; font-size: 12px;")
            label.setTextFormat(Qt.RichText)
            label.setWordWrap(True)
            layout.addWidget(label)


class SummaryModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = SummaryWidget()
        return self.widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def validate(self):
        return True

    def getConfiguration(self):
        return {}


def create():
    return SummaryModule()