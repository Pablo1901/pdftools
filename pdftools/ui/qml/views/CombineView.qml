import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Assemble PDFs, Office files and images into one document. */
Item {
    id: root

    signal backRequested()

    property string outputName: "Combined document"

    function kindColour(kind) {
        if (kind === "PDF")
            return Theme.dark ? "#FF8B7E" : "#C42B1C"
        if (kind === "Word")
            return Theme.dark ? "#7EB6FF" : "#185ABD"
        if (kind === "PowerPoint")
            return Theme.dark ? "#FF9A7A" : "#C43E1C"
        if (kind === "Excel")
            return Theme.dark ? "#7CD99A" : "#107C41"
        if (kind === "Image")
            return Theme.dark ? "#8BDB8B" : "#0F7B0F"
        return Theme.textSecondary
    }

    RowLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 18

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 14

            RowLayout {
                Layout.fillWidth: true
                spacing: 10

                ColumnLayout {
                    spacing: 2
                    Text {
                        text: "Combine files"
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeTitle
                        font.weight: Font.DemiBold
                    }
                    Text {
                        text: "Mix PDFs, Word, Excel, PowerPoint, text and images into a single PDF."
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                    }
                }
                Item { Layout.fillWidth: true }
                AppButton {
                    text: "Back"
                    icon: "arrow-left"
                    subtle: true
                    onClicked: root.backRequested()
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 88
                radius: Theme.radiusLarge
                color: Theme.surfaceAlt
                border.width: 1
                border.color: Theme.divider

                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14

                    Rectangle {
                        width: 42
                        height: 42
                        radius: 10
                        color: Theme.accentSoft
                        Icon {
                            anchors.centerIn: parent
                            name: "folder-plus"
                            size: 20
                            color: Theme.accent
                        }
                    }
                    ColumnLayout {
                        spacing: 2
                        Text {
                            text: "Add files to combine"
                            color: Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeBody
                            font.weight: Font.Medium
                        }
                        Text {
                            text: "You can also drop files here."
                            color: Theme.textTertiary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeCaption
                        }
                    }
                    Item { Layout.fillWidth: true }
                    AppButton {
                        text: "Add files"
                        icon: "plus"
                        primary: true
                        onClicked: addDialog.open()
                    }
                }
            }

            Rectangle {
                id: filesCard
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: Theme.radiusLarge
                color: Theme.surface
                border.width: 1
                border.color: Theme.stroke

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 0

                    Item {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 34
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 12
                            Text {
                                text: "FILES"
                                color: Theme.textTertiary
                                font.family: Theme.fontFamily
                                font.pixelSize: 9
                                font.weight: Font.DemiBold
                                font.letterSpacing: 0.8
                            }
                            Item { Layout.fillWidth: true }
                            Text {
                                text: bridge.combineCount + (bridge.combineCount === 1 ? " file" : " files")
                                color: Theme.textTertiary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.sizeCaption
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; height: 1; color: Theme.divider }

                    ListView {
                        id: fileList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: bridge.combineItems
                        spacing: 1
                        boundsBehavior: Flickable.StopAtBounds

                        delegate: Item {
                            id: fileRow
                            required property var modelData
                            required property int index
                            width: fileList.width
                            height: 54

                            Rectangle {
                                anchors.fill: parent
                                color: rowMouse.containsMouse ? Theme.hover : "transparent"
                            }

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 12
                                anchors.rightMargin: 8
                                spacing: 9

                                Rectangle {
                                    width: 30
                                    height: 30
                                    radius: 7
                                    color: Theme.alpha(Qt.color(root.kindColour(fileRow.modelData.kind)), 0.12)
                                    Text {
                                        anchors.centerIn: parent
                                        text: fileRow.modelData.kind.charAt(0)
                                        color: root.kindColour(fileRow.modelData.kind)
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                    }
                                }

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        Layout.fillWidth: true
                                        text: fileRow.modelData.name
                                        color: Theme.text
                                        font.family: Theme.fontFamily
                                        font.pixelSize: Theme.sizeSmall
                                        font.weight: Font.Medium
                                        elide: Text.ElideMiddle
                                    }
                                    Text {
                                        Layout.fillWidth: true
                                        text: fileRow.modelData.kind + " · " + fileRow.modelData.size
                                              + (fileRow.modelData.locked ? " · password protected" : "")
                                        color: Theme.textTertiary
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 9
                                        elide: Text.ElideRight
                                    }
                                }

                                AppTextField {
                                    Layout.preferredWidth: 96
                                    Layout.preferredHeight: 32
                                    placeholder: "All pages"
                                    text: fileRow.modelData.pages
                                    onEditingFinished: bridge.combineSetPages(fileRow.index, text)
                                }

                                IconButton {
                                    icon: "chevron-up"
                                    size: 24
                                    iconSize: 12
                                    tooltip: "Move up"
                                    showBackground: false
                                    enabled: fileRow.index > 0
                                    onClicked: bridge.combineMove(fileRow.index, fileRow.index - 1)
                                }
                                IconButton {
                                    icon: "chevron-down"
                                    size: 24
                                    iconSize: 12
                                    tooltip: "Move down"
                                    showBackground: false
                                    enabled: fileRow.index < bridge.combineCount - 1
                                    onClicked: bridge.combineMove(fileRow.index, fileRow.index + 1)
                                }
                                IconButton {
                                    icon: "close"
                                    size: 24
                                    iconSize: 12
                                    tooltip: "Remove"
                                    showBackground: false
                                    onClicked: bridge.combineRemove(fileRow.index)
                                }
                            }

                            MouseArea {
                                id: rowMouse
                                anchors.fill: parent
                                anchors.rightMargin: 120
                                hoverEnabled: true
                                acceptedButtons: Qt.NoButton
                            }
                        }
                    }
                }

                ColumnLayout {
                    anchors.centerIn: parent
                    visible: bridge.combineCount === 0
                    spacing: 7
                    Icon {
                        name: "layers"
                        size: 28
                        color: Theme.textTertiary
                        Layout.alignment: Qt.AlignHCenter
                    }
                    Text {
                        text: "No files added yet"
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeBody
                        font.weight: Font.Medium
                        Layout.alignment: Qt.AlignHCenter
                    }
                    Text {
                        text: "Add PDFs, images or Office documents to begin."
                        color: Theme.textTertiary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeCaption
                        Layout.alignment: Qt.AlignHCenter
                    }
                }
            }
        }

        ColumnLayout {
            Layout.preferredWidth: 300
            Layout.fillHeight: true
            spacing: 12

            PanelSection {
                title: "Output"
                icon: "file-plus"

                AppTextField {
                    id: outputField
                    objectName: "combineNameField"
                    Layout.fillWidth: true
                    label: "File name"
                    text: root.outputName
                    placeholder: "Combined document"
                    onTextChanged: root.outputName = text
                }

                Rectangle {
                    Layout.fillWidth: true
                    height: 1
                    color: Theme.divider
                }

                RowLayout {
                    Layout.fillWidth: true
                    Text {
                        Layout.fillWidth: true
                        text: "Pages in result"
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                    }
                    Text {
                        text: root.totalPages() === 0 && root.unknownPages()
                              ? "—"
                              : (root.unknownPages() ? "~" + root.totalPages() : root.totalPages() + "")
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                        font.weight: Font.DemiBold
                    }
                }

                AppButton {
                    Layout.fillWidth: true
                    text: "Combine PDF"
                    icon: "combine"
                    primary: true
                    enabled: bridge.combineCount > 0
                    onClicked: {
                        var folder = bridge.lastFolder
                        var url = root.localFileUrl(folder, root.outputName)
                        if (url !== "")
                            saveDialog.currentFile = url
                        saveDialog.open()
                    }
                }
                AppButton {
                    Layout.fillWidth: true
                    text: "Clear list"
                    subtle: true
                    enabled: bridge.combineCount > 0
                    onClicked: bridge.combineClear()
                }
            }

            PanelSection {
                title: "How it works"
                icon: "info"

                Text {
                    Layout.fillWidth: true
                    text: "Files are stitched in the order shown. Leave a page range empty for every page, or type ranges like 1-3, 6."
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeCaption
                    lineHeight: 1.45
                    wrapMode: Text.WordWrap
                }
                Text {
                    Layout.fillWidth: true
                    text: "Word, Excel and PowerPoint are converted with LibreOffice when available, or rendered natively."
                    color: Theme.textTertiary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeCaption
                    lineHeight: 1.45
                    wrapMode: Text.WordWrap
                }
            }

            Item { Layout.fillHeight: true }
        }
    }

    function totalPages() {
        var count = 0
        var items = bridge.combineItems
        for (var i = 0; i < items.length; i++)
            count += items[i].pageCount || 0
        return count
    }

    function localFileUrl(folder, name) {
        var base = ("" + folder).replace(/\\/g, "/")
        if (base === "")
            return ""
        if (base.charAt(0) !== "/")
            base = "/" + base          // C:/Users -> /C:/Users
        var fileName = ("" + name).trim()
        if (fileName === "")
            fileName = "Combined document"
        if (!/\.pdf$/i.test(fileName))
            fileName += ".pdf"
        return "file://" + encodeURI(base) + "/" + encodeURIComponent(fileName)
    }

    function unknownPages() {
        var items = bridge.combineItems
        for (var i = 0; i < items.length; i++) {
            if ((items[i].pageCount || 0) === 0 && items[i].kind !== "PDF" && items[i].kind !== "Image")
                return true
        }
        return false
    }

    FileDialog {
        id: addDialog
        title: "Add files to combine"
        fileMode: FileDialog.OpenFiles
        nameFilters: ["Supported files (*.pdf *.docx *.doc *.pptx *.ppt *.xlsx *.xls *.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff *.txt *.md *.html *.csv *.rtf *.odt *.odp *.ods)", "All files (*)"]
        onAccepted: {
            var files = []
            for (var i = 0; i < selectedFiles.length; i++)
                files.push("" + selectedFiles[i])
            bridge.combineAddFiles(files)
        }
    }

    signal combineAccepted(string path)

    FileDialog {
        id: saveDialog
        objectName: "combineSaveDialog"
        title: "Save combined PDF"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "pdf"
        nameFilters: ["PDF documents (*.pdf)"]
        onAccepted: root.combineAccepted("" + selectedFile)
    }
}
