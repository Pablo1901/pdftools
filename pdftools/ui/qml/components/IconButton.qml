import QtQuick
import QtQuick.Controls
import "../theme"

/*! Square, Fluent-styled icon-only button. */
Item {
    id: root

    property string icon: "file"
    property string tooltip: ""
    property bool checked: false
    property bool accent: false
    property bool danger: false
    property real size: 32
    property real iconSize: 17
    property bool showBackground: true
    signal clicked()

    implicitWidth: size
    implicitHeight: size
    width: size
    height: size
    opacity: enabled ? 1 : 0.4

    Rectangle {
        id: bg
        anchors.fill: parent
        radius: Theme.radiusSmall + 1
        color: {
            if (root.checked)
                return Theme.accentSoftStrong
            if (root.danger && mouse.containsMouse)
                return Theme.dangerSoft
            return mouse.containsMouse && root.showBackground ? (mouse.pressed ? Theme.pressed : Theme.hover) : "transparent"
        }
        border.width: root.checked ? 1 : 0
        border.color: Theme.alpha(Theme.accent, 0.18)
        Behavior on color { ColorAnimation { duration: Theme.durationFast } }
    }

    Icon {
        anchors.centerIn: parent
        name: root.icon
        size: root.iconSize
        color: root.checked || root.accent ? Theme.accent : (root.danger ? Theme.danger : Theme.text)
    }

    scale: mouse.pressed ? 0.94 : 1.0
    Behavior on scale { NumberAnimation { duration: Theme.durationFast; easing.type: Easing.OutCubic } }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        enabled: root.enabled
        onClicked: root.clicked()
    }

    ToolTip.visible: root.tooltip !== "" && mouse.containsMouse
    ToolTip.text: root.tooltip
    ToolTip.delay: 600
}
