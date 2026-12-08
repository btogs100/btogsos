/* btogsOS install slideshow */
import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation

    Timer {
        interval: 6000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    function onActivate() { }
    function onLeave() { }

    Repeater {
        model: [
            { t: "Installing btogsOS", s: "A light, modern Arch system with the Budgie desktop, in orange and cyan." },
            { t: "Tap Super", s: "Opens the app menu. Super is the Search key on a Chromebook, the Windows key elsewhere." },
            { t: "Your dock", s: "Pinned apps, open windows, Wi-Fi, sound and the clock, all in one bar." },
            { t: "Super + A", s: "Opens Raven: calendar, sound, media and notifications in one side panel." },
            { t: "Always current", s: "btogsOS Arch updates with Arch: sudo pacman -Syu." }
        ]
        Slide {
            Rectangle {
                anchors.fill: parent
                color: "#1E1F22"
                Rectangle { width: 6; height: 90; color: "#FF7A1A"; x: 60; anchors.verticalCenter: parent.verticalCenter; radius: 3 }
                Column {
                    x: 84; anchors.verticalCenter: parent.verticalCenter; spacing: 12
                    width: parent.width - 140
                    Text { text: modelData.t; color: "#E2E3E5"; font.pixelSize: 30; font.bold: true; wrapMode: Text.WordWrap; width: parent.width }
                    Text { text: modelData.s; color: "#9A9DA3"; font.pixelSize: 17; wrapMode: Text.WordWrap; width: parent.width }
                    Rectangle { width: 80; height: 4; radius: 2; color: "#2EC4D6" }
                }
            }
        }
    }
}
