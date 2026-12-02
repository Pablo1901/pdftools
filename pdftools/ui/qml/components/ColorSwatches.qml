import QtQuick
import "../theme"

/*! Row of round colour wells used by the annotation tools. */
Item {
    id: root

    property var colors: ["#1B1B1B", "#005FB8", "#C42B1C", "#0F7B0F"]
    property color value: "#000000"
    signal picked(color color)

    implicitHeight: 32
    implicitWidth: row.implicitWidth
    height: implicitHeight

    function _same(a, b) {
        return Math.abs(a.r - b.r) < 0.02 && Math.abs(a.g - b.g) < 0.02 && Math.abs(a.b - b.b) < 0.02
    }

    Row {
        id: row
        spacing: 7
        anchors.verticalCenter: parent.verticalCenter

        Repeater {
            model: root.colors

            delegate: Item {
                required property var modelData
                width: 28
                height: 28

                Rectangle {
                    anchors.centerIn: parent
                    width: 24
                    height: 24
                    radius: 12
                    color: modelData
                    border.width: 1
                    border.color: Theme.dark ? "#40FFFFFF" : "#22000000"
                }

                Rectangle {
                    anchors.centerIn: parent
                    width: 30
                    height: 30
                    radius: 15
                    color: "transparent"
                    border.width: 2
                    border.color: Theme.accent
                    visible: root._same(Qt.color(modelData), root.value)
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.picked(Qt.color(modelData))
                }
            }
        }
    }
}
