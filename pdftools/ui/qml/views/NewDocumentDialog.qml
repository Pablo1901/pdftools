import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Create a blank PDF from a standard page size. */
DialogShell {
    id: root

    property string preset: "a4"
    property int pages: 1

    title: "Create a blank PDF"
    description: "Pick a page size and how many pages to start with."
    primaryText: "Create document"

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 14

        Segmented {
            Layout.fillWidth: true
            options: [
                { "value": "a4", "label": "A4" },
                { "value": "letter", "label": "Letter" },
                { "value": "a3", "label": "A3" },
                { "value": "a5", "label": "A5" }
            ]
            value: root.preset
            onChanged: (v) => root.preset = v
        }

        ValueSlider {
            Layout.fillWidth: true
            label: "Pages"
            from: 1
            to: 20
            step: 1
            value: root.pages
            onMoved: (v) => root.pages = v
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 58
            radius: Theme.radius
            color: Theme.surfaceAlt
            border.width: 1
            border.color: Theme.stroke

            RowLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 10
                Icon { name: "file-plus"; size: 18; color: Theme.accent }
                Text {
                    Layout.fillWidth: true
                    text: "Blank pages are created at 72 DPI and can be annotated, signed and organised right away."
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

    onAccepted: bridge.newDocument(root.preset, root.pages)
}
