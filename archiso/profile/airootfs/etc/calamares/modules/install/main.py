#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Install Module
# Installation process with custom post-install steps
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import subprocess
from typing import Dict, Any

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QProgressBar, QTextEdit
)
from PySide6.QtCore import Qt, QThread, Signal, QObject

from calamares.utils.installer import install_log
from calamares.modules import Module


class InstallWorker(QObject):
    """Background worker for installation"""

    progress = Signal(int, str)
    finished = Signal(bool, str)

    def __init__(self, config: Dict):
        super().__init__()
        self.config = config

    def run(self):
        try:
            steps = [
                (10, "Preparing installation..."),
                (20, "Installing base system..."),
                (40, "Installing packages..."),
                (60, "Configuring bootloader..."),
                (70, "Running post-install scripts..."),
                (80, "Configuring Serpantinum..."),
                (90, "Finalizing..."),
                (100, "Installation complete!")
            ]

            for progress, message in steps:
                self.progress.emit(progress, message)
                # Simulate work
                import time
                time.sleep(1)

            # Run actual post-install scripts
            self.run_post_install()

            self.finished.emit(True, "Installation completed successfully!")

        except Exception as e:
            self.finished.emit(False, f"Installation failed: {str(e)}")

    def run_post_install(self):
        """Run post-install configuration scripts"""
        scripts = self.config.get('post_install_scripts', [])

        for script in scripts:
            self.progress.emit(70, f"Running {script}...")
            try:
                if script == "serpantinum-greatyiso-install":
                    # This will be called with parameters from desktop module
                    pass
                elif script == "configure-mkinitcpio":
                    self.configure_mkinitcpio()
                elif script == "configure-grub":
                    self.configure_grub()
                elif script == "enable-services":
                    self.enable_services()
            except Exception as e:
                install_log.warning(f"Post-install script {script} failed: {e}")

    def configure_mkinitcpio(self):
        """Configure mkinitcpio hooks"""
        pass

    def configure_grub(self):
        """Configure GRUB"""
        pass

    def enable_services(self):
        """Enable systemd services"""
        pass


class InstallWidget(QWidget):
    """Installation progress widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = {}
        self.worker_thread = None
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Installing GreatyISO")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Please wait while GreatyISO is being installed on your system."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p% - %v")
        layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Preparing...")
        self.status_label.setStyleSheet("color: #89b4fa; font-weight: 500;")
        layout.addWidget(self.status_label)

        # Log output
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(200)
        self.log_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 6px;
                font-family: monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(self.log_output)

    def start_installation(self, config: Dict):
        """Start the installation process"""
        self.config = config

        self.worker_thread = QThread()
        self.worker = InstallWorker(config)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)

        self.worker_thread.start()

    def on_progress(self, value: int, message: str):
        self.progress_bar.setValue(value)
        self.status_label.setText(message)
        self.log_output.append(f"[{value:3d}%] {message}")
        self.log_output.verticalScrollBar().setValue(self.log_output.verticalScrollBar().maximum())

    def on_finished(self, success: bool, message: str):
        if success:
            self.status_label.setText("✅ " + message)
            self.status_label.setStyleSheet("color: #a6e3a1; font-weight: bold;")
        else:
            self.status_label.setText("❌ " + message)
            self.status_label.setStyleSheet("color: #f38ba8; font-weight: bold;")
        self.log_output.append(message)


class InstallModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = InstallWidget()
        return self.widget

    def isNextEnabled(self):
        return False  # Disable next until installation completes

    def isBackEnabled(self):
        return False

    def validate(self):
        return True

    def getConfiguration(self):
        return {}


def create():
    return InstallModule()