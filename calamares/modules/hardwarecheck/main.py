#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Hardware Check Module
# Analyzes CPU, RAM, GPU, and disk to provide recommendations
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

import subprocess
import json
import os
import re
from typing import Dict, List, Tuple, Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QGroupBox, QGridLayout, QScrollArea, QFrame
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread, QObject
from PySide6.QtGui import QFont, QPixmap, QColor, QPalette

from calamares.utils.installer import install_log
from calamares.modules import Module


class HardwareDetector(QObject):
    """Background worker for hardware detection"""

    finished = Signal(dict)

    def run(self):
        hw_info = {}

        # CPU Info
        hw_info['cpu'] = self.get_cpu_info()

        # Memory Info
        hw_info['memory'] = self.get_memory_info()

        # GPU Info
        hw_info['gpu'] = self.get_gpu_info()

        # Disk Info
        hw_info['disk'] = self.get_disk_info()

        # System Info
        hw_info['system'] = self.get_system_info()

        self.finished.emit(hw_info)

    def get_cpu_info(self) -> Dict:
        info = {
            'model': 'Unknown',
            'cores': 0,
            'threads': 0,
            'frequency': 0,
            'vendor': 'Unknown',
            'score': 0  # Relative performance score
        }

        try:
            with open('/proc/cpuinfo', 'r') as f:
                cpuinfo = f.read()

            # Parse model name
            model_match = re.search(r'model name\s*:\s*(.+)', cpuinfo)
            if model_match:
                info['model'] = model_match.group(1).strip()

            # Count cores/threads
            cores = len(re.findall(r'^processor\s*:\s*\d+', cpuinfo, re.MULTILINE))
            info['threads'] = cores

            # Physical cores
            physical_ids = set(re.findall(r'physical id\s*:\s*(\d+)', cpuinfo))
            core_ids = set(re.findall(r'core id\s*:\s*(\d+)', cpuinfo))
            info['cores'] = len(physical_ids) * max(1, len(core_ids) // max(1, len(physical_ids)))

            # Vendor
            vendor_match = re.search(r'vendor_id\s*:\s*(.+)', cpuinfo)
            if vendor_match:
                info['vendor'] = vendor_match.group(1).strip()

            # Frequency
            freq_match = re.search(r'cpu MHz\s*:\s*([\d.]+)', cpuinfo)
            if freq_match:
                info['frequency'] = float(freq_match.group(1))

            # Calculate performance score (simplified)
            base_score = info['cores'] * (info['frequency'] / 1000.0)
            if 'intel' in info['vendor'].lower():
                if 'i9' in info['model'].lower():
                    base_score *= 1.5
                elif 'i7' in info['model'].lower():
                    base_score *= 1.3
                elif 'i5' in info['model'].lower():
                    base_score *= 1.1
                elif 'i3' in info['model'].lower():
                    base_score *= 0.9
            elif 'amd' in info['vendor'].lower():
                if 'ryzen 9' in info['model'].lower() or 'threadripper' in info['model'].lower():
                    base_score *= 1.6
                elif 'ryzen 7' in info['model'].lower():
                    base_score *= 1.3
                elif 'ryzen 5' in info['model'].lower():
                    base_score *= 1.1
                elif 'ryzen 3' in info['model'].lower():
                    base_score *= 0.9

            info['score'] = round(base_score, 1)

        except Exception as e:
            install_log.error(f"Failed to detect CPU: {e}")

        return info

    def get_memory_info(self) -> Dict:
        info = {
            'total_gb': 0,
            'available_gb': 0,
            'swap_gb': 0,
            'score': 0
        }

        try:
            with open('/proc/meminfo', 'r') as f:
                meminfo = f.read()

            total_kb = int(re.search(r'MemTotal:\s+(\d+)', meminfo).group(1))
            avail_kb = int(re.search(r'MemAvailable:\s+(\d+)', meminfo).group(1))
            swap_kb = int(re.search(r'SwapTotal:\s+(\d+)', meminfo).group(1))

            info['total_gb'] = round(total_kb / 1024 / 1024, 1)
            info['available_gb'] = round(avail_kb / 1024 / 1024, 1)
            info['swap_gb'] = round(swap_kb / 1024 / 1024, 1)

            # Score based on RAM
            if info['total_gb'] >= 32:
                info['score'] = 100
            elif info['total_gb'] >= 16:
                info['score'] = 80
            elif info['total_gb'] >= 8:
                info['score'] = 50
            elif info['total_gb'] >= 4:
                info['score'] = 25
            else:
                info['score'] = 10

        except Exception as e:
            install_log.error(f"Failed to detect memory: {e}")

        return info

    def get_gpu_info(self) -> Dict:
        info = {
            'vendor': 'Unknown',
            'model': 'Unknown',
            'vram_gb': 0,
            'driver': 'Unknown',
            'score': 0,
            'is_nvidia': False,
            'is_amd': False,
            'is_intel': False
        }

        try:
            # Try lspci first
            result = subprocess.run(
                ['lspci', '-nn', '-k'],
                capture_output=True, text=True, timeout=5
            )

            for line in result.stdout.split('\n'):
                if 'VGA' in line or '3D' in line or 'Display' in line:
                    # Extract vendor/model
                    if 'NVIDIA' in line:
                        info['vendor'] = 'NVIDIA'
                        info['is_nvidia'] = True
                    elif 'AMD' in line or 'ATI' in line:
                        info['vendor'] = 'AMD'
                        info['is_amd'] = True
                    elif 'Intel' in line:
                        info['vendor'] = 'Intel'
                        info['is_intel'] = True

                    # Extract model
                    model_match = re.search(r'\[([^\]]+)\]', line)
                    if model_match:
                        info['model'] = model_match.group(1)

            # Get VRAM for NVIDIA
            if info['is_nvidia']:
                try:
                    nvidia_result = subprocess.run(
                        ['nvidia-smi', '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
                        capture_output=True, text=True, timeout=5
                    )
                    if nvidia_result.returncode == 0:
                        vram_mb = int(nvidia_result.stdout.strip().split('\n')[0])
                        info['vram_gb'] = round(vram_mb / 1024, 1)
                except:
                    pass

            # Determine driver
            if info['is_nvidia']:
                info['driver'] = 'nvidia (proprietary)'
            elif info['is_amd']:
                info['driver'] = 'amdgpu (open)'
            elif info['is_intel']:
                info['driver'] = 'i915 (open)'

            # Calculate GPU score
            if info['is_nvidia']:
                if info['vram_gb'] >= 16:
                    info['score'] = 100
                elif info['vram_gb'] >= 12:
                    info['score'] = 85
                elif info['vram_gb'] >= 8:
                    info['score'] = 70
                elif info['vram_gb'] >= 6:
                    info['score'] = 55
                else:
                    info['score'] = 40
            elif info['is_amd']:
                info['score'] = 60  # Good open driver support
            elif info['is_intel']:
                info['score'] = 40  # Integrated graphics

        except Exception as e:
            install_log.error(f"Failed to detect GPU: {e}")

        return info

    def get_disk_info(self) -> List[Dict]:
        disks = []

        try:
            result = subprocess.run(
                ['lsblk', '-J', '-o', 'NAME,SIZE,TYPE,MODEL,TRAN'],
                capture_output=True, text=True, timeout=5
            )

            if result.returncode == 0:
                data = json.loads(result.stdout)
                for device in data.get('blockdevices', []):
                    if device.get('type') == 'disk':
                        size_str = device.get('size', '0')
                        # Convert to GB
                        size_gb = self.parse_size_to_gb(size_str)

                        disks.append({
                            'name': device.get('name', ''),
                            'model': device.get('model', 'Unknown'),
                            'size_gb': size_gb,
                            'transport': device.get('tran', 'unknown'),
                            'path': f"/dev/{device.get('name', '')}"
                        })

        except Exception as e:
            install_log.error(f"Failed to detect disks: {e}")

        return disks

    def parse_size_to_gb(self, size_str: str) -> float:
        """Parse size string like '476.9G' or '1T' to GB"""
        size_str = size_str.upper().strip()
        if size_str.endswith('T'):
            return float(size_str[:-1]) * 1024
        elif size_str.endswith('G'):
            return float(size_str[:-1])
        elif size_str.endswith('M'):
            return float(size_str[:-1]) / 1024
        elif size_str.endswith('K'):
            return float(size_str[:-1]) / 1024 / 1024
        else:
            # Assume bytes
            return float(size_str) / 1024 / 1024 / 1024

    def get_system_info(self) -> Dict:
        info = {
            'is_uefi': False,
            'is_virtual': False,
            'virtual_type': 'none'
        }

        # Check UEFI
        info['is_uefi'] = os.path.exists('/sys/firmware/efi')

        # Check virtualization
        try:
            with open('/sys/class/dmi/id/product_name', 'r') as f:
                product = f.read().strip().lower()
                if any(v in product for v in ['virtualbox', 'vmware', 'qemu', 'kvm', 'parallels', 'hyper-v']):
                    info['is_virtual'] = True
                    if 'virtualbox' in product:
                        info['virtual_type'] = 'virtualbox'
                    elif 'vmware' in product:
                        info['virtual_type'] = 'vmware'
                    elif 'qemu' in product or 'kvm' in product:
                        info['virtual_type'] = 'kvm'
        except:
            pass

        return info


class HardwareCheckWidget(QWidget):
    """Main widget for hardware check display"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.hw_info = {}
        self.setup_ui()
        self.start_detection()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # Title
        title = QLabel("Hardware Assessment")
        title.setObjectName("moduleName")
        layout.addWidget(title)

        # Subtitle
        subtitle = QLabel(
            "Analyzing your system hardware to provide optimal installation recommendations."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Progress bar (shown during detection)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        layout.addWidget(self.progress_bar)

        # Results container (initially hidden)
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.setSpacing(16)
        self.results_widget.hide()
        layout.addWidget(self.results_widget)

        # Overall score
        self.overall_frame = QFrame()
        self.overall_frame.setFrameStyle(QFrame.StyledPanel)
        self.overall_layout = QHBoxLayout(self.overall_frame)
        self.overall_label = QLabel()
        self.overall_label.setFont(QFont("Sans Serif", 16, QFont.Bold))
        self.overall_layout.addWidget(self.overall_label)
        self.results_layout.addWidget(self.overall_frame)

        # Hardware detail sections
        self.cpu_group = self.create_detail_group("CPU", "cpu")
        self.memory_group = self.create_detail_group("Memory", "memory")
        self.gpu_group = self.create_detail_group("Graphics", "gpu")
        self.disk_group = self.create_disk_group()

        self.results_layout.addWidget(self.cpu_group)
        self.results_layout.addWidget(self.memory_group)
        self.results_layout.addWidget(self.gpu_group)
        self.results_layout.addWidget(self.disk_group)

        # Recommendations
        self.recommendations_group = QGroupBox("Recommendations")
        self.recommendations_layout = QVBoxLayout(self.recommendations_group)
        self.recommendations_label = QLabel()
        self.recommendations_label.setWordWrap(True)
        self.recommendations_layout.addWidget(self.recommendations_label)
        self.results_layout.addWidget(self.recommendations_group)

        layout.addStretch()

    def create_detail_group(self, title: str, key: str) -> QGroupBox:
        group = QGroupBox(title)
        layout = QGridLayout(group)
        layout.setSpacing(8)
        layout.setColumnStretch(1, 1)

        # Create labels for each property
        labels = {}
        row = 0
        for prop in ['model', 'cores', 'threads', 'frequency', 'vendor', 'score',
                     'total_gb', 'available_gb', 'vram_gb', 'driver']:
            name_label = QLabel(prop.replace('_', ' ').title() + ":")
            name_label.setStyleSheet("color: #a6adc8;")
            value_label = QLabel("Detecting...")
            value_label.setStyleSheet("color: #cdd6f4; font-weight: 500;")
            layout.addWidget(name_label, row, 0)
            layout.addWidget(value_label, row, 1)
            labels[prop] = value_label
            row += 1

        group.setProperty("labels", labels)
        group.setProperty("key", key)
        return group

    def create_disk_group(self) -> QGroupBox:
        group = QGroupBox("Storage Devices")
        layout = QVBoxLayout(group)
        self.disk_list_label = QLabel("Detecting...")
        self.disk_list_label.setWordWrap(True)
        self.disk_list_label.setStyleSheet("color: #cdd6f4;")
        layout.addWidget(self.disk_list_label)
        return group

    def start_detection(self):
        self.thread = QThread()
        self.detector = HardwareDetector()
        self.detector.moveToThread(self.thread)
        self.thread.started.connect(self.detector.run)
        self.detector.finished.connect(self.on_detection_finished)
        self.detector.finished.connect(self.thread.quit)
        self.detector.finished.connect(self.detector.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def on_detection_finished(self, hw_info: dict):
        self.hw_info = hw_info
        self.progress_bar.hide()
        self.results_widget.show()
        self.update_display()

    def update_display(self):
        # Update overall score
        overall_score = self.calculate_overall_score()
        score_color = self.get_score_color(overall_score)
        self.overall_label.setText(f"Overall System Score: {overall_score}/100")
        self.overall_label.setStyleSheet(f"color: {score_color};")

        # Update CPU
        self.update_group(self.cpu_group, self.hw_info.get('cpu', {}))

        # Update Memory
        self.update_group(self.memory_group, self.hw_info.get('memory', {}))

        # Update GPU
        self.update_group(self.gpu_group, self.hw_info.get('gpu', {}))

        # Update Disks
        self.update_disks()

        # Update Recommendations
        self.update_recommendations()

    def update_group(self, group: QGroupBox, data: dict):
        labels = group.property("labels")
        for key, label in labels.items():
            if key in data:
                value = data[key]
                if key == 'frequency':
                    label.setText(f"{value:.0f} MHz")
                elif key in ['total_gb', 'available_gb', 'vram_gb']:
                    label.setText(f"{value} GB")
                elif key == 'score':
                    color = self.get_score_color(value)
                    label.setText(f"<span style='color: {color};'>{value}/100</span>")
                else:
                    label.setText(str(value))

    def update_disks(self):
        disks = self.hw_info.get('disk', [])
        if not disks:
            self.disk_list_label.setText("No storage devices detected")
            return

        html = ""
        for disk in disks:
            html += f"<b>{disk['name']}</b> ({disk['model']}) - {disk['size_gb']:.1f} GB - {disk['transport']}<br>"

        self.disk_list_label.setText(html)

    def calculate_overall_score(self) -> int:
        cpu_score = self.hw_info.get('cpu', {}).get('score', 0)
        mem_score = self.hw_info.get('memory', {}).get('score', 0)
        gpu_score = self.hw_info.get('gpu', {}).get('score', 0)

        # Weighted average
        overall = (cpu_score * 0.3 + mem_score * 0.4 + gpu_score * 0.3)
        return round(overall)

    def get_score_color(self, score: int) -> str:
        if score >= 80:
            return "#a6e3a1"  # Green
        elif score >= 60:
            return "#f9e2af"  # Yellow
        elif score >= 40:
            return "#fab387"  # Orange
        else:
            return "#f38ba8"  # Red

    def update_recommendations(self):
        overall_score = self.calculate_overall_score()
        cpu = self.hw_info.get('cpu', {})
        memory = self.hw_info.get('memory', {})
        gpu = self.hw_info.get('gpu', {})

        recommendations = []

        # Overall recommendation
        if overall_score >= 80:
            recommendations.append("✅ <b>Excellent hardware</b> - Suitable for all desktop environments including KDE Plasma with full effects.")
        elif overall_score >= 60:
            recommendations.append("✅ <b>Good hardware</b> - KDE Plasma will run well. Consider disabling heavy effects for better performance.")
        elif overall_score >= 40:
            recommendations.append("⚠️ <b>Moderate hardware</b> - Recommended: XFCE or Wayland compositors (Hyprland, Niri) for better performance.")
        else:
            recommendations.append("❌ <b>Limited hardware</b> - Strongly recommended: Lightweight Wayland compositors (Hyprland, Niri) or XFCE.")

        # Specific recommendations
        if memory.get('total_gb', 0) < 8:
            recommendations.append("💾 <b>Low RAM detected</b> - Consider enabling swap with hibernation support. Lightweight DE/WM highly recommended.")

        if gpu.get('is_nvidia'):
            recommendations.append("🎮 <b>NVIDIA GPU detected</b> - Proprietary drivers will be installed automatically. Ensure 'nvidia-dkms' is selected for kernel module rebuilds.")

        if gpu.get('is_intel') and not gpu.get('is_nvidia') and not gpu.get('is_amd'):
            recommendations.append("📊 <b>Intel integrated graphics</b> - Open drivers work out of the box. Good for all DEs but limited gaming performance.")

        if self.hw_info.get('system', {}).get('is_virtual'):
            vtype = self.hw_info['system'].get('virtual_type', 'unknown')
            recommendations.append(f"🖥️ <b>Virtual machine detected ({vtype})</b> - Install guest additions/spice tools for better integration. Use XFCE or lightweight WM for best performance.")

        self.recommendations_label.setText("<br><br>".join(recommendations))


class HardwareCheckModule(Module):
    """Calamares module for hardware checking"""

    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        """Initialize module"""
        return True

    def createWidget(self):
        """Create the widget"""
        self.widget = HardwareCheckWidget()
        return self.widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def isAtBeginning(self):
        return True

    def isAtEnd(self):
        return False


def create():
    return HardwareCheckModule()