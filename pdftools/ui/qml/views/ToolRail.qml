import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Vertical Fluent tool rail. */
Rectangle {
    id: root

    signal signatureRequested()
    signal propertiesRequested()

    width: 66
    implicitWidth: 66
    color: Theme.pane

    Rectangle {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 1
        color: Theme.divider
    }

    component RailButton: Item {
        id: rail
        property string icon: "cursor"
        property string label: "Select"
        property string toolName: "select"
        width: 56
        height: 46
        opacity: enabled ? 1 : 0.4

        readonly property bool active: ToolState.tool === rail.toolName

        Rectangle {
            anchors.fill: parent
            radius: Theme.radius
            color: rail.active ? Theme.accentSoftStrong
                               : (railMouse.containsMouse ? Theme.hover : "transparent")
            Behavior on color { ColorAnimation { duration: Theme.durationFast } }
        }

        Rectangle {
            visible: rail.active
            width: 3
            height: 20
            radius: 2
            color: Theme.accent
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
        }

        Column {
            anchors.centerIn: parent
            spacing: 3

            Icon {
                name: rail.icon
                size: 19
                color: rail.active ? Theme.accent : Theme.text
                anchors.horizontalCenter: parent.horizontalCenter
            }
            Text {
                text: rail.label
                color: rail.active ? Theme.accent : Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: 9
                font.weight: rail.active ? Font.DemiBold : Font.Medium
                anchors.horizontalCenter: parent.horizontalCenter
            }
        }

        MouseArea {
            id: railMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: {
                ToolState.activate(rail.toolName)
                if (rail.toolName === "sign")
                    root.signatureRequested()
            }
        }

        ToolTip.visible: railMouse.containsMouse
        ToolTip.text: rail.label
        ToolTip.delay: 600
    }

    Column {
        anchors.top: parent.top
        anchors.topMargin: 4
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 0

        RailButton { icon: "cursor"; label: "Select"; toolName: "select" }
        RailButton { icon: "select-text"; label: "Text"; toolName: "select-text" }
        RailButton { icon: "text"; label: "Type"; toolName: "text" }
        RailButton { icon: "pen"; label: "Draw"; toolName: "pen" }
        RailButton { icon: "eraser"; label: "Erase"; toolName: "eraser" }
        RailButton { icon: "highlight"; label: "Mark"; toolName: "highlight" }
        RailButton { icon: "square"; label: "Shape"; toolName: "shape" }
        RailButton { icon: "note"; label: "Note"; toolName: "note" }
        RailButton { icon: "image"; label: "Image"; toolName: "image" }
        RailButton { icon: "signature"; label: "Sign"; toolName: "sign" }
        RailButton { icon: "redact"; label: "Redact"; toolName: "redact" }
    }

    Column {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 10
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 4

        IconButton {
            icon: "settings"
            size: 34
            iconSize: 17
            tooltip: "Document properties"
            onClicked: {
                ToolState.showInspector = true
                ToolState.inspectorTab = "document"
                root.propertiesRequested()
            }
        }
    }
}
