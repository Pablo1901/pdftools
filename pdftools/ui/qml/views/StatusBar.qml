import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Slim status strip with document facts. */
Rectangle {
    id: root

    height: Theme.statusBarHeight
    color: "transparent"

    readonly property bool ready: bridge.hasDocument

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
            color: bridge.busy ? Theme.warning : (bridge.hasDocument ? (bridge.dirty ? Theme.accent : Theme.success) : Theme.textTertiary)
        }
        Text {
            text: bridge.busy ? "Working…" : (bridge.hasDocument ? (bridge.dirty ? "Unsaved changes" : "All changes saved") : "Ready")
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

        Text {
            text: "PDF Tools " + bridge.appVersion
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
        }
    }
}
