import QtQuick
import "../theme"

/*! A compact Fluent slider with a value read-out. */
Item {
    id: root

    property string label: ""
    property real from: 0
    property real to: 100
    property real step: 1
    property real value: 0
    property string suffix: ""
    property int decimals: 0
    signal moved(real value)

    implicitHeight: 48
    implicitWidth: 220
    height: implicitHeight

    readonly property real ratio: to > from ? Math.max(0, Math.min(1, (value - from) / (to - from))) : 0

    function _human(v) {
        return v.toFixed(decimals) + suffix
    }

    Text {
        id: labelText
        text: root.label
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeSmall
        font.weight: Font.Medium
        anchors.top: parent.top
        anchors.left: parent.left
    }

    Text {
        text: root._human(root.value)
        color: Theme.text
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeSmall
        font.weight: Font.DemiBold
        anchors.top: parent.top
        anchors.right: parent.right
    }

    Item {
        id: track
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 4
        height: 22

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width
            height: 4
            radius: 2
            color: Theme.strokeStrong
        }

        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(4, track.width * root.ratio)
            height: 4
            radius: 2
            color: Theme.accent
        }

        Rectangle {
            id: handle
            x: Math.max(0, Math.min(track.width - width, track.width * root.ratio - width / 2))
            anchors.verticalCenter: parent.verticalCenter
            width: 18
            height: 18
            radius: 9
            color: Theme.dark ? "#454545" : "#FFFFFF"
            border.width: 1
            border.color: Theme.strokeStrong
            Rectangle {
                anchors.centerIn: parent
                width: 8
                height: 8
                radius: 4
                color: Theme.accent
                visible: mouse.pressed
            }
            scale: mouse.pressed ? 1.08 : 1
            Behavior on scale { NumberAnimation { duration: Theme.durationFast } }
        }

        MouseArea {
            id: mouse
            anchors.fill: parent
            anchors.topMargin: -8
            anchors.bottomMargin: -8
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onPressed: (m) => root._apply(m.x)
            onPositionChanged: (m) => { if (pressed) root._apply(m.x) }
        }
    }

    function _apply(x) {
        var r = Math.max(0, Math.min(1, x / Math.max(1, track.width)))
        var raw = root.from + r * (root.to - root.from)
        var snapped = Math.round(raw / root.step) * root.step
        snapped = Math.max(root.from, Math.min(root.to, snapped))
        if (Math.abs(snapped - root.value) > 0.0001) {
            root.value = snapped
            root.moved(snapped)
        }
    }
}
