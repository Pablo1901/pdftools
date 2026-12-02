import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Export the current page, all pages, or the document text. */
DialogShell {
    id: root

    property string mode: "page"
    property int dpi: 150

    title: "Export"
    description: "Write pages as images or pull the text out of the document."
    primaryText: "Choose destination"
    primaryEnabled: bridge.hasDocument

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        Segmented {
            Layout.fillWidth: true
            options: [
                { "value": "page", "label": "Current page" },
                { "value": "all", "label": "All pages" },
                { "value": "text", "label": "Text" }
            ]
            value: root.mode
            onChanged: (v) => root.mode = v
        }

        ValueSlider {
            Layout.fillWidth: true
            visible: root.mode !== "text"
            label: "Resolution"
            from: 72
            to: 300
            step: 6
            value: root.dpi
            suffix: " DPI"
            onMoved: (v) => root.dpi = v
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 52
            radius: Theme.radius
            color: Theme.surfaceAlt
            border.width: 1
            border.color: Theme.stroke

            RowLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 8
                Icon {
                    name: root.mode === "text" ? "file-text" : "image"
                    size: 16
                    color: Theme.accent
                }
                Text {
                    Layout.fillWidth: true
                    text: root.mode === "page" ? "A PNG of page " + (bridge.currentPage + 1)
                          : root.mode === "all" ? "One PNG per page at " + root.dpi + " DPI"
                          : "A plain-text copy of the whole document"
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

    FileDialog {
        id: pngPicker
        title: "Export page as PNG"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "png"
        nameFilters: ["PNG images (*.png)"]
        onAccepted: bridge.exportPageImage("" + selectedFile, root.dpi)
    }

    FolderDialog {
        id: folderPicker
        title: "Choose a folder for the page images"
        onAccepted: bridge.exportAllImages("" + selectedFolder, root.dpi)
    }

    FileDialog {
        id: textPicker
        title: "Export text"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "txt"
        nameFilters: ["Text files (*.txt)"]
        onAccepted: bridge.exportText("" + selectedFile)
    }

    onAccepted: {
        if (root.mode === "page")
            pngPicker.open()
        else if (root.mode === "all")
            folderPicker.open()
        else
            textPicker.open()
    }
}
