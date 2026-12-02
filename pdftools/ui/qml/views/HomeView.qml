import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Start centre: open, create, combine and recent documents. */
Item {
    id: root

    signal openRequested()
    signal newRequested()
    signal combineRequested()
    signal openPathRequested(string path)

    readonly property var features: [
        { "icon": "text", "title": "Edit and annotate", "text": "Text boxes, ink, highlights, shapes and notes." },
        { "icon": "signature", "title": "Sign documents", "text": "Draw, type or upload a signature in seconds." },
        { "icon": "compress", "title": "Compress PDFs", "text": "Shrink scans and photos while keeping them sharp." },
        { "icon": "combine", "title": "Combine anything", "text": "PDF, Word, Excel, PowerPoint and images in one file." },
        { "icon": "split", "title": "Split and export", "text": "Extract ranges, split evenly or export page images." },
        { "icon": "shield", "title": "Protect and redact", "text": "Passwords, permissions and permanent redaction." }
    ]

    Flickable {
        id: flick
        anchors.fill: parent
        clip: true
        contentWidth: width
        contentHeight: body.implicitHeight + 64
        boundsBehavior: Flickable.StopAtBounds

        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: body
            width: Math.min(1080, flick.width - 72)
            x: Math.max(28, (flick.width - width) / 2)
            y: 26
            spacing: 22

            // ------------------------------------------------------- hero
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 268
                radius: 20
                color: Theme.surfaceAlt
                border.width: 1
                border.color: Theme.stroke

                Rectangle {
                    anchors.fill: parent
                    radius: parent.radius
                    gradient: Gradient {
                        GradientStop { position: 0.0; color: "#F7FBFF" }
                        GradientStop { position: 0.55; color: "#F1F7FE" }
                        GradientStop { position: 1.0; color: "#EAF2FC" }
                    }
                    opacity: 0.85
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 38
                    anchors.rightMargin: 22
                    anchors.topMargin: 22
                    anchors.bottomMargin: 22
                    spacing: 12

                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        spacing: 10

                        Rectangle {
                            height: 22
                            width: badgeRow.implicitWidth + 18
                            radius: 11
                            color: "#FFFFFF"
                            border.width: 1
                            border.color: Theme.alpha(Theme.accent, 0.18)
                            Row {
                                id: badgeRow
                                anchors.centerIn: parent
                                spacing: 5
                                Rectangle { width: 6; height: 6; radius: 3; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter }
                                Text {
                                    text: "Windows 11 Fluent · Mica"
                                    color: Theme.accent
                                    font.family: Theme.fontFamily
                                    font.pixelSize: 9
                                    font.weight: Font.DemiBold
                                    font.letterSpacing: 0.3
                                    anchors.verticalCenter: parent.verticalCenter
                                }
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: "Every PDF tool,\nin one calm place."
                            color: Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: 34
                            font.weight: Font.DemiBold
                            lineHeight: 1.08
                            wrapMode: Text.WordWrap
                        }

                        Text {
                            Layout.fillWidth: true
                            Layout.maximumWidth: 470
                            text: "Read, edit, sign, compress and combine documents without leaving your desktop. Everything stays on this PC."
                            color: Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeBodyLarge
                            lineHeight: 1.35
                            wrapMode: Text.WordWrap
                        }

                        Item { Layout.fillHeight: true }

                        RowLayout {
                            spacing: 9
                            AppButton {
                                text: "Open PDF"
                                icon: "open"
                                primary: true
                                implicitHeight: 38
                                onClicked: root.openRequested()
                            }
                            AppButton {
                                text: "Create blank"
                                icon: "file-plus"
                                implicitHeight: 38
                                onClicked: root.newRequested()
                            }
                            AppButton {
                                text: "Combine files"
                                icon: "combine"
                                implicitHeight: 38
                                onClicked: root.combineRequested()
                            }
                        }
                    }

                    HeroArt {
                        Layout.alignment: Qt.AlignVCenter | Qt.AlignRight
                        Layout.preferredWidth: 420
                        Layout.preferredHeight: 240
                    }
                }
            }

            // ----------------------------------------------------- recent
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 2
                spacing: 10

                Text {
                    text: "Recent documents"
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSubtitle
                    font.weight: Font.DemiBold
                }
                Item { Layout.fillWidth: true }
                AppButton {
                    visible: bridge.recentFiles.length > 0
                    text: "Clear"
                    subtle: true
                    small: true
                    onClicked: bridge.clearRecent()
                }
            }

            Grid {
                Layout.fillWidth: true
                columns: width > 780 ? 2 : 1
                spacing: 10
                property real cellWidth: (width - (columns - 1) * spacing) / columns

                Repeater {
                    model: bridge.recentFiles

                    delegate: Rectangle {
                        id: recentCard
                        required property var modelData
                        required property int index

                        width: parent.cellWidth
                        height: 74
                        radius: Theme.radius
                        color: recentMouse.containsMouse ? "#FFFFFF" : Theme.surfaceAlt
                        border.width: 1
                        border.color: recentMouse.containsMouse ? Theme.alpha(Theme.accent, 0.35) : Theme.stroke

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 12
                            spacing: 11

                            Rectangle {
                                width: 38
                                height: 38
                                radius: 8
                                color: "#FFFFFF"
                                border.width: 1
                                border.color: Theme.stroke
                                Icon {
                                    anchors.centerIn: parent
                                    name: "file-text"
                                    size: 18
                                    color: Theme.accent
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                Text {
                                    Layout.fillWidth: true
                                    text: recentCard.modelData.stem
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeBody
                                    font.weight: Font.Medium
                                    elide: Text.ElideMiddle
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: recentCard.modelData.folder + "  ·  " + recentCard.modelData.size
                                    color: Theme.textTertiary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeCaption
                                    elide: Text.ElideMiddle
                                }
                            }
                            Icon {
                                name: "chevron-right"
                                size: 14
                                color: Theme.textTertiary
                            }
                        }

                        MouseArea {
                            id: recentMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.openPathRequested(recentCard.modelData.path)
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                visible: bridge.recentFiles.length === 0
                height: 96
                radius: Theme.radius
                color: Theme.alpha(Theme.surfaceAlt, 0.6)
                border.width: 1
                border.color: Theme.stroke

                RowLayout {
                    anchors.centerIn: parent
                    spacing: 10
                    Icon { name: "clock"; size: 18; color: Theme.textTertiary }
                    Text {
                        text: "Documents you open will appear here."
                        color: Theme.textTertiary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeBody
                    }
                }
            }

            // --------------------------------------------------- features
            Text {
                Layout.topMargin: 8
                text: "What you can do"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSubtitle
                font.weight: Font.DemiBold
            }

            Grid {
                Layout.fillWidth: true
                columns: width > 760 ? 3 : 2
                spacing: 10
                property real cellWidth: (width - (columns - 1) * spacing) / columns

                Repeater {
                    model: root.features

                    delegate: Rectangle {
                        required property var modelData
                        width: parent.cellWidth
                        height: 92
                        radius: Theme.radius
                        color: Theme.surfaceAlt
                        border.width: 1
                        border.color: Theme.stroke

                        RowLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 11

                            Rectangle {
                                width: 34
                                height: 34
                                radius: 9
                                color: Theme.accentSoft
                                Layout.alignment: Qt.AlignVCenter
                                Icon {
                                    anchors.centerIn: parent
                                    name: modelData.icon
                                    size: 17
                                    color: Theme.accent
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.alignment: Qt.AlignVCenter
                                spacing: 3
                                Text {
                                    text: modelData.title
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeSmall
                                    font.weight: Font.DemiBold
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: modelData.text
                                    color: Theme.textSecondary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeCaption
                                    lineHeight: 1.3
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }
                    }
                }
            }

            Item { Layout.fillWidth: true; Layout.preferredHeight: 6 }
        }
    }
}
