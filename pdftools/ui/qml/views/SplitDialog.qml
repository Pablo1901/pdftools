import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Split a document by ranges, fixed chunks or a single extraction. */
DialogShell {
    id: root

    property string mode: "ranges"
    property string rangeText: ""
    property int every: 1

    title: "Split PDF"
    description: "Write separate files without touching the open document."
    primaryText: "Choose destination"
    primaryEnabled: bridge.hasDocument

    function effectiveRange() {
        var value = rangeText.trim()
        return value === "" ? "1-" : value
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        Segmented {
            Layout.fillWidth: true
            options: [
                { "value": "ranges", "label": "By ranges" },
                { "value": "every", "label": "Every N" },
                { "value": "extract", "label": "Extract" }
            ]
            value: root.mode
            onChanged: (v) => root.mode = v
        }

        AppTextField {
            Layout.fillWidth: true
            visible: root.mode !== "every"
            label: root.mode === "extract" ? "Pages to extract" : "Page ranges"
            placeholder: root.mode === "extract" ? "e.g. 1-3, 5, 8-" : "e.g. 1-3; 5; 8-"
            onTextChanged: root.rangeText = text
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4
            visible: root.mode === "every"

            ValueSlider {
                Layout.fillWidth: true
                label: "Pages per file"
                from: 1
                to: 20
                step: 1
                value: root.every
                suffix: " pages"
                onMoved: (v) => root.every = v
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 48
            radius: Theme.radius
            color: Theme.surfaceAlt
            border.width: 1
            border.color: Theme.stroke

            RowLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8
                Icon { name: "info"; size: 15; color: Theme.textSecondary }
                Text {
                    Layout.fillWidth: true
                    text: root.mode === "extract"
                          ? "The selected range becomes one new PDF. Commas combine pages."
                          : (root.mode === "every"
                             ? "Each file receives " + root.every + " page" + (root.every === 1 ? "" : "s") + "."
                             : "Each line or ; group becomes its own PDF. Leave empty to split every page.")
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

    FolderDialog {
        id: folderPicker
        title: "Choose an output folder"
        onAccepted: {
            if (root.mode === "every")
                bridge.splitEveryTo(root.every, "" + selectedFolder)
            else
                bridge.splitRangesTo(root.effectiveRange(), "" + selectedFolder)
        }
    }

    FileDialog {
        id: filePicker
        title: "Save extracted pages"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "pdf"
        nameFilters: ["PDF documents (*.pdf)"]
        onAccepted: bridge.extractPagesTo(root.effectiveRange(), "" + selectedFile)
    }

    onAccepted: {
        if (root.mode === "extract")
            filePicker.open()
        else
            folderPicker.open()
    }
}
