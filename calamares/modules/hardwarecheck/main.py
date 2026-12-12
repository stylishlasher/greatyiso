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
    QGroupBox, QGridLayout, QScrollArea, QFrame, QTabWidget
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread, QObject
from PySide6.QtGui import QFont, QPixmap, QColor, QPalette

from calamares.utils.installer import install_log
from calamares.modules import Module


# DE/WM Requirements Database
DE_REQUIREMENTS = {
    "kde-plasma": {
        "label": "KDE Plasma",
        "type": "de",
        "min_cpu_score": 40,
        "recommended_cpu_score": 70,
        "min_ram_gb": 4,
        "recommended_ram_gb": 8,
        "min_gpu_score": 30,
        "recommended_gpu_score": 50,
        "requires_gpu": False,
        "notes": "Full effects need decent GPU. Disable effects on weaker hardware."
    },
    "xfce": {
        "label": "XFCE",
        "type": "de",
        "min_cpu_score": 10,
        "recommended_cpu_score": 25,
        "min_ram_gb": 1,
        "recommended_ram_gb": 2,
        "min_gpu_score": 10,
        "recommended_gpu_score": 20,
        "requires_gpu": False,
        "notes": "Runs well on very old hardware. Best for low-resource systems."
    },
    "hyprland": {
        "label": "Hyprland",
        "type": "wm",
        "min_cpu_score": 20,
        "recommended_cpu_score": 45,
        "min_ram_gb": 2,
        "recommended_ram_gb": 4,
        "min_gpu_score": 30,
        "recommended_gpu_score": 50,
        "requires_gpu": True,
        "notes": "Needs GPU for animations. OpenGL/Vulkan required."
    },
    "niri": {
        "label": "Niri",
        "type": "wm",
        "min_cpu_score": 20,
        "recommended_cpu_score": 40,
        "min_ram_gb": 2,
        "recommended_ram_gb": 4,
        "min_gpu_score": 25,
        "recommended_gpu_score": 45,
        "requires_gpu": True,
        "notes": "Scrollable tiling needs GPU for smooth transitions."
    },
    "sway": {
        "label": "Sway",
        "type": "wm",
        "min_cpu_score": 15,
        "recommended_cpu_score": 30,
        "min_ram_gb": 1,
        "recommended_ram_gb": 2,
        "min_gpu_score": 20,
        "recommended_gpu_score": 35,
        "requires_gpu": True,
        "notes": "i3-compatible, lighter than Hyprland. Good for older GPUs."
    },
    "mangowm": {
        "label": "Mangowm",
        "type": "wm",
        "min_cpu_score": 15,
        "recommended_cpu_score": 30,
        "min_ram_gb": 1,
        "recommended_ram_gb": 2,
        "min_gpu_score": 15,
        "recommended_gpu_score": 30,
        "requires_gpu": True,
        "notes": "Minimalist Rust compositor. Very lightweight."
    },
    "umbriel": {
        "label": "Umbriel",
        "type": "wm",
        "min_cpu_score": 10,
        "recommended_cpu_score": 25,
        "min_ram_gb": 1,
        "recommended_ram_gb": 2,
        "min_gpu_score": 15,
        "recommended_gpu_score": 25,
        "requires_gpu": True,
        "notes": "Lightweight dynamic tiling. Good for low-resource systems."
    }
}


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

        # Calculate compatibility for each DE/WM
        hw_info['compatibility'] = self.calculate_compatibility(hw_info)

        self.finished.emit(hw_info)

    def get_cpu_info(self) -> Dict:
        info = {
            'model': 'Unknown',
            'cores': 0,
            'threads': 0,
            'frequency': 0,
            'vendor': 'Unknown',
            'score': 0
        }

        try:
            with open('/proc/cpuinfo', 'r') as f:
                cpuinfo = f.read()

            model_match = re.search(r'model name\s*:\s*(.+)', cpuinfo)
            if model_match:
                info['model'] = model_match.group(1).strip()

            cores = len(re.findall(r'^processor\s*:\s*\d+', cpuinfo, re.MULTILINE))
            info['threads'] = cores

            physical_ids = set(re.findall(r'physical id\s*:\s*(\d+)', cpuinfo))
            core_ids = set(re.findall(r'core id\s*:\s*(\d+)', cpuinfo))
            info['cores'] = len(physical_ids) * max(1, len(core_ids) // max(1, len(physical_ids)))

            vendor_match = re.search(r'vendor_id\s*:\s*(.+)', cpuinfo)
            if vendor_match:
                info['vendor'] = vendor_match.group(1).strip()

            freq_match = re.search(r'cpu MHz\s*:\s*([\d.]+)', cpuinfo)
            if freq_match:
                info['frequency'] = float(freq_match.group(1))

            base_score = info['cores'] * (info['frequency'] / 1000.0)
            vendor_lower = info['vendor'].lower()
            model_lower = info['model'].lower()
            if 'intel' in vendor_lower:
                if 'i9' in model_lower:
                    base_score *= 1.5
                elif 'i7' in model_lower:
                    base_score *= 1.3
                elif 'i5' in model_lower:
                    base_score *= 1.1
                elif 'i3' in model_lower:
                    base_score *= 0.9
            elif 'amd' in vendor_lower:
                if 'ryzen 9' in model_lower or 'threadripper' in model_lower:
                    base_score *= 1.6
                elif 'ryzen 7' in model_lower:
                    base_score *= 1.3
                elif 'ryzen 5' in model_lower:
                    base_score *= 1.1
                elif 'ryzen 3' in model_lower:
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
            result = subprocess.run(
                ['lspci', '-nn', '-k'],
                capture_output=True, text=True, timeout=5
            )

            for line in result.stdout.split('\n'):
                if 'VGA' in line or '3D' in line or 'Display' in line:
                    if 'NVIDIA' in line:
                        info['vendor'] = 'NVIDIA'
                        info['is_nvidia'] = True
                    elif 'AMD' in line or 'ATI' in line:
                        info['vendor'] = 'AMD'
                        info['is_amd'] = True
                    elif 'Intel' in line:
                        info['vendor'] = 'Intel'
                        info['is_intel'] = True

                    model_match = re.search(r'\[([^\]]+)\]', line)
                    if model_match:
                        info['model'] = model_match.group(1)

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

            if info['is_nvidia']:
                info['driver'] = 'nvidia (proprietary)'
            elif info['is_amd']:
                info['driver'] = 'amdgpu (open)'
            elif info['is_intel']:
                info['driver'] = 'i915 (open)'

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
                info['score'] = 60
            elif info['is_intel']:
                info['score'] = 40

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
            return float(size_str) / 1024 / 1024 / 1024

    def get_system_info(self) -> Dict:
        info = {
            'is_uefi': False,
            'is_virtual': False,
            'virtual_type': 'none'
        }

        info['is_uefi'] = os.path.exists('/sys/firmware/efi')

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

    def calculate_compatibility(self, hw_info: Dict) -> Dict:
        """Calculate compatibility percentage for each DE/WM"""
        cpu_score = hw_info.get('cpu', {}).get('score', 0)
        ram_gb = hw_info.get('memory', {}).get('total_gb', 0)
        gpu_score = hw_info.get('gpu', {}).get('score', 0)
        gpu_vendor = hw_info.get('gpu', {}).get('vendor', 'Unknown')

        compatibility = {}

        for de_id, req in DE_REQUIREMENTS.items():
            # CPU compatibility (0-100%)
            cpu_min = req['min_cpu_score']
            cpu_rec = req['recommended_cpu_score']
            if cpu_score >= cpu_rec:
                cpu_compat = 100
            elif cpu_score >= cpu_min:
                cpu_compat = 50 + 50 * (cpu_score - cpu_min) / max(1, cpu_rec - cpu_min)
            else:
                cpu_compat = max(0, 50 * cpu_score / cpu_min)

            # RAM compatibility
            ram_min = req['min_ram_gb']
            ram_rec = req['recommended_ram_gb']
            if ram_gb >= ram_rec:
                ram_compat = 100
            elif ram_gb >= ram_min:
                ram_compat = 50 + 50 * (ram_gb - ram_min) / max(1, ram_rec - ram_min)
            else:
                ram_compat = max(0, 50 * ram_gb / ram_min)

            # GPU compatibility
            gpu_min = req['min_gpu_score']
            gpu_rec = req['recommended_gpu_score']
            if gpu_score >= gpu_rec:
                gpu_compat = 100
            elif gpu_score >= gpu_min:
                gpu_compat = 50 + 50 * (gpu_score - gpu_min) / max(1, gpu_rec - gpu_min)
            else:
                gpu_compat = max(0, 50 * gpu_score / gpu_min) if req['requires_gpu'] else 100

            # Overall compatibility (weighted)
            if req['requires_gpu']:
                overall = cpu_compat * 0.3 + ram_compat * 0.3 + gpu_compat * 0.4
            else:
                overall = cpu_compat * 0.4 + ram_compat * 0.4 + gpu_compat * 0.2

            # Determine verdict
            if overall >= 80:
                verdict = "Отлично"
                verdict_color = "#a6e3a1"
            elif overall >= 60:
                verdict = "Достаточно"
                verdict_color = "#f9e2af"
            elif overall >= 40:
                verdict = "Ниже рекомендуемого"
                verdict_color = "#fab387"
            else:
                verdict = "Не рекомендуется"
                verdict_color = "#f38ba8"

            compatibility[de_id] = {
                'label': req['label'],
                'type': req['type'],
                'overall_percent': round(overall),
                'cpu_percent': round(cpu_compat),
                'ram_percent': round(ram_compat),
                'gpu_percent': round(gpu_compat),
                'verdict': verdict,
                'verdict_color': verdict_color,
                'notes': req['notes'],
                'min_cpu_score': req['min_cpu_score'],
                'rec_cpu_score': req['recommended_cpu_score'],
                'min_ram_gb': req['min_ram_gb'],
                'rec_ram_gb': req['recommended_ram_gb'],
                'min_gpu_score': req['min_gpu_score'],
                'rec_gpu_score': req['recommended_gpu_score'],
                'requires_gpu': req['requires_gpu']
            }

        return compatibility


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
            "Analyzing your system hardware to provide optimal installation recommendations "
            "for each desktop environment and window manager."
        )
        subtitle.setObjectName("moduleDescription")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # Progress bar (shown during detection)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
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

        # Tabbed compatibility view
        self.compat_tabs = QTabWidget()
        self.compat_tabs.setDocumentMode(True)
        self.results_layout.addWidget(self.compat_tabs)

        # Hardware detail sections
        self.cpu_group = self.create_detail_group("CPU", "cpu")
        self.memory_group = self.create_detail_group("Memory", "memory")
        self.gpu_group = self.create_detail_group("Graphics", "gpu")
        self.disk_group = self.create_disk_group()

        self.results_layout.addWidget(self.cpu_group)
        self.results_layout.addWidget(self.memory_group)
        self.results_layout.addWidget(self.gpu_group)
        self.results_layout.addWidget(self.disk_group)

        layout.addStretch()

    def create_detail_group(self, title: str, key: str) -> QGroupBox:
        group = QGroupBox(title)
        layout = QGridLayout(group)
        layout.setSpacing(8)
        layout.setColumnStretch(1, 1)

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

        # Update Compatibility tabs
        self.update_compatibility_tabs()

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

    def update_compatibility_tabs(self):
        compat = self.hw_info.get('compatibility', {})
        if not compat:
            return

        # Clear existing tabs
        self.compat_tabs.clear()

        # Sort by compatibility (best first)
        sorted_compat = sorted(
            compat.items(),
            key=lambda x: x[1]['overall_percent'],
            reverse=True
        )

        for de_id, info in sorted_compat:
            tab = self.create_compat_tab(de_id, info)
            self.compat_tabs.addTab(tab, info['label'])

    def create_compat_tab(self, de_id: str, info: Dict) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Verdict banner
        verdict_frame = QFrame()
        verdict_frame.setFrameStyle(QFrame.StyledPanel)
        verdict_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {info['verdict_color']};
                border-radius: 8px;
                color: #1e1e2e;
            }}
        """)
        verdict_layout = QHBoxLayout(verdict_frame)
        verdict_label = QLabel(
            f"<b>Вердикт: {info['verdict']}</b> — "
            f"Совместимость: {info['overall_percent']}%"
        )
        verdict_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        verdict_layout.addWidget(verdict_label)
        layout.addWidget(verdict_frame)

        # Details grid
        details_frame = QFrame()
        details_frame.setFrameStyle(QFrame.StyledPanel)
        details_frame.setStyleSheet("""
            QFrame {
                background-color: #313244;
                border: 1px solid #45475a;
                border-radius: 8px;
            }
        """)
        details_layout = QGridLayout(details_frame)
        details_layout.setSpacing(8)
        details_layout.setContentsMargins(16, 16, 16, 16)

        # CPU
        details_layout.addWidget(QLabel("<b>CPU:</b>"), 0, 0)
        cpu_label = QLabel(
            f"Ваш счет: {self.hw_info.get('cpu', {}).get('score', 0)} | "
            f"Мин: {info['min_cpu_score']} | Реком: {info['rec_cpu_score']} | "
            f"Соответствие: {info['cpu_percent']}%"
        )
        cpu_label.setStyleSheet(f"color: {self.get_score_color(info['cpu_percent'])};")
        details_layout.addWidget(cpu_label, 0, 1)

        # RAM
        details_layout.addWidget(QLabel("<b>RAM:</b>"), 1, 0)
        ram_gb = self.hw_info.get('memory', {}).get('total_gb', 0)
        ram_label = QLabel(
            f"Установлено: {ram_gb} ГБ | "
            f"Мин: {info['min_ram_gb']} ГБ | Реком: {info['rec_ram_gb']} ГБ | "
            f"Соответствие: {info['ram_percent']}%"
        )
        ram_label.setStyleSheet(f"color: {self.get_score_color(info['ram_percent'])};")
        details_layout.addWidget(ram_label, 1, 1)

        # GPU
        details_layout.addWidget(QLabel("<b>GPU:</b>"), 2, 0)
        gpu_score = self.hw_info.get('gpu', {}).get('score', 0)
        gpu_label = QLabel(
            f"Ваш счет: {gpu_score} | "
            f"Мин: {info['min_gpu_score']} | Реком: {info['rec_gpu_score']} | "
            f"Соответствие: {info['gpu_percent']}%"
        )
        gpu_label.setStyleSheet(f"color: {self.get_score_color(info['gpu_percent'])};")
        details_layout.addWidget(gpu_label, 2, 1)

        layout.addWidget(details_frame)

        # Notes
        notes_label = QLabel(f"<i>{info['notes']}</i>")
        notes_label.setStyleSheet("color: #a6adc8; font-size: 12px;")
        notes_label.setWordWrap(True)
        layout.addWidget(notes_label)

        layout.addStretch()
        return widget

    def calculate_overall_score(self) -> int:
        cpu_score = self.hw_info.get('cpu', {}).get('score', 0)
        mem_score = self.hw_info.get('memory', {}).get('score', 0)
        gpu_score = self.hw_info.get('gpu', {}).get('score', 0)
        overall = (cpu_score * 0.3 + mem_score * 0.4 + gpu_score * 0.3)
        return round(overall)

    def get_score_color(self, score: int) -> str:
        if score >= 80:
            return "#a6e3a1"
        elif score >= 60:
            return "#f9e2af"
        elif score >= 40:
            return "#fab387"
        else:
            return "#f38ba8"


class HardwareCheckModule(Module):
    def __init__(self):
        super().__init__()
        self.widget = None

    def init(self):
        return True

    def createWidget(self):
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