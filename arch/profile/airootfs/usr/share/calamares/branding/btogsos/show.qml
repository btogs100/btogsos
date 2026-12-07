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
            { t: "Installing btogsOS", s: "A fast Arch system with the Hyprland desktop, in orange and cyan." },
            { t: "Super + Space", s: "Opens apps. Super is the Search key on a Chromebook, the Windows key elsewhere." },
            { t: "Tiling, without the fuss", s: "Windows arrange themselves. Super+V floats one, Super+F makes it full screen." },
            { t: "Super + /", s: "Shows every shortcut, searchable. You don't have to remember any of them." },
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
