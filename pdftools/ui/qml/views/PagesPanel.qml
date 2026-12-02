import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Thumbnail rail with drag-to-reorder and per-page actions. */
Rectangle {
    id: root

    property int dragIndex: -1
    property int dragTarget: -1
    property real dragPos: 0
    property bool dragging: false

    width: 190
    implicitWidth: 190
    color: Theme.pane

    readonly property int rowHeight: 158

    function beginDrag(index, yInPanel) {
        dragIndex = index
        dragTarget = index
        dragPos = yInPanel
        dragging = true
        list.interactive = false
    }

    function updateDrag(yInPanel) {
        dragPos = yInPanel
        var localY = yInPanel - list.y + list.contentY
        var idx = list.indexAt(20, localY)
        dragTarget = idx >= 0 ? idx : (localY < 0 ? 0 : Math.max(0, list.count - 1))
    }

    function endDrag() {
        if (dragging && dragTarget >= 0 && dragTarget !== dragIndex)
            bridge.movePage(dragIndex, dragTarget)
        dragging = false
        dragIndex = -1
        dragTarget = -1
        list.interactive = true
    }

    Rectangle {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 1
        color: Theme.divider
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 42

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 14
                anchors.rightMargin: 12

                Text {
                    text: "Pages"
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeBody
                    font.weight: Font.DemiBold
                }
                Item { Layout.fillWidth: true }
                Rectangle {
                    height: 19
                    width: countText.implicitWidth + 14
                    radius: 9
                    color: Theme.hover
                    Text {
                        id: countText
                        anchors.centerIn: parent
                        text: bridge.pageCount
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeCaption
                        font.weight: Font.Medium
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 10
            Layout.rightMargin: 8
            Layout.bottomMargin: 4
            spacing: 0

            IconButton {
                icon: "plus"
                size: 28
                iconSize: 14
                tooltip: "Insert blank page"
                enabled: bridge.hasDocument
                onClicked: bridge.insertBlankPage(bridge.currentPage)
            }
            IconButton {
                icon: "copy"
                size: 28
                iconSize: 14
                tooltip: "Duplicate page"
                enabled: bridge.hasDocument
                onClicked: bridge.duplicatePage(bridge.currentPage)
            }
            IconButton {
                icon: "rotate-cw"
                size: 28
                iconSize: 14
                tooltip: "Rotate page"
                enabled: bridge.hasDocument
                onClicked: bridge.rotatePage(bridge.currentPage, true)
            }
            Item { Layout.fillWidth: true }
            IconButton {
                icon: "trash"
                size: 28
                iconSize: 13
                tooltip: "Delete page"
                danger: true
                enabled: bridge.hasDocument && bridge.pageCount > 1
                onClicked: bridge.deletePage(bridge.currentPage)
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1
            color: Theme.divider
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            topMargin: 10
            bottomMargin: 16
            spacing: 2
            model: bridge.pageItems
            boundsBehavior: Flickable.StopAtBounds

            Connections {
                target: bridge
                function onPageChanged() {
                    list.positionViewAtIndex(bridge.currentPage, ListView.Contain)
                }
                function onPagesChanged() {
                    list.positionViewAtIndex(bridge.currentPage, ListView.Contain)
                }
            }

            delegate: Item {
                id: pageDelegate
                required property var modelData
                required property int index

                width: list.width
                height: root.rowHeight

                readonly property bool selected: index === bridge.currentPage
                readonly property real frameWidth: 112
                readonly property real frameHeight: 128

                Rectangle {
                    id: frame
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 6
                    width: pageDelegate.frameWidth
                    height: pageDelegate.frameHeight
                    radius: 5
                    color: Theme.page
                    border.width: pageDelegate.selected ? 2 : 1
                    border.color: pageDelegate.selected ? Theme.accent
                                                        : (thumbMouse.containsMouse ? Theme.strokeStrong : Theme.stroke)
                    clip: true

                    Image {
                        anchors.fill: parent
                        anchors.margins: 3
                        source: "image://pdftools/page/" + bridge.revision + "/" + pageDelegate.index + "/0.3/2"
                        fillMode: Image.PreserveAspectFit
                        asynchronous: true
                        smooth: true
                        cache: true
                    }
                }

                Rectangle {
                    anchors.horizontalCenter: frame.horizontalCenter
                    anchors.top: frame.bottom
                    anchors.topMargin: 7
                    height: 19
                    width: numberText.implicitWidth + 14
                    radius: 9
                    color: pageDelegate.selected ? Theme.accentSoftStrong : Theme.hover
                    Text {
                        id: numberText
                        anchors.centerIn: parent
                        text: pageDelegate.modelData.number
                        color: pageDelegate.selected ? Theme.accent : Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeCaption
                        font.weight: Font.DemiBold
                    }
                }

                MouseArea {
                    id: thumbMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: root.dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
                    property real pressY: 0

                    onPressed: (mouse) => {
                        pressY = mapToItem(root, mouse.x, mouse.y).y
                    }
                    onPositionChanged: (mouse) => {
                        if (!pressed)
                            return
                        var p = mapToItem(root, mouse.x, mouse.y)
                        if (!root.dragging && Math.abs(p.y - pressY) > 7) {
                            root.beginDrag(index, p.y)
                        } else if (root.dragging) {
                            root.updateDrag(p.y)
                        }
                    }
                    onReleased: {
                        if (root.dragging)
                            root.endDrag()
                        else
                            bridge.setCurrentPage(index)
                    }
                    onCanceled: if (root.dragging) root.endDrag()
                }
            }
        }
    }

    // Insertion indicator
    Rectangle {
        visible: root.dragging
        x: 8
        width: root.width - 16
        height: 3
        radius: 2
        color: Theme.accent
        y: list.y + root.dragTarget * root.rowHeight - list.contentY - 1
    }

    // Floating ghost
    Rectangle {
        visible: root.dragging && root.dragIndex >= 0
        x: (root.width - 100) / 2
        width: 100
        height: 118
        y: root.dragPos - 60
        radius: 6
        color: Theme.page
        border.width: 2
        border.color: Theme.accent
        opacity: 0.94
        z: 100

        Image {
            anchors.fill: parent
            anchors.margins: 3
            source: "image://pdftools/page/" + bridge.revision + "/" + root.dragIndex + "/0.3/2"
            fillMode: Image.PreserveAspectFit
        }
    }
}
