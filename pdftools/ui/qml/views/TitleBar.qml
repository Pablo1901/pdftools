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

    readonly property bool maximized: Window.window ? !!Window.window.windowMaximized : false

    function toggleMaximize() {
        var w = Window.window
        if (!w)
            return
        if (w.toggleMaximizeAnimated)
            w.toggleMaximizeAnimated()
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Theme.divider
    }

    // Drag surface, behind the buttons. Starting a system move on press would
    // restore a maximized window on a mere click; wait for a small drag first
    // so single and double clicks still reach the maximize toggle.
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        property point pressPoint: Qt.point(0, 0)
        property bool moving: false

        onPressed: (mouse) => {
            pressPoint = Qt.point(mouse.x, mouse.y)
            moving = false
        }
        onPositionChanged: (mouse) => {
            if (!pressed || moving || !Window.window)
                return
            if (Math.abs(mouse.x - pressPoint.x) + Math.abs(mouse.y - pressPoint.y) < 4)
                return
            moving = true
            if (Window.window.prepareWindowDrag)
                Window.window.prepareWindowDrag(mouse.x)
            Window.window.startSystemMove()
        }
        onReleased: moving = false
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
                Text {
                    visible: bridge.isConvertedDocument
                    text: "converted"
                    color: Theme.textTertiary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeCaption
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

        IconButton {
            Layout.alignment: Qt.AlignVCenter
            Layout.rightMargin: 4
            icon: Theme.dark ? "sun" : "moon"
            size: 32
            iconSize: 16
            tooltip: Theme.dark ? "Switch to light mode" : "Switch to dark mode"
            onClicked: bridge.toggleDarkMode()
        }

        Row {
            Layout.alignment: Qt.AlignVCenter
            spacing: 0

            CaptionButton { icon: "minimize" }
            CaptionButton { icon: root.maximized ? "restore" : "maximize" }
            CaptionButton { icon: "close"; closeButton: true }
        }
    }
}
