#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Firewall Module
# Select and configure firewall
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from typing import Dict, List

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QFrame, QCheckBox
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class FirewallWidget(QWidget):
    """Firewall selection widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'firewalls': [
                {
                    'id': 'ufw',
                    'name': 'ufw',
                    'label': 'UFW (Uncomplicated Firewall)',
                    'description': 'Simple, easy-to-use firewall frontend for iptables/nftables',
                    'default': True,
                    'packages': ['ufw'],
                    'service': 'ufw.service',
                    'default_policy': 'deny incoming, allow outgoing',
                    'gui': 'gufw'
                },
                {
                    'id': 'firewalld',
                    'name': 'firewalld',
                    'label': 'firewalld',
                    'description': 'Dynamic firewall manager with D-Bus interface and zones',
                    'default': False,
                    'packages': ['firewalld'],
                    'service': 'firewalld.service',
                    'default_zone': 'public',
                    'gui': 'firewall-config'
                }
            ],
            'enable_by_default': True,
            'default_rules': ['allow ssh', 'allow dhcp', 'allow mdns']
        }

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Firewall")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Select a firewall to protect your system. Both options provide excellent protection "
            "with different management approaches."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self.firewall_buttons = QButtonGroup(self)

        for i, fw in enumerate(self.config['firewalls']):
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
            rb.setProperty("firewall_id", fw['id'])
            rb.setProperty("firewall_name", fw['name'])
            rb.setProperty("firewall_packages", fw['packages'])
            rb.setProperty("firewall_service", fw['service'])
            if fw['default']:
                rb.setChecked(True)
            self.firewall_buttons.addButton(rb, i)
            frame_layout.addWidget(rb, 0, 0, 3, 1, Qt.AlignTop | Qt.AlignLeft)

            name_label = QLabel(fw['label'])
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
            frame_layout.addWidget(name_label, 0, 1)

            desc_label = QLabel(fw['description'])
            desc_label.setStyleSheet("color: #a6adc8;")
            desc_label.setWordWrap(True)
            frame_layout.addWidget(desc_label, 1, 1)

            # Details
            if fw['id'] == 'ufw':
                detail_text = f"Policy: {fw['default_policy']} | GUI: {fw['gui']}"
            else:
                detail_text = f"Default zone: {fw['default_zone']} | GUI: {fw['gui']}"
            detail_label = QLabel(detail_text)
            detail_label.setStyleSheet("color: #6c7086; font-size: 11px;")
            frame_layout.addWidget(detail_label, 2, 1)

            layout.addWidget(frame)

        # Enable by default
        enable_group = QGroupBox("Firewall Activation")
        enable_layout = QVBoxLayout(enable_group)

        self.enable_check = QCheckBox("Enable firewall on boot (recommended)")
        self.enable_check.setChecked(self.config['enable_by_default'])
        enable_layout.addWidget(self.enable_check)

        # Default rules
        rules_text = "Default rules to be applied: " + ", ".join(self.config['default_rules'])
        rules_label = QLabel(rules_text)
        rules_label.setStyleSheet("color: #6c7086; font-size: 11px;")
        enable_layout.addWidget(rules_label)

        layout.addWidget(enable_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.firewall_buttons.checkedButton()
        if not checked_button:
            return {}

        firewall_id = checked_button.property("firewall_id")
        firewall_name = checked_button.property("firewall_name")
        firewall_packages = checked_button.property("firewall_packages")
        firewall_service = checked_button.property("firewall_service")

        return {
            'selected_firewall': firewall_id,
            'firewall_name': firewall_name,
            'packages': firewall_packages,
            'service': firewall_service,
            'enable_on_boot': self.enable_check.isChecked(),
            'default_rules': self.config['default_rules']
        }


class FirewallModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = FirewallWidget()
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
    return FirewallModule()