import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

/*! Shared modal shell: title, description, body and Fluent footer actions. */
Popup {
    id: root

    property string title: ""
    property string description: ""
    property string primaryText: "Apply"
    property string secondaryText: "Cancel"
    property bool primaryEnabled: true
    property bool destructive: false
    property bool showSecondary: true
    property bool showFooter: true
    property bool closeOnPrimary: true
    default property alias content: body.data

    signal accepted()
    signal dismissed()

    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    padding: 0
    anchors.centerIn: Overlay.overlay
    width: Math.min(560, (Overlay.overlay ? Overlay.overlay.width : 600) - 72)
    property bool completed: false

    onVisibleChanged: if (visible) completed = false
    onClosed: {
        if (!completed)
            root.dismissed()
    }

    Overlay.modal: Rectangle {
        color: Theme.dark ? "#A6000000" : "#59000000"
        Behavior on opacity { NumberAnimation { duration: Theme.duration } }
    }

    enter: Transition {
        ParallelAnimation {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.duration }
            NumberAnimation { property: "scale"; from: 0.98; to: 1; duration: Theme.duration; easing.type: Easing.OutCubic }
        }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Theme.durationFast }
    }

    background: Rectangle {
        radius: Theme.radiusLarge
        color: Theme.dialog
        border.width: 1
        border.color: Theme.strokeStrong
    }

    contentItem: ColumnLayout {
        spacing: 0

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: headerColumn.implicitHeight + 46

            ColumnLayout {
                id: headerColumn
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.leftMargin: 24
                anchors.rightMargin: 60
                anchors.topMargin: 22
                spacing: 5

                Text {
                    Layout.fillWidth: true
                    text: root.title
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSubtitle + 2
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                }
                Text {
                    Layout.fillWidth: true
                    visible: root.description !== ""
                    text: root.description
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeBody
                    lineHeight: 1.35
                    wrapMode: Text.WordWrap
                }
            }

            IconButton {
                anchors.top: parent.top
                anchors.right: parent.right
                anchors.margins: 12
                icon: "close"
                size: 30
                iconSize: 15
                tooltip: "Close"
                onClicked: root.close()
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.topMargin: 4
            Layout.bottomMargin: 22
            spacing: 14
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1
            color: Theme.divider
            visible: root.showFooter
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.topMargin: 16
            Layout.bottomMargin: 18
            spacing: 8
            visible: root.showFooter

            Item { Layout.fillWidth: true }

            AppButton {
                visible: root.showSecondary
                text: root.secondaryText
                onClicked: {
                    root.completed = true
                    root.close()
                    root.dismissed()
                }
            }
            AppButton {
                text: root.primaryText
                primary: !root.destructive
                danger: root.destructive
                enabled: root.primaryEnabled
                onClicked: {
                    root.completed = true
                    root.accepted()
                    if (root.closeOnPrimary)
                        root.close()
                }
            }
        }
    }
}
