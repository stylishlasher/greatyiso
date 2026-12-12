#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Partition Module
# Custom partition module with swap calculation and btrfs subvolumes
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import os
import subprocess
import json
import math
from typing import Dict, List, Optional, Tuple

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QGroupBox, QGridLayout, QRadioButton, QButtonGroup,
    QCheckBox, QSpinBox, QDoubleSpinBox, QScrollArea,
    QFrame, QPushButton, QMessageBox, QSlider
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont

from calamares.utils.installer import install_log
from calamares.modules import Module
from calamares.utils import Partition


class GreatyisoPartitionWidget(QWidget):
    """Custom partition widget for GreatyISO"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.ram_gb = self.get_system_ram_gb()
        self.setup_ui()

    def load_config(self) -> Dict:
        """Load module configuration"""
        config_path = os.path.join(os.path.dirname(__file__), "module.desc")
        # For now, use defaults
        return {
            'filesystems': {
                'ext4': {
                    'name': 'ext4',
                    'label': 'ext4 (Traditional)',
                    'presets': {
                        'no-swap': {'name': 'No Swap', 'swap': False, 'hibernation': False},
                        'optimal-swap': {'name': 'Optimal Swap', 'swap': True, 'hibernation': False, 'calculation': 'optimal'},
                        'hibernation-swap': {'name': 'Hibernation Swap', 'swap': True, 'hibernation': True, 'calculation': 'hibernation'}
                    }
                },
                'btrfs': {
                    'name': 'btrfs',
                    'label': 'btrfs (Modern)',
                    'presets': {
                        'no-swap': {'name': 'No Swap', 'swap': False, 'hibernation': False},
                        'optimal-swap': {'name': 'Optimal Swap', 'swap': True, 'hibernation': False, 'calculation': 'optimal'},
                        'hibernation-swap': {'name': 'Hibernation Swap', 'swap': True, 'hibernation': True, 'calculation': 'hibernation'}
                    },
                    'subvolumes': [
                        {'name': '@', 'mountpoint': '/', 'options': 'compress=zstd,noatime'},
                        {'name': '@home', 'mountpoint': '/home', 'options': 'compress=zstd,noatime'},
                        {'name': '@cache', 'mountpoint': '/var/cache', 'options': 'compress=zstd,noatime'},
                        {'name': '@log', 'mountpoint': '/var/log', 'options': 'compress=zstd,noatime'},
                        {'name': '@snapshots', 'mountpoint': '/.snapshots', 'options': 'compress=zstd,noatime'}
                    ],
                    'snapshots': {'enabled': True, 'tool': 'snapper', 'grub_btrfs': True, 'snap_pac': True}
                }
            },
            'modes': [
                {'id': 'manual', 'name': 'Manual Partitioning'},
                {'id': 'alongside', 'name': 'Install Alongside'},
                {'id': 'replace', 'name': 'Replace a Partition'},
                {'id': 'erase', 'name': 'Erase Disk'}
            ],
            'default_filesystem': 'btrfs',
            'default_preset': 'optimal-swap',
            'swap_calculation': {
                'optimal': {'formula': 'if ram < 2: 2*ram; elif ram < 8: ram + 2; elif ram < 64: ram/2 + 2; else: 4'},
                'hibernation': {'formula': 'ram + 2'}
            }
        }

    def get_system_ram_gb(self) -> float:
        """Get system RAM in GB"""
        try:
            with open('/proc/meminfo', 'r') as f:
                meminfo = f.read()
            import re
            total_kb = int(re.search(r'MemTotal:\s+(\d+)', meminfo).group(1))
            return round(total_kb / 1024 / 1024, 1)
        except:
            return 8.0  # Default fallback

    def calculate_swap(self, calculation: str) -> float:
        """Calculate swap size based on RAM and calculation method"""
        ram = self.ram_gb

        if calculation == 'optimal':
            if ram < 2:
                return round(2 * ram, 1)
            elif ram < 8:
                return round(ram + 2, 1)
            elif ram < 64:
                return round(ram / 2 + 2, 1)
            else:
                return 4.0
        elif calculation == 'hibernation':
            return round(ram + 2, 1)
        else:
            return 0.0

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Title
        title = QLabel("Disk Partitioning")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel(
            f"Configure disk partitioning. Detected RAM: {self.ram_gb} GB. "
            "Choose filesystem, partitioning mode, and swap configuration."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Filesystem selection
        fs_group = QGroupBox("Filesystem")
        fs_layout = QVBoxLayout(fs_group)

        self.fs_combo = QComboBox()
        for fs_key, fs_info in self.config['filesystems'].items():
            self.fs_combo.addItem(fs_info['label'], fs_key)
        self.fs_combo.setCurrentText(
            self.config['filesystems'][self.config['default_filesystem']]['label']
        )
        self.fs_combo.currentIndexChanged.connect(self.on_filesystem_changed)

        fs_layout.addWidget(QLabel("Select filesystem:"))
        fs_layout.addWidget(self.fs_combo)

        # Filesystem description
        self.fs_desc_label = QLabel()
        self.fs_desc_label.setWordWrap(True)
        self.fs_desc_label.setStyleSheet("color: #a6adc8; padding: 8px;")
        fs_layout.addWidget(self.fs_desc_label)

        layout.addWidget(fs_group)

        # Partition mode
        mode_group = QGroupBox("Partitioning Mode")
        mode_layout = QVBoxLayout(mode_group)

        self.mode_buttons = QButtonGroup(self)
        for i, mode in enumerate(self.config['modes']):
            rb = QRadioButton(mode['name'])
            rb.setProperty("mode_id", mode['id'])
            rb.setToolTip(mode['description'])
            if mode['id'] == 'erase':
                rb.setChecked(True)
            self.mode_buttons.addButton(rb, i)
            mode_layout.addWidget(rb)

        layout.addWidget(mode_group)

        # Preset selection (only for erase mode)
        self.preset_group = QGroupBox("Preset Configuration")
        self.preset_layout = QVBoxLayout(self.preset_group)

        self.preset_combo = QComboBox()
        self.preset_combo.currentIndexChanged.connect(self.on_preset_changed)
        self.preset_layout.addWidget(QLabel("Select preset:"))
        self.preset_layout.addWidget(self.preset_combo)

        # Swap info display
        self.swap_info_label = QLabel()
        self.swap_info_label.setWordWrap(True)
        self.swap_info_label.setStyleSheet("color: #89b4fa; padding: 8px; background-color: #313244; border-radius: 6px;")
        self.preset_layout.addWidget(self.swap_info_label)

        # Btrfs specific options
        self.btrfs_options_frame = QFrame()
        self.btrfs_options_layout = QVBoxLayout(self.btrfs_options_frame)

        self.snapshots_check = QCheckBox("Enable automatic snapshots (snapper + grub-btrfs)")
        self.snapshots_check.setChecked(True)
        self.btrfs_options_layout.addWidget(self.snapshots_check)

        self.snap_pac_check = QCheckBox("Enable snap-pac (automatic snapshots on package updates)")
        self.snap_pac_check.setChecked(True)
        self.btrfs_options_layout.addWidget(self.snap_pac_check)

        self.preset_layout.addWidget(self.btrfs_options_frame)

        layout.addWidget(self.preset_group)

        # Encryption
        crypto_group = QGroupBox("Encryption")
        crypto_layout = QVBoxLayout(crypto_group)

        self.encrypt_check = QCheckBox("Encrypt system partition (LUKS2)")
        self.encrypt_check.setToolTip("Encrypts the root partition. You will need to enter a passphrase on boot.")
        crypto_layout.addWidget(self.encrypt_check)

        layout.addWidget(crypto_group)

        # Disk selection (for erase mode)
        self.disk_group = QGroupBox("Target Disk")
        self.disk_layout = QVBoxLayout(self.disk_group)

        self.disk_combo = QComboBox()
        self.populate_disks()
        self.disk_layout.addWidget(QLabel("Select target disk:"))
        self.disk_layout.addWidget(self.disk_combo)

        self.disk_info_label = QLabel()
        self.disk_info_label.setWordWrap(True)
        self.disk_info_label.setStyleSheet("color: #a6adc8;")
        self.disk_layout.addWidget(self.disk_info_label)

        layout.addWidget(self.disk_group)

        layout.addStretch()

        # Initialize UI state
        self.on_filesystem_changed(0)
        self.update_mode_ui()

    def populate_disks(self):
        """Populate disk combo box with available disks"""
        try:
            result = subprocess.run(
                ['lsblk', '-J', '-o', 'NAME,SIZE,MODEL,TRAN,TYPE'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                data = json.loads(result.stdout)
                for device in data.get('blockdevices', []):
                    if device.get('type') == 'disk':
                        name = device.get('name', '')
                        size = device.get('size', 'Unknown')
                        model = device.get('model', 'Unknown')
                        tran = device.get('tran', 'unknown')
                        self.disk_combo.addItem(
                            f"/dev/{name} ({size}) - {model} [{tran}]",
                            f"/dev/{name}"
                        )
        except Exception as e:
            install_log.error(f"Failed to populate disks: {e}")

    def on_filesystem_changed(self, index: int):
        """Handle filesystem selection change"""
        fs_key = self.fs_combo.currentData()
        fs_info = self.config['filesystems'][fs_key]

        # Update description
        self.fs_desc_label.setText(fs_info.get('description', ''))

        # Update presets
        self.preset_combo.clear()
        for preset_id, preset_info in fs_info['presets'].items():
            swap_size = 0
            if preset_info.get('swap'):
                swap_size = self.calculate_swap(preset_info.get('calculation', 'optimal'))
            label = preset_info['name']
            if swap_size > 0:
                label += f" ({swap_size} GB swap)"
            self.preset_combo.addItem(label, preset_id)

        # Set default preset
        default_preset = self.config['default_preset']
        idx = self.preset_combo.findData(default_preset)
        if idx >= 0:
            self.preset_combo.setCurrentIndex(idx)

        # Show/hide btrfs options
        self.btrfs_options_frame.setVisible(fs_key == 'btrfs')

        self.on_preset_changed(0)

    def on_preset_changed(self, index: int):
        """Handle preset selection change"""
        fs_key = self.fs_combo.currentData()
        preset_id = self.preset_combo.currentData()

        if fs_key in self.config['filesystems'] and preset_id in self.config['filesystems'][fs_key]['presets']:
            preset = self.config['filesystems'][fs_key]['presets'][preset_id]

            if preset.get('swap'):
                swap_size = self.calculate_swap(preset.get('calculation', 'optimal'))
                hibernation = preset.get('hibernation', False)

                text = f"Swap will be created: {swap_size} GB"
                if hibernation:
                    text += " (with hibernation support - resume=UUID will be added to kernel parameters)"
                self.swap_info_label.setText(text)
            else:
                self.swap_info_label.setText("No swap partition will be created. Hibernation will not be available.")

    def update_mode_ui(self):
        """Update UI based on selected mode"""
        checked_button = self.mode_buttons.checkedButton()
        if checked_button:
            mode_id = checked_button.property("mode_id")
            self.preset_group.setVisible(mode_id == 'erase')
            self.disk_group.setVisible(mode_id == 'erase')

    def get_configuration(self) -> Dict:
        """Get the current partition configuration"""
        fs_key = self.fs_combo.currentData()
        preset_id = self.preset_combo.currentData()
        mode_id = self.mode_buttons.checkedButton().property("mode_id") if self.mode_buttons.checkedButton() else 'erase'
        disk = self.disk_combo.currentData() if self.disk_combo.currentData() else ''

        config = {
            'filesystem': fs_key,
            'mode': mode_id,
            'disk': disk,
            'encrypt': self.encrypt_check.isChecked(),
            'preset': preset_id
        }

        if fs_key in self.config['filesystems'] and preset_id in self.config['filesystems'][fs_key]['presets']:
            preset = self.config['filesystems'][fs_key]['presets'][preset_id]
            config['swap'] = preset.get('swap', False)
            config['hibernation'] = preset.get('hibernation', False)
            config['swap_calculation'] = preset.get('calculation', 'optimal')
            config['swap_size_gb'] = self.calculate_swap(config['swap_calculation']) if config['swap'] else 0

        if fs_key == 'btrfs':
            config['subvolumes'] = self.config['filesystems']['btrfs']['subvolumes']
            config['snapshots'] = {
                'enabled': self.snapshots_check.isChecked(),
                'tool': 'snapper',
                'grub_btrfs': True,
                'snap_pac': self.snap_pac_check.isChecked()
            }

        return config


class GreatyisoPartitionModule(Module):
    """Calamares module for GreatyISO partitioning"""

    def __init__(self):
        super().__init__()
        self.widget = None
        self.configuration = {}

    def init(self):
        return True

    def createWidget(self):
        self.widget = GreatyisoPartitionWidget()
        return self.widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def validate(self):
        """Validate the configuration"""
        if not self.widget:
            return True

        config = self.widget.get_configuration()

        if config['mode'] == 'erase' and not config['disk']:
            QMessageBox.warning(
                self.widget, "No Disk Selected",
                "Please select a target disk for installation."
            )
            return False

        self.configuration = config
        return True

    def getConfiguration(self):
        return self.configuration


def create():
    return GreatyisoPartitionModule()