import QtQuick
import "../theme"

/*! Fluent switch row. */
Item {
    id: root

    property string label: ""
    property string hint: ""
    property bool value: false
    signal toggled(bool value)

    implicitHeight: root.hint === "" ? 30 : 46
    implicitWidth: 220
    height: implicitHeight

    Column {
        anchors.left: parent.left
        anchors.right: switchItem.left
        anchors.verticalCenter: parent.verticalCenter
        anchors.rightMargin: 12
        spacing: 2

        Text {
            text: root.label
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeBody
        }
        Text {
            visible: root.hint !== ""
            text: root.hint
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
            width: parent.width
            wrapMode: Text.WordWrap
        }
    }

    Item {
        id: switchItem
        width: 40
        height: 20
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter

        Rectangle {
            anchors.fill: parent
            radius: 10
            color: root.value ? Theme.accent : "transparent"
            border.width: 1
            border.color: root.value ? "transparent" : Theme.textTertiary
            Behavior on color { ColorAnimation { duration: Theme.durationFast } }
        }

        Rectangle {
            width: 14
            height: 14
            radius: 7
            y: 3
            x: root.value ? 23 : 3
            color: root.value ? Theme.accentContrast : Theme.textSecondary
            Behavior on x { NumberAnimation { duration: 150; easing.type: Easing.OutCubic } }
            Behavior on color { ColorAnimation { duration: Theme.durationFast } }
        }

        MouseArea {
            anchors.fill: parent
            anchors.margins: -4
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                root.value = !root.value
                root.toggled(root.value)
            }
        }
    }
}
