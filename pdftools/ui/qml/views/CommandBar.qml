import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Primary command surface with file, edit, page and document actions. */
Rectangle {
    id: root

    signal openRequested()
    signal newRequested()
    signal saveAsRequested()
    signal combineRequested()
    signal splitRequested()
    signal compressRequested()
    signal protectRequested()
    signal exportRequested()
    signal printRequested()
    signal searchRequested()

    height: Theme.commandBarHeight
    color: "transparent"
    z: 40

    property bool resultsOpen: false

    function focusSearch() {
        searchField.forceFocus()
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Theme.divider
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        spacing: 6

        AppButton {
            small: true
            icon: "open"
            text: "Open"
            onClicked: root.openRequested()
        }
        AppButton {
            small: true
            icon: "save"
            text: "Save"
            enabled: bridge.hasDocument
            onClicked: {
                if (bridge.docPath === "")
                    root.saveAsRequested()
                else
                    bridge.saveDocument()
            }
        }
        IconButton {
            icon: "copy"
            size: 30
            iconSize: 15
            tooltip: "Save a copy (Ctrl+Shift+S)"
            enabled: bridge.hasDocument
            onClicked: root.saveAsRequested()
        }
        IconButton {
            icon: "file-plus"
            size: 30
            iconSize: 15
            tooltip: "New blank PDF"
            onClicked: root.newRequested()
        }

        Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 20; Layout.leftMargin: 4; Layout.rightMargin: 4; color: Theme.divider }

        IconButton {
            icon: "undo"
            size: 30
            iconSize: 16
            tooltip: "Undo (Ctrl+Z)"
            enabled: bridge.canUndo
            onClicked: bridge.undo()
        }
        IconButton {
            icon: "redo"
            size: 30
            iconSize: 16
            tooltip: "Redo (Ctrl+Y)"
            enabled: bridge.canRedo
            onClicked: bridge.redo()
        }

        Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 20; Layout.leftMargin: 4; Layout.rightMargin: 4; color: Theme.divider }

        AppButton {
            small: true
            subtle: true
            icon: "combine"
            text: "Combine"
            onClicked: root.combineRequested()
        }
        AppButton {
            small: true
            subtle: true
            icon: "split"
            text: "Split"
            enabled: bridge.hasDocument
            onClicked: root.splitRequested()
        }
        AppButton {
            small: true
            subtle: true
            icon: "compress"
            text: "Compress"
            enabled: bridge.hasDocument
            onClicked: root.compressRequested()
        }
        AppButton {
            small: true
            subtle: true
            icon: "shield"
            text: "Protect"
            enabled: bridge.hasDocument
            onClicked: root.protectRequested()
        }
        AppButton {
            small: true
            subtle: true
            icon: "download"
            text: "Export"
            enabled: bridge.hasDocument
            onClicked: root.exportRequested()
        }
        IconButton {
            icon: "printer"
            size: 30
            iconSize: 15
            tooltip: "Print (Ctrl+P)"
            enabled: bridge.hasDocument
            onClicked: root.printRequested()
        }

        Item { Layout.fillWidth: true }

        AppTextField {
            id: searchField
            Layout.preferredWidth: 208
            Layout.alignment: Qt.AlignVCenter
            icon: "search"
            placeholder: "Search document"
            enabled: bridge.hasDocument
            onTextChanged: searchDebounce.restart()
            onAccepted: root.runSearch()
        }

        IconButton {
            icon: "layers"
            size: 30
            iconSize: 16
            checked: ToolState.showPages
            tooltip: ToolState.showPages ? "Hide pages panel" : "Show pages panel"
            onClicked: ToolState.showPages = !ToolState.showPages
        }
        IconButton {
            icon: "grid"
            size: 30
            iconSize: 15
            checked: ToolState.showInspector
            tooltip: ToolState.showInspector ? "Hide properties" : "Show properties"
            onClicked: ToolState.showInspector = !ToolState.showInspector
        }
    }

    Timer {
        id: searchDebounce
        interval: 260
        onTriggered: root.runSearch()
    }

    function runSearch() {
        var query = searchField.text.trim()
        if (query.length < 2) {
            bridge.clearSearch()
            root.resultsOpen = false
            return
        }
        bridge.search(query)
        root.resultsOpen = true
    }

    function jumpTo(page) {
        bridge.setCurrentPage(page)
        root.resultsOpen = false
    }

    // Search results float below the bar, above the canvas.
    Rectangle {
        id: resultsPanel
        visible: root.resultsOpen && bridge.searchResults.length > 0 && searchField.text.trim().length >= 2
        x: searchField.mapToItem(root, 0, 0).x + searchField.width - width
        y: root.height + 6
        width: 380
        height: Math.min(340, resultsColumn.implicitHeight + 20)
        radius: Theme.radiusLarge
        color: Theme.dialog
        border.width: 1
        border.color: Theme.strokeStrong
        z: 200

        ColumnLayout {
            id: resultsColumn
            anchors.fill: parent
            anchors.margins: 10
            spacing: 2

            RowLayout {
                Layout.fillWidth: true
                Layout.leftMargin: 6
                Layout.rightMargin: 4
                Text {
                    Layout.fillWidth: true
                    text: bridge.searchResults.length + (bridge.searchResults.length === 1 ? " result" : " results")
                    color: Theme.textSecondary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                    font.weight: Font.Medium
                }
                IconButton {
                    icon: "close"
                    size: 22
                    iconSize: 11
                    tooltip: "Close"
                    showBackground: false
                    onClicked: root.resultsOpen = false
                }
            }

            ListView {
                id: resultsList
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(285, contentHeight)
                clip: true
                model: bridge.searchResults
                spacing: 1

                delegate: Rectangle {
                    required property var modelData
                    width: resultsList.width
                    height: 42
                    radius: Theme.radiusSmall
                    color: resultMouse.containsMouse ? Theme.hover : "transparent"

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 6
                        anchors.rightMargin: 6
                        spacing: 9

                        Rectangle {
                            width: 26
                            height: 20
                            radius: 4
                            color: Theme.accentSoft
                            Text {
                                anchors.centerIn: parent
                                text: modelData.page + 1
                                color: Theme.accent
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.sizeCaption
                                font.weight: Font.DemiBold
                            }
                        }
                        Text {
                            Layout.fillWidth: true
                            text: modelData.snippet
                            color: Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeSmall
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        id: resultMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.jumpTo(modelData.page)
                    }
                }
            }
        }
    }
}
