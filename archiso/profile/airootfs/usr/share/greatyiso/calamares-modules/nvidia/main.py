#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO NVIDIA Drivers Module
# NVIDIA GPU detection and driver installation
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import subprocess
import re
from typing import Dict, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QCheckBox, QRadioButton,
    QButtonGroup, QGroupBox, QGridLayout, QFrame
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class NvidiaWidget(QWidget):
    """NVIDIA driver selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.gpu_info = self.detect_nvidia_gpu()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'auto_detect': True,
            'drivers': [
                {
                    'id': 'nvidia-dkms',
                    'name': 'nvidia-dkms',
                    'label': 'NVIDIA DKMS (Recommended)',
                    'description': 'DKMS version - automatically rebuilds kernel modules on kernel updates',
                    'default': True,
                    'recommended': True,
                    'packages': ['nvidia-dkms', 'nvidia-utils', 'lib32-nvidia-utils', 'nvidia-settings']
                },
                {
                    'id': 'nvidia-open-dkms',
                    'name': 'nvidia-open-dkms',
                    'label': 'NVIDIA Open DKMS (Newer GPUs)',
                    'description': 'Open kernel module for Turing/Ampere+ GPUs (RTX 2000+)',
                    'default': False,
                    'recommended': False,
                    'packages': ['nvidia-open-dkms', 'nvidia-utils', 'lib32-nvidia-utils', 'nvidia-settings']
                },
                {
                    'id': 'nvidia',
                    'name': 'nvidia',
                    'label': 'NVIDIA (Pre-built)',
                    'description': 'Pre-built modules - must match kernel version exactly',
                    'default': False,
                    'recommended': False,
                    'packages': ['nvidia', 'nvidia-utils', 'lib32-nvidia-utils', 'nvidia-settings']
                }
            ],
            'kernel_parameters': [
                'nvidia_drm.modeset=1',
                'nvidia.NVreg_PreserveVideoMemoryAllocations=1'
            ],
            'mkinitcpio_modules': [
                'nvidia', 'nvidia_modeset', 'nvidia_uvm', 'nvidia_drm'
            ],
            'pacman_hook': True
        }

    def detect_nvidia_gpu(self) -> Optional[Dict]:
        """Detect NVIDIA GPU"""
        try:
            result = subprocess.run(
                ['lspci', '-nn', '-k'],
                capture_output=True, text=True, timeout=5
            )

            for line in result.stdout.split('\n'):
                if 'NVIDIA' in line and ('VGA' in line or '3D' in line or 'Display' in line):
                    # Extract model
                    model_match = re.search(r'\[([^\]]+)\]', line)
                    model = model_match.group(1) if model_match else 'Unknown NVIDIA GPU'

                    # Extract PCI ID
                    pci_match = re.search(r'(\w+:\w+\.\w+)', line)
                    pci_id = pci_match.group(1) if pci_match else ''

                    return {
                        'detected': True,
                        'model': model,
                        'pci_id': pci_id,
                        'line': line.strip()
                    }

        except Exception as e:
            install_log.error(f"Failed to detect NVIDIA GPU: {e}")

        return {'detected': False}

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("NVIDIA Drivers")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        if not self.gpu_info.get('detected', False):
            subtitle = QLabel(
                "No NVIDIA GPU detected. This module will be skipped."
            )
            subtitle.setObjectName("moduleDescription")
            subtitle.setWordWrap(True)
            layout.addWidget(subtitle)
            layout.addStretch()
            return

        # GPU info
        gpu_group = QGroupBox("Detected GPU")
        gpu_layout = QGridLayout(gpu_group)

        gpu_layout.addWidget(QLabel("Model:"), 0, 0)
        model_label = QLabel(self.gpu_info['model'])
        model_label.setStyleSheet("color: #89b4fa; font-weight: bold;")
        gpu_layout.addWidget(model_label, 0, 1)

        gpu_layout.addWidget(QLabel("PCI ID:"), 1, 0)
        pci_label = QLabel(self.gpu_info['pci_id'])
        pci_label.setStyleSheet("color: #cdd6f4;")
        gpu_layout.addWidget(pci_label, 1, 1)

        layout.addWidget(gpu_group)

        # Driver selection
        driver_group = QGroupBox("Driver Selection")
        driver_layout = QVBoxLayout(driver_group)

        self.driver_buttons = QButtonGroup(self)

        for i, driver in enumerate(self.config['drivers']):
            rb = QRadioButton(driver['label'])
            rb.setToolTip(driver['description'])
            rb.setChecked(driver['default'])
            rb.setProperty("driver_id", driver['id'])
            rb.setProperty("driver_packages", driver['packages'])

            if driver['recommended']:
                rb.setText(f"{driver['label']}  ✓ Recommended")

            self.driver_buttons.addButton(rb, i)
            driver_layout.addWidget(rb)

        layout.addWidget(driver_group)

        # Options
        options_group = QGroupBox("Additional Options")
        options_layout = QVBoxLayout(options_group)

        self.modeset_check = QCheckBox("Enable nvidia_drm.modeset=1 (required for Wayland)")
        self.modeset_check.setChecked(True)
        self.modeset_check.setToolTip("Required for proper Wayland support with NVIDIA")
        options_layout.addWidget(self.modeset_check)

        self.preserve_video_check = QCheckBox("Enable video memory preservation (NVreg_PreserveVideoMemoryAllocations=1)")
        self.preserve_video_check.setChecked(True)
        self.preserve_video_check.setToolTip("Helps with suspend/resume and VRAM management")
        options_layout.addWidget(self.preserve_video_check)

        self.pacman_hook_check = QCheckBox("Install pacman hook for automatic initramfs regeneration")
        self.pacman_hook_check.setChecked(True)
        self.pacman_hook_check.setToolTip("Automatically regenerates initramfs when NVIDIA/DKMS packages update")
        options_layout.addWidget(self.pacman_hook_check)

        layout.addWidget(options_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.driver_buttons.checkedButton()
        driver_id = checked_button.property("driver_id") if checked_button else 'nvidia-dkms'
        driver_packages = checked_button.property("driver_packages") if checked_button else ['nvidia-dkms', 'nvidia-utils', 'lib32-nvidia-utils', 'nvidia-settings']

        # Find selected driver config
        selected_driver = None
        for driver in self.config['drivers']:
            if driver['id'] == driver_id:
                selected_driver = driver
                break

        kernel_params = []
        if self.modeset_check.isChecked():
            kernel_params.append('nvidia_drm.modeset=1')
        if self.preserve_video_check.isChecked():
            kernel_params.append('nvidia.NVreg_PreserveVideoMemoryAllocations=1')

        return {
            'detected': self.gpu_info.get('detected', False),
            'gpu_model': self.gpu_info.get('model', ''),
            'driver': driver_id,
            'packages': selected_driver['packages'] if selected_driver else driver_packages,
            'kernel_parameters': kernel_params,
            'mkinitcpio_modules': self.config['mkinitcpio_modules'],
            'pacman_hook': self.pacman_hook_check.isChecked()
        }


class NvidiaModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = NvidiaWidget()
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
        return {'detected': False}


def create():
    return NvidiaModule()