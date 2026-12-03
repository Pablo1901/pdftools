import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Slim status strip with document facts. */
Rectangle {
    id: root

    signal updateRequested()

    height: Theme.statusBarHeight
    color: "transparent"

    readonly property bool ready: bridge.hasDocument
    readonly property string statusText: bridge.busy ? "Working…"
        : !bridge.hasDocument ? "Ready"
        : bridge.dirty ? "Unsaved changes"
        : bridge.docPath === "" ? "Not saved yet"
        : "All changes saved"
    readonly property color statusColor: bridge.busy ? Theme.warning
        : !bridge.hasDocument ? Theme.textTertiary
        : bridge.dirty ? Theme.accent
        : bridge.docPath === "" ? Theme.textTertiary
        : Theme.success

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: 1
        color: Theme.divider
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        spacing: 10

        Rectangle {
            width: 6
            height: 6
            radius: 3
            color: root.statusColor
        }
        Text {
            text: root.statusText
            color: Theme.textSecondary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
            font.weight: Font.Medium
        }

        Item { width: 6 }

        Text {
            Layout.fillWidth: true
            text: bridge.hasDocument ? bridge.docPath : ""
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
            elide: Text.ElideMiddle
        }

        Text {
            visible: bridge.hasDocument
            text: bridge.pageCount + (bridge.pageCount === 1 ? " page" : " pages") + " · " + bridge.fileSizeLabel
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
        }

        Rectangle {
            visible: bridge.encrypted
            height: 17
            width: encRow.implicitWidth + 12
            radius: 8
            color: Theme.warningSoft
            Row {
                id: encRow
                anchors.centerIn: parent
                spacing: 4
                Icon { name: "lock"; size: 10; color: Theme.warning; anchors.verticalCenter: parent.verticalCenter }
                Text {
                    text: "Protected"
                    color: Theme.warning
                    font.family: Theme.fontFamily
                    font.pixelSize: 9
                    font.weight: Font.Medium
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }

        IconButton {
            icon: "refresh"
            size: 22
            iconSize: 12
            showBackground: false
            tooltip: "Check for updates"
            onClicked: root.updateRequested()
        }

        Text {
            text: "PDF Tools " + bridge.appVersion
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
        }
    }
}
