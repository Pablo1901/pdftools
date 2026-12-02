import QtQuick
import QtQuick.Layouts
import "../theme"

/*! A Fluent push button with optional leading icon. */
Item {
    id: root

    property string text: ""
    property string icon: ""
    property bool primary: false
    property bool danger: false
    property bool subtle: false
    property bool small: false
    property bool wide: false
    property bool loading: false
    signal clicked()

    implicitHeight: small ? 28 : 34
    implicitWidth: wide ? 160 : content.implicitWidth + (small ? 20 : 26)
    width: implicitWidth
    height: implicitHeight
    opacity: enabled ? 1 : 0.42
    activeFocusOnTab: true

    readonly property color _textColor: danger ? "#FFFFFF" : (primary ? Theme.accentContrast : (subtle ? Theme.textSecondary : Theme.text))

    Rectangle {
        id: bg
        anchors.fill: parent
        radius: Theme.radiusSmall + 1
        color: {
            if (root.danger)
                return mouse.pressed ? Theme.darken(Theme.dangerSolid, 0.12) : (mouse.containsMouse ? Theme.lighten(Theme.dangerSolid, 0.08) : Theme.dangerSolid)
            if (root.primary)
                return mouse.pressed ? Theme.accentPressed : (mouse.containsMouse ? Theme.accentHover : Theme.accent)
            if (root.subtle)
                return mouse.pressed ? Theme.pressed : (mouse.containsMouse ? Theme.hover : "transparent")
            return mouse.containsMouse ? Theme.surfaceSolid : Theme.surfaceAlt
        }
        border.width: (root.primary || root.danger || root.subtle) ? 0 : 1
        border.color: mouse.pressed ? Theme.strokeStrong : Theme.stroke
        Behavior on color { ColorAnimation { duration: Theme.durationFast } }

        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 1
            radius: parent.radius
            color: "#0AFFFFFF"
            visible: root.primary || root.danger
        }
    }

    RowLayout {
        id: content
        anchors.centerIn: parent
        spacing: root.text === "" ? 0 : 7

        Icon {
            visible: root.icon !== ""
            name: root.icon
            size: root.small ? 14 : 16
            color: root._textColor
        }
        Text {
            visible: root.text !== ""
            text: root.loading ? "Working…" : root.text
            color: root._textColor
            font.family: Theme.fontFamily
            font.pixelSize: root.small ? Theme.sizeSmall : Theme.sizeBody
            font.weight: root.primary ? Font.DemiBold : Font.Medium
            elide: Text.ElideRight
        }
    }

    scale: mouse.pressed ? 0.985 : 1.0
    Behavior on scale { NumberAnimation { duration: Theme.durationFast; easing.type: Easing.OutCubic } }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        enabled: root.enabled
        onClicked: root.clicked()
    }

    Keys.onSpacePressed: root.clicked()
    Keys.onReturnPressed: root.clicked()

    focus: false
}
