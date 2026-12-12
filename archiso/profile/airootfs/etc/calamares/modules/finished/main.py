#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Finished Module
# Installation complete screen
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class FinishedWidget(QWidget):
    """Installation finished widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(24)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setAlignment(Qt.AlignCenter)

        # Success icon/message
        title = QLabel("🎉 Installation Complete!")
        title.setObjectName("moduleName")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 32px; color: #a6e3a1;")
        layout.addWidget(title)

        message = QLabel(
            "GreatyISO has been successfully installed on your system. "
            "You can now restart your computer to start using your new Arch-based system."
        )
        message.setObjectName("moduleDescription")
        message.setWordWrap(True)
        message.setAlignment(Qt.AlignCenter)
        message.setStyleSheet("font-size: 16px;")
        layout.addWidget(message)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(16)

        self.restart_btn = QPushButton("Restart Now")
        self.restart_btn.setFixedSize(160, 48)
        self.restart_btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #1e1e2e;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #74c7ec;
            }
        """)
        self.restart_btn.clicked.connect(self.restart_system)
        btn_layout.addWidget(self.restart_btn)

        self.shutdown_btn = QPushButton("Shutdown")
        self.shutdown_btn.setFixedSize(160, 48)
        self.shutdown_btn.setStyleSheet("""
            QPushButton {
                background-color: #313244;
                color: #cdd6f4;
                border: 2px solid #45475a;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45475a;
                border-color: #89b4fa;
            }
        """)
        self.shutdown_btn.clicked.connect(self.shutdown_system)
        btn_layout.addWidget(self.shutdown_btn)

        layout.addLayout(btn_layout)

    def restart_system(self):
        import subprocess
        subprocess.run(["systemctl", "reboot"])

    def shutdown_system(self):
        import subprocess
        subprocess.run(["systemctl", "poweroff"])


class FinishedModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = FinishedWidget()
        return self.widget

    def isNextEnabled(self):
        return False

    def isBackEnabled(self):
        return False

    def validate(self):
        return True

    def getConfiguration(self):
        return {}


def create():
    return FinishedModule()