#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Kernel Selection Module
# Select kernels and configure GRUB boot priority
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QCheckBox, QGroupBox,
    QGridLayout, QListWidget, QListWidgetItem, QAbstractItemView,
    QPushButton, QHBoxLayout
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class KernelWidget(QWidget):
    """Kernel selection and boot order widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'kernels': [
                {
                    'id': 'linux',
                    'name': 'linux',
                    'label': 'Linux (Stable)',
                    'description': 'Latest stable Linux kernel from Arch repositories',
                    'default': True,
                    'recommended': True
                },
                {
                    'id': 'linux-cachyos',
                    'name': 'linux-cachyos',
                    'label': 'Linux CachyOS',
                    'description': 'CachyOS optimized kernel with BORE scheduler and performance patches',
                    'default': True,
                    'recommended': True
                },
                {
                    'id': 'linux-lts',
                    'name': 'linux-lts',
                    'label': 'Linux LTS',
                    'description': 'Long-term support kernel for maximum stability',
                    'default': False,
                    'recommended': True
                },
                {
                    'id': 'linux-zen',
                    'name': 'linux-zen',
                    'label': 'Linux Zen',
                    'description': 'Zen kernel optimized for desktop responsiveness and gaming',
                    'default': False,
                    'recommended': True
                }
            ],
            'grub_boot_order': {
                'enabled': True,
                'default_first': 'linux-cachyos'
            }
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Kernel Selection")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select which Linux kernels to install. At least one kernel is required. "
            "You can also configure the default boot order in GRUB."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Kernel selection
        kernel_group = QGroupBox("Kernels to Install")
        kernel_layout = QVBoxLayout(kernel_group)

        self.kernel_checkboxes = {}
        for kernel in self.config['kernels']:
            cb = QCheckBox(kernel['label'])
            cb.setToolTip(kernel['description'])
            cb.setChecked(kernel['default'])
            cb.setProperty("kernel_id", kernel['id'])
            cb.setProperty("kernel_name", kernel['name'])

            # Add recommended badge
            if kernel['recommended']:
                cb.setText(f"{kernel['label']}  ✓ Recommended")

            cb.stateChanged.connect(self.on_kernel_changed)
            kernel_layout.addWidget(cb)
            self.kernel_checkboxes[kernel['id']] = cb

        # Warning if none selected
        self.warning_label = QLabel("⚠ At least one kernel must be selected!")
        self.warning_label.setStyleSheet("color: #f38ba8; font-weight: bold;")
        self.warning_label.hide()
        kernel_layout.addWidget(self.warning_label)

        layout.addWidget(kernel_group)

        # Boot order configuration
        if self.config['grub_boot_order']['enabled']:
            boot_group = QGroupBox("GRUB Default Boot Order")
            boot_layout = QVBoxLayout(boot_group)

            boot_layout.addWidget(QLabel(
                "Drag kernels to reorder. The first kernel will be the default in GRUB."
            ))

            self.boot_order_list = QListWidget()
            self.boot_order_list.setDragDropMode(QAbstractItemView.InternalMove)
            self.boot_order_list.setSelectionMode(QAbstractItemView.SingleSelection)
            self.boot_order_list.setMaximumHeight(150)

            for kernel in self.config['kernels']:
                item = QListWidgetItem(kernel['label'])
                item.setData(Qt.UserRole, kernel['id'])
                item.setFlags(item.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
                # Only show selected kernels initially
                if kernel['default']:
                    self.boot_order_list.addItem(item)
                else:
                    # Store for later
                    item.setData(Qt.UserRole + 1, False)  # Not currently in list
                    pass

            self.boot_order_list.model().rowsMoved.connect(self.on_order_changed)
            boot_layout.addWidget(self.boot_order_list)

            # Buttons to add/remove from boot order
            btn_layout = QHBoxLayout()
            self.add_to_order_btn = QPushButton("Add Selected to Boot Order")
            self.add_to_order_btn.clicked.connect(self.add_to_boot_order)
            self.remove_from_order_btn = QPushButton("Remove from Boot Order")
            self.remove_from_order_btn.clicked.connect(self.remove_from_boot_order)
            btn_layout.addWidget(self.add_to_order_btn)
            btn_layout.addWidget(self.remove_from_order_btn)
            boot_layout.addLayout(btn_layout)

            layout.addWidget(boot_group)

        layout.addStretch()

        # Initialize boot order list
        self.update_boot_order_list()

    def on_kernel_changed(self, state: int):
        """Handle kernel checkbox change"""
        sender = self.sender()
        kernel_id = sender.property("kernel_id")
        kernel_name = sender.property("kernel_name")

        # Update boot order list
        self.update_boot_order_list()

        # Check if at least one kernel is selected
        any_selected = any(cb.isChecked() for cb in self.kernel_checkboxes.values())
        self.warning_label.setVisible(not any_selected)

    def update_boot_order_list(self):
        """Update the boot order list based on selected kernels"""
        self.boot_order_list.clear()

        # Add selected kernels in current order
        for kernel in self.config['kernels']:
            if self.kernel_checkboxes[kernel['id']].isChecked():
                item = QListWidgetItem(kernel['label'])
                item.setData(Qt.UserRole, kernel['id'])
                item.setFlags(item.flags() | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
                self.boot_order_list.addItem(item)

    def add_to_boot_order(self):
        """Add selected kernel to boot order"""
        # This is handled by the checkbox - just refresh
        self.update_boot_order_list()

    def remove_from_boot_order(self):
        """Remove kernel from boot order (uncheck it)"""
        current = self.boot_order_list.currentItem()
        if current:
            kernel_id = current.data(Qt.UserRole)
            if kernel_id in self.kernel_checkboxes:
                self.kernel_checkboxes[kernel_id].setChecked(False)

    def on_order_changed(self):
        """Handle boot order change"""
        # Order is automatically maintained by the list widget
        pass

    def get_configuration(self) -> Dict:
        selected_kernels = []
        boot_order = []

        for kernel in self.config['kernels']:
            if self.kernel_checkboxes[kernel['id']].isChecked():
                selected_kernels.append(kernel['name'])

        # Get boot order from list
        for i in range(self.boot_order_list.count()):
            item = self.boot_order_list.item(i)
            kernel_id = item.data(Qt.UserRole)
            if kernel_id:
                # Find kernel name
                for k in self.config['kernels']:
                    if k['id'] == kernel_id:
                        boot_order.append(k['name'])
                        break

        return {
            'selected_kernels': selected_kernels,
            'boot_order': boot_order,
            'default_kernel': boot_order[0] if boot_order else (selected_kernels[0] if selected_kernels else 'linux')
        }


class KernelModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = KernelWidget()
        return self.widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def validate(self):
        if self.widget:
            config = self.widget.get_configuration()
            if not config['selected_kernels']:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(
                    self.widget, "No Kernel Selected",
                    "At least one kernel must be selected for installation."
                )
                return False
        return True

    def getConfiguration(self):
        if self.widget:
            return self.widget.get_configuration()
        return {}


def create():
    return KernelModule()