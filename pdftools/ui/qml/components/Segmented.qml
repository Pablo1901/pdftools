import QtQuick
import QtQuick.Layouts
import "../theme"

/*! Fluent segmented control with a sliding pill selection. */
Item {
    id: root

    property var options: []
    property string value: ""
    property bool compact: false
    signal changed(string value)

    readonly property int count: options ? options.length : 0
    implicitHeight: compact ? 28 : 32
    implicitWidth: Math.max(120, count * 62)
    height: implicitHeight

    Rectangle {
        anchors.fill: parent
        radius: Theme.radiusSmall + 2
        color: Theme.surfaceAlt
        border.width: 1
        border.color: Theme.stroke
    }

    Rectangle {
        id: pill
        visible: root.count > 0
        width: (root.width - 6) / Math.max(1, root.count)
        height: parent.height - 6
        x: 3 + Math.max(0, root._index()) * width
        y: 3
        radius: Theme.radiusSmall
        color: Theme.surfaceSolid
        border.width: 1
        border.color: Theme.stroke
        Behavior on x { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    }

    Row {
        anchors.fill: parent
        anchors.margins: 3
        spacing: 0

        Repeater {
            model: root.options

            delegate: Item {
                required property var modelData
                required property int index
                width: (root.width - 6) / Math.max(1, root.count)
                height: parent.height

                Row {
                    anchors.centerIn: parent
                    spacing: 5
                    Icon {
                        visible: modelData.icon !== undefined && modelData.icon !== ""
                        name: modelData.icon !== undefined ? modelData.icon : ""
                        size: root.compact ? 12 : 14
                        color: root.value === modelData.value ? Theme.accent : Theme.textSecondary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Text {
                        text: modelData.label
                        color: root.value === modelData.value ? Theme.text : Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: root.compact ? Theme.sizeSmall : Theme.sizeBody
                        font.weight: root.value === modelData.value ? Font.DemiBold : Font.Normal
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        if (root.value !== modelData.value) {
                            root.value = modelData.value
                            root.changed(modelData.value)
                        }
                    }
                }
            }
        }
    }

    function _index() {
        for (var i = 0; i < count; i++) {
            if (options[i].value === value)
                return i
        }
        return 0
    }
}
