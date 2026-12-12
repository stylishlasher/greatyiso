/* === This file is part of GreatyISO - <https://github.com/stylishlasher/greatyiso> ===
 *
 *   SPDX-FileCopyrightText: 2026 Illia Miroshnichenko
 *   SPDX-License-Identifier: GPL-3.0-or-later
 *
 *   GreatyISO is Free Software: see the License-Identifier above.
 *
 */

import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation
{
    id: presentation

    function nextSlide() {
        console.log("QML Component (GreatyISO slideshow) Next slide");
        presentation.goToNextSlide();
    }

    Timer {
        id: advanceTimer
        interval: 8000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    Slide {
        Image {
            id: background
            source: "background.svg"
            width: 300; height: 300
            fillMode: Image.PreserveAspectFit
            anchors.centerIn: parent
        }
        Text {
            anchors.horizontalCenter: background.horizontalCenter
            anchors.top: background.bottom
            anchors.topMargin: 20
            text: "Welcome to GreatyISO<br/>" +
                  "An Arch-based Linux distribution<br/>" +
                  "with Serpantinum Shell integration"
            wrapMode: Text.WordWrap
            width: presentation.width
            horizontalAlignment: Text.Center
            font.pointSize: 16
            color: "#cdd6f4"
        }
    }

    Slide {
        centeredText: qsTr("GreatyISO includes multiple desktop environments:<br/>" +
                           "• KDE Plasma (default)<br/>" +
                           "• XFCE<br/>" +
                           "• Hyprland, Niri, Sway, Mangowm, Umbriel (Wayland compositors)<br/>" +
                           "All with Serpantinum Shell for a unified experience.")
        font.pointSize: 14
        color: "#cdd6f4"
    }

    Slide {
        centeredText: qsTr("Features:<br/>" +
                           "• Linux, Linux-CachyOS, Linux-LTS, Linux-Zen kernels<br/>" +
                           "• Btrfs with snapshots (Snapper, Timeshift, grub-btrfs)<br/>" +
                           "• Full disk encryption (LUKS2)<br/>" +
                           "• NVIDIA driver auto-detection (DKMS)<br/>" +
                           "• Calamares installer with custom modules")
        font.pointSize: 14
        color: "#cdd6f4"
    }

    Slide {
        centeredText: qsTr("Serpantinum Shell:<br/>" +
                           "• Gamma control (brightness/contrast/color temperature)<br/>" +
                           "• Audio management (PipeWire/WirePlumber)<br/>" +
                           "• System monitoring and quick settings<br/>" +
                           "• Works across all supported Wayland compositors")
        font.pointSize: 14
        color: "#cdd6f4"
    }

    function onActivate() {
        console.log("QML Component (GreatyISO slideshow) activated");
        presentation.currentSlide = 0;
    }

    function onLeave() {
        console.log("QML Component (GreatyISO slideshow) deactivated");
    }

}