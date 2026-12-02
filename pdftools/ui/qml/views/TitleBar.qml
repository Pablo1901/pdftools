import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Fluent app title bar: identity, document chip, dragging and captions. */
Rectangle {
    id: root

    signal documentCloseRequested()
    signal saveRequested()

    height: Theme.titleBarHeight
    color: "transparent"

    readonly property bool maximized: Window.window ? Window.window.visibility === Window.Maximized : false

    function toggleMaximize() {
        var w = Window.window
        if (!w)
            return
        w.visibility = (w.visibility === Window.Maximized) ? Window.Windowed : Window.Maximized
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Theme.divider
    }

    // Drag surface, behind the buttons.
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        onPressed: {
            if (Window.window)
                Window.window.startSystemMove()
        }
        onDoubleClicked: root.toggleMaximize()
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 0
        spacing: 10

        Rectangle {
            Layout.alignment: Qt.AlignVCenter
            width: 26
            height: 26
            radius: 7
            gradient: Gradient {
                GradientStop { position: 0.0; color: "#2E8CEB" }
                GradientStop { position: 1.0; color: "#0057B8" }
            }
            Icon {
                anchors.centerIn: parent
                name: "file-text"
                size: 15
                color: "#FFFFFF"
                strokeWidth: 1.7
            }
            Rectangle {
                width: 6
                height: 6
                radius: 3
                color: "#F06A6A"
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                anchors.rightMargin: 3
                anchors.bottomMargin: 3
            }
        }

        Text {
            text: "PDF Tools"
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeBodyLarge
            font.weight: Font.DemiBold
            Layout.alignment: Qt.AlignVCenter
        }

        IconButton {
            visible: bridge.hasDocument
            Layout.alignment: Qt.AlignVCenter
            icon: "home"
            size: 28
            iconSize: 15
            tooltip: "Close document"
            onClicked: root.documentCloseRequested()
        }

        Rectangle {
            visible: bridge.hasDocument
            Layout.alignment: Qt.AlignVCenter
            width: 1
            height: 18
            color: Theme.divider
        }

        Rectangle {
            visible: bridge.hasDocument
            Layout.alignment: Qt.AlignVCenter
            Layout.maximumWidth: 440
            implicitWidth: Math.min(440, chipRow.implicitWidth + 22)
            width: implicitWidth
            height: 28
            radius: Theme.radiusSmall + 1
            color: titleMouse.containsMouse ? Theme.hover : "transparent"

            RowLayout {
                id: chipRow
                anchors.centerIn: parent
                spacing: 7
                Text {
                    text: bridge.docTitle
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                    font.weight: Font.Medium
                    elide: Text.ElideMiddle
                    Layout.maximumWidth: 300
                }
                Rectangle {
                    visible: bridge.dirty
                    width: 6
                    height: 6
                    radius: 3
                    color: Theme.accent
                }
                IconButton {
                    visible: bridge.dirty
                    icon: "save"
                    size: 20
                    iconSize: 12
                    tooltip: "Save changes"
                    showBackground: false
                    onClicked: root.saveRequested()
                }
            }

            MouseArea {
                id: titleMouse
                anchors.fill: parent
                hoverEnabled: true
                acceptedButtons: Qt.NoButton
            }
        }

        Item { Layout.fillWidth: true }

        Row {
            Layout.alignment: Qt.AlignVCenter
            spacing: 0

            CaptionButton { icon: "minimize" }
            CaptionButton { icon: root.maximized ? "restore" : "maximize" }
            CaptionButton { icon: "close"; closeButton: true }
        }
    }
}
