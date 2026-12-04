// A 1 px divider for panels (btogsOS dock: between apps and the tray).
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami

PlasmoidItem {
    id: root
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical

    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground

    fullRepresentation: Item {
        Layout.minimumWidth: root.vertical ? 0 : Kirigami.Units.smallSpacing * 3
        Layout.preferredWidth: Layout.minimumWidth
        Layout.maximumWidth: root.vertical ? Infinity : Layout.minimumWidth
        Layout.minimumHeight: root.vertical ? Kirigami.Units.smallSpacing * 3 : 0
        Layout.preferredHeight: Layout.minimumHeight
        Layout.maximumHeight: root.vertical ? Layout.minimumHeight : Infinity
        Layout.fillWidth: root.vertical
        Layout.fillHeight: !root.vertical

        Rectangle {
            anchors.centerIn: parent
            width: root.vertical ? parent.width * 0.55 : 1
            height: root.vertical ? 1 : parent.height * 0.55
            color: Kirigami.Theme.textColor
            opacity: 0.22
        }
    }
}
