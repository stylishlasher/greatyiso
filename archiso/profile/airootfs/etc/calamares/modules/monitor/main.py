#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Monitor Refresh Rate Module
# Configure monitor refresh rate for DE/WM
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import subprocess
import re
from typing import Dict, List, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QRadioButton, QButtonGroup,
    QGroupBox, QGridLayout, QFrame, QSpinBox, QComboBox
)
from PySide6.QtCore import Qt

from calamares.utils.installer import install_log
from calamares.modules import Module


class MonitorWidget(QWidget):
    """Monitor refresh rate configuration widget"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = self.load_config()
        self.monitors = self.detect_monitors()
        self.setup_ui()

    def load_config(self) -> Dict:
        return {
            'auto_detect': True,
            'modes': [
                {'id': 'max', 'name': 'Maximum Available', 'label': 'Maximum Available (Auto-detect)', 'description': 'Automatically detect and use the highest supported refresh rate', 'default': True},
                {'id': '60', 'name': '60 Hz', 'label': '60 Hz', 'description': 'Standard 60 Hz refresh rate'},
                {'id': '75', 'name': '75 Hz', 'label': '75 Hz', 'description': '75 Hz refresh rate'},
                {'id': '120', 'name': '120 Hz', 'label': '120 Hz', 'description': 'High refresh rate 120 Hz'},
                {'id': '144', 'name': '144 Hz', 'label': '144 Hz', 'description': 'High refresh rate 144 Hz'},
                {'id': '165', 'name': '165 Hz', 'label': '165 Hz', 'description': 'High refresh rate 165 Hz'},
                {'id': '240', 'name': '240 Hz', 'label': '240 Hz', 'description': 'High refresh rate 240 Hz'},
                {'id': 'custom', 'name': 'Custom', 'label': 'Custom Refresh Rate', 'description': 'Specify a custom refresh rate'}
            ],
            'apply_to': ['hyprland', 'niri', 'mangowm', 'umbriel', 'kde-plasma', 'xfce']
        }

    def detect_monitors(self) -> List[Dict]:
        """Detect connected monitors and their supported refresh rates"""
        monitors = []

        try:
            # Try using xrandr for X11
            result = subprocess.run(
                ['xrandr', '--query'],
                capture_output=True, text=True, timeout=5
            )

            current_monitor = None
            for line in result.stdout.split('\n'):
                line = line.strip()
                if ' connected' in line and not line.startswith(' '):
                    # New monitor
                    parts = line.split()
                    name = parts[0]
                    current_monitor = {
                        'name': name,
                        'connected': True,
                        'modes': [],
                        'current_mode': None,
                        'preferred_mode': None
                    }
                    monitors.append(current_monitor)
                elif current_monitor and ' disconnected' in line:
                    current_monitor = None
                elif current_monitor and '*' in line:
                    # Current mode
                    mode_match = re.search(r'(\d+x\d+)\s+(\d+\.?\d*)\*', line)
                    if mode_match:
                        current_monitor['current_mode'] = {
                            'resolution': mode_match.group(1),
                            'refresh': float(mode_match.group(2))
                        }
                elif current_monitor and '+' in line:
                    # Preferred mode
                    mode_match = re.search(r'(\d+x\d+)\s+(\d+\.?\d*)\+', line)
                    if mode_match:
                        current_monitor['preferred_mode'] = {
                            'resolution': mode_match.group(1),
                            'refresh': float(mode_match.group(2))
                        }
                elif current_monitor and line and not line.startswith(' '):
                    # Mode line
                    mode_match = re.search(r'(\d+x\d+)\s+(\d+\.?\d*)', line)
                    if mode_match:
                        current_monitor['modes'].append({
                            'resolution': mode_match.group(1),
                            'refresh': float(mode_match.group(2))
                        })

        except Exception as e:
            install_log.warning(f"Could not detect monitors via xrandr: {e}")

        # Also try to get max refresh rate per monitor
        for monitor in monitors:
            max_refresh = 0
            for mode in monitor['modes']:
                if mode['refresh'] > max_refresh:
                    max_refresh = mode['refresh']
            monitor['max_refresh'] = max_refresh

        return monitors

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Monitor Refresh Rate")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        subtitle = QLabel(
            "Configure the display refresh rate for your selected desktop environment or window manager. "
            "The maximum available option will automatically detect the highest supported rate."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Detected monitors info
        if self.monitors:
            monitor_group = QGroupBox("Detected Monitors")
            monitor_layout = QVBoxLayout(monitor_group)

            for monitor in self.monitors:
                info_text = f"<b>{monitor['name']}</b>"
                if monitor.get('current_mode'):
                    info_text += f" - Current: {monitor['current_mode']['resolution']} @ {monitor['current_mode']['refresh']:.0f}Hz"
                if monitor.get('preferred_mode'):
                    info_text += f" - Preferred: {monitor['preferred_mode']['resolution']} @ {monitor['preferred_mode']['refresh']:.0f}Hz"
                if monitor.get('max_refresh'):
                    info_text += f" - Max: {monitor['max_refresh']:.0f}Hz"

                label = QLabel(info_text)
                label.setStyleSheet("color: #cdd6f4;")
                label.setTextFormat(Qt.RichText)
                monitor_layout.addWidget(label)

            layout.addWidget(monitor_group)

        # Refresh rate selection
        rate_group = QGroupBox("Refresh Rate Selection")
        rate_layout = QVBoxLayout(rate_group)

        self.rate_buttons = QButtonGroup(self)

        for i, mode in enumerate(self.config['modes']):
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
            rb.setProperty("mode_id", mode['id'])
            rb.setProperty("mode_name", mode['name'])
            if mode.get('default'):
                rb.setChecked(True)
            self.rate_buttons.addButton(rb, i)
            frame_layout.addWidget(rb, 0, 0, 2, 1, Qt.AlignTop | Qt.AlignLeft)

            name_label = QLabel(mode['label'])
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold; font-size: 14px;")
            frame_layout.addWidget(name_label, 0, 1)

            desc_label = QLabel(mode['description'])
            desc_label.setStyleSheet("color: #a6adc8;")
            frame_layout.addWidget(desc_label, 1, 1)

            rate_layout.addWidget(frame)

        # Custom refresh rate input (shown when custom selected)
        self.custom_frame = QFrame()
        self.custom_frame.setVisible(False)
        custom_layout = QGridLayout(self.custom_frame)
        custom_layout.addWidget(QLabel("Custom refresh rate (Hz):"), 0, 0)
        self.custom_spin = QSpinBox()
        self.custom_spin.setRange(30, 500)
        self.custom_spin.setValue(144)
        custom_layout.addWidget(self.custom_spin, 0, 1)
        rate_layout.addWidget(self.custom_frame)

        # Connect custom mode
        for btn in self.rate_buttons.buttons():
            if btn.property("mode_id") == 'custom':
                rb = btn
                rb.toggled.connect(self.custom_frame.setVisible)
                break

        layout.addWidget(rate_group)

        layout.addStretch()

    def get_configuration(self) -> Dict:
        checked_button = self.rate_buttons.checkedButton()
        if not checked_button:
            return {}

        mode_id = checked_button.property("mode_id")
        mode_name = checked_button.property("mode_name")

        config = {
            'mode': mode_id,
            'mode_name': mode_name,
            'monitors': self.monitors
        }

        if mode_id == 'custom':
            config['custom_rate'] = self.custom_spin.value()
        elif mode_id == 'max' and self.monitors:
            # Use the maximum detected refresh rate
            max_rates = [m.get('max_refresh', 60) for m in self.monitors]
            config['max_rate'] = max(max_rates) if max_rates else 60

        return config


class MonitorModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
        self.widget = MonitorWidget()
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
    return MonitorModule()