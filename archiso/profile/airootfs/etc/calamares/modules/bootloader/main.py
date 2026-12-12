#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Bootloader Module
# GRUB-only bootloader installation
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import os
import subprocess
from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QCheckBox, QComboBox,
    QGroupBox, QGridLayout, QLineEdit, QSpinBox
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class BootloaderWidget(QWidget):
    """Bootloader configuration widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'bootloader': 'grub',
            'efi_directory': '/boot/efi',
            'install_grub': True,
            'grub_theme': 'greatyiso',
            'kernel_parameters': {
                'default': 'quiet loglevel=3 rd.udev.log_priority=3 vga=current',
                'nvidia': 'nvidia_drm.modeset=1',
                'hibernation': 'resume=UUID={swap_uuid}'
            },
            'os_prober': True,
            'timeout': 5,
            'gfxmode': 'auto',
            'background': '/usr/share/grub/themes/greatyiso/background.png'
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Bootloader Configuration")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Configure GRUB bootloader settings. GRUB is the only supported bootloader for GreatyISO."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Bootloader info (read-only since GRUB is mandatory)
        info_group = QGroupBox("Bootloader")
        info_layout = QGridLayout(info_group)

        info_layout.addWidget(QLabel("Bootloader:"), 0, 0)
        bootloader_label = QLabel("GRUB 2 (mandatory)")
        bootloader_label.setStyleSheet("color: #89b4fa; font-weight: bold;")
        info_layout.addWidget(bootloader_label, 0, 1)

        info_layout.addWidget(QLabel("EFI Directory:"), 1, 0)
        efi_label = QLabel(self.config['efi_directory'])
        efi_label.setStyleSheet("color: #cdd6f4;")
        info_layout.addWidget(efi_label, 1, 1)

        info_layout.addWidget(QLabel("Theme:"), 2, 0)
        theme_label = QLabel(self.config['grub_theme'])
        theme_label.setStyleSheet("color: #cdd6f4;")
        info_layout.addWidget(theme_label, 2, 1)

        layout.addWidget(info_group)

        # Kernel parameters
        kernel_group = QGroupBox("Kernel Parameters")
        kernel_layout = QVBoxLayout(kernel_group)

        # Default parameters
        default_params = self.config['kernel_parameters']['default']
        self.default_params_edit = QLineEdit(default_params)
        self.default_params_edit.setPlaceholderText("Default kernel parameters")
        kernel_layout.addWidget(QLabel("Default parameters:"))
        kernel_layout.addWidget(self.default_params_edit)

        # NVIDIA parameters
        nvidia_params = self.config['kernel_parameters']['nvidia']
        self.nvidia_params_edit = QLineEdit(nvidia_params)
        self.nvidia_params_edit.setPlaceholderText("NVIDIA-specific parameters")
        kernel_layout.addWidget(QLabel("NVIDIA parameters (added when NVIDIA drivers selected):"))
        kernel_layout.addWidget(self.nvidia_params_edit)

        # Hibernation parameters (template)
        hibernation_params = self.config['kernel_parameters']['hibernation']
        self.hibernation_params_edit = QLineEdit(hibernation_params)
        self.hibernation_params_edit.setPlaceholderText("Hibernation parameters (UUID will be substituted)")
        kernel_layout.addWidget(QLabel("Hibernation parameters (used when swap with hibernation enabled):"))
        kernel_layout.addWidget(self.hibernation_params_edit)

        layout.addWidget(kernel_group)

        # GRUB options
        grub_group = QGroupBox("GRUB Options")
        grub_layout = QGridLayout(grub_group)

        self.os_prober_check = QCheckBox("Enable os-prober (detect other operating systems)")
        self.os_prober_check.setChecked(self.config['os_prober'])
        grub_layout.addWidget(self.os_prober_check, 0, 0, 1, 2)

        grub_layout.addWidget(QLabel("Timeout (seconds):"), 1, 0)
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(0, 60)
        self.timeout_spin.setValue(self.config['timeout'])
        grub_layout.addWidget(self.timeout_spin, 1, 1)

        grub_layout.addWidget(QLabel("GFX Mode:"), 2, 0)
        self.gfxmode_combo = QComboBox()
        self.gfxmode_combo.addItems(["auto", "1920x1080", "1366x768", "1024x768", "keep"])
        self.gfxmode_combo.setCurrentText(self.config['gfxmode'])
        grub_layout.addWidget(self.gfxmode_combo, 2, 1)

        layout.addWidget(grub_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        return {
            'bootloader': 'grub',
            'efi_directory': self.config['efi_directory'],
            'install_grub': True,
            'grub_theme': self.config['grub_theme'],
            'kernel_parameters': {
                'default': self.default_params_edit.text(),
                'nvidia': self.nvidia_params_edit.text(),
                'hibernation': self.hibernation_params_edit.text()
            },
            'os_prober': self.os_prober_check.isChecked(),
            'timeout': self.timeout_spin.value(),
            'gfxmode': self.gfxmode_combo.currentText(),
            'background': self.config['background']
        }


class BootloaderModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = BootloaderWidget()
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
    return BootloaderModule()