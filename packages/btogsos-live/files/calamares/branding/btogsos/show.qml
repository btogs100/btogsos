// btogsOS installer slideshow (Calamares slideshowAPI 2). Text only, no artwork.
import QtQuick 2.15
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function nextSlide() { presentation.goToNextSlide() }

    Timer {
        interval: 9000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    component BtSlide: Slide {
        property string heading
        property string body
        Rectangle {
            anchors.fill: parent
            color: "#1E1F22"
            Rectangle {
                x: 48; y: 64; width: 56; height: 4; radius: 2
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#2EC4D6" }
                    GradientStop { position: 1; color: "#FF7A1A" }
                }
            }
            Text {
                x: 48; y: 84; width: parent.width - 96
                text: heading
                color: "#E2E3E5"; font.pixelSize: 28; font.weight: Font.DemiBold
                wrapMode: Text.WordWrap
            }
            Text {
                x: 48; y: 140; width: parent.width - 96
                text: body
                color: "#C9CBCF"; font.pixelSize: 16; lineHeight: 1.3
                wrapMode: Text.WordWrap
            }
        }
    }

    BtSlide {
        heading: "Welcome to btogsOS"
        body: "A Debian system, cut to fit. Debian 13 underneath, a trimmed and quiet KDE Plasma 6 on top."
    }
    BtSlide {
        heading: "One dock, your way"
        body: "No top bar. The dock holds your apps, the tray and the clock. Open BtOS Settings → Presets to switch between the btogsOS, Windows-style, macOS-style and Ubuntu-style layouts in one click."
    }
    BtSlide {
        heading: "Software from Debian"
        body: "Discover installs apps from Debian's archive. Flathub is off by default; turn it on in BtOS Settings → Software if you want it."
    }
    BtSlide {
        heading: "Light on resources"
        body: "No file indexing, no PIM services, compressed swap in RAM. Effects can be switched off in BtOS Settings → Appearance on slow graphics."
    }
    BtSlide {
        heading: "Made for Chromebooks too"
        body: "On Chromebooks the top row works as media keys; hold Search for F1–F10. Search+Backspace is Delete, Alt+Search is Caps Lock."
    }

    function onActivate() { presentation.currentSlide = 0 }
    function onLeave() { }
}
