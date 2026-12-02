import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Image downsampling presets for a compressed copy. */
DialogShell {
    id: root

    property string preset: "balanced"
    property int dpi: 150
    property int quality: 72
    property bool stripMetadata: false

    title: "Compress PDF"
    description: "A new copy is written with downsampled images. The open document is never changed."
    primaryText: "Choose output file"
    primaryEnabled: bridge.hasDocument

    readonly property var presets: ({
        "light": { "dpi": 200, "quality": 82, "title": "Light", "text": "Keeps detail. Best for text-heavy reports." },
        "balanced": { "dpi": 150, "quality": 72, "title": "Balanced", "text": "A good default for email and sharing." },
        "strong": { "dpi": 110, "quality": 58, "title": "Strong", "text": "Smallest file for scans and photos." }
    })

    function applyPreset(key) {
        preset = key
        dpi = presets[key].dpi
        quality = presets[key].quality
    }

    Component.onCompleted: applyPreset("balanced")

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        Segmented {
            Layout.fillWidth: true
            options: [
                { "value": "light", "label": "Light" },
                { "value": "balanced", "label": "Balanced" },
                { "value": "strong", "label": "Strong" }
            ]
            value: root.preset
            onChanged: (v) => root.applyPreset(v)
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 74
            radius: Theme.radius
            color: Theme.surfaceAlt
            border.width: 1
            border.color: Theme.stroke

            RowLayout {
                anchors.fill: parent
                anchors.margins: 14
                spacing: 12

                Rectangle {
                    width: 36
                    height: 36
                    radius: 9
                    color: Theme.accentSoft
                    Icon {
                        anchors.centerIn: parent
                        name: "compress"
                        size: 18
                        color: Theme.accent
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 3
                    Text {
                        text: root.presets[root.preset].title + " compression"
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeBody
                        font.weight: Font.Medium
                    }
                    Text {
                        Layout.fillWidth: true
                        text: root.presets[root.preset].text
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeCaption
                        wrapMode: Text.WordWrap
                    }
                }
                ColumnLayout {
                    spacing: 1
                    Text {
                        text: root.dpi + " DPI"
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                        font.weight: Font.DemiBold
                        Layout.alignment: Qt.AlignRight
                    }
                    Text {
                        text: "quality " + root.quality
                        color: Theme.textTertiary
                        font.family: Theme.fontFamily
                        font.pixelSize: 9
                        Layout.alignment: Qt.AlignRight
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Text {
                text: "Original size"
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                Layout.fillWidth: true
            }
            Text {
                text: bridge.fileSizeLabel
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                font.weight: Font.DemiBold
            }
        }

        ToggleRow {
            Layout.fillWidth: true
            label: "Remove metadata"
            hint: "Strips author, title and other document information from the copy."
            value: root.stripMetadata
            onToggled: (v) => root.stripMetadata = v
        }
    }

    FileDialog {
        id: picker
        title: "Save compressed PDF"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "pdf"
        nameFilters: ["PDF documents (*.pdf)"]
        onAccepted: bridge.compressTo("" + selectedFile, root.dpi, root.quality, root.stripMetadata)
    }

    onAccepted: picker.open()
}
