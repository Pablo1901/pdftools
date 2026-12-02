import QtQuick
import QtQuick.Layouts
import "../theme"

/*! Bottom-centre toast stack fed by the bridge's ``notify`` signal. */
Item {
    id: host

    property int maxWidth: 440

    function show(title, message, kind) {
        if (toasts.count >= 4)
            toasts.remove(0)
        toasts.append({
            "title": title,
            "message": message,
            "kind": kind || "info"
        })
    }

    ListModel { id: toasts }

    Column {
        id: stack
        width: Math.min(host.maxWidth, host.width - 40)
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 20
        spacing: 8

        Repeater {
            model: toasts

            delegate: Rectangle {
                id: card
                required property int index
                required property string title
                required property string message
                required property string kind

                width: stack.width
                height: Math.max(50, row.implicitHeight + 20)
                radius: Theme.radius
                color: Theme.dialog
                border.width: 1
                border.color: kind === "error" ? Theme.alpha(Theme.danger, 0.35)
                                                : (kind === "success" ? Theme.alpha(Theme.success, 0.32) : Theme.strokeStrong)
                opacity: 0
                transform: Translate { id: shift; y: 10 }

                Component.onCompleted: {
                    reveal.start()
                    revealY.start()
                }
                NumberAnimation { id: reveal; target: card; property: "opacity"; to: 1; duration: 180; easing.type: Easing.OutCubic }
                NumberAnimation { id: revealY; target: shift; property: "y"; to: 0; duration: 220; easing.type: Easing.OutCubic }

                Timer {
                    interval: card.kind === "error" ? 6500 : 3800
                    running: true
                    onTriggered: toasts.remove(card.index)
                }

                RowLayout {
                    id: row
                    anchors.fill: parent
                    anchors.leftMargin: 14
                    anchors.rightMargin: 10
                    anchors.topMargin: 9
                    anchors.bottomMargin: 9
                    spacing: 11

                    Rectangle {
                        Layout.alignment: Qt.AlignTop
                        width: 24
                        height: 24
                        radius: 12
                        color: card.kind === "error" ? Theme.dangerSoft
                               : (card.kind === "success" ? Theme.successSoft : Theme.infoSoft)

                        Icon {
                            anchors.centerIn: parent
                            name: card.kind === "error" ? "warning" : (card.kind === "success" ? "check" : "info")
                            size: 14
                            color: card.kind === "error" ? Theme.danger
                                   : (card.kind === "success" ? Theme.success : Theme.accent)
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        Text {
                            Layout.fillWidth: true
                            text: card.title
                            color: Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeBody
                            font.weight: Font.DemiBold
                            elide: Text.ElideRight
                        }
                        Text {
                            Layout.fillWidth: true
                            visible: card.message !== ""
                            text: card.message
                            color: Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeSmall
                            wrapMode: Text.WordWrap
                            maximumLineCount: 3
                            elide: Text.ElideRight
                        }
                    }

                    IconButton {
                        icon: "close"
                        size: 24
                        iconSize: 12
                        showBackground: false
                        tooltip: ""
                        Layout.alignment: Qt.AlignTop
                        onClicked: toasts.remove(card.index)
                    }
                }
            }
        }
    }
}
