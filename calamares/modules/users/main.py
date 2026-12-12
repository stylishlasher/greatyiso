#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GreatyISO Users Module
# Wrapper for standard Calamares users module with GreatyISO defaults
#
# Copyright (C) 2026 Illia Miroshnichenko
# Licensed under GNU AGPL-3.0-or-later

from calamares.modules import Module


class UsersModule(Module):
    """Users module - uses standard Calamares users module"""

    def __init__(self):
        super().__init__()

    def init(self):
        return True

    def createWidget(self):
        # Use the standard Calamares users module widget
        # This is a placeholder - the actual widget is provided by Calamares
        from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
        widget = QWidget()
        layout = QVBoxLayout(widget)
        label = QLabel("User account configuration will be handled by the standard Calamares users module.")
        label.setWordWrap(True)
        layout.addWidget(label)
        return widget

    def isNextEnabled(self):
        return True

    def isBackEnabled(self):
        return True

    def validate(self):
        return True

    def getConfiguration(self):
        return {}


def create():
    return UsersModule()