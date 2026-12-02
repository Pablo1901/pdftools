import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! The page surface: rendering, panning, zooming and every editing gesture. */
Item {
    id: root
    objectName: "pageCanvas"
    clip: true

    property real pageW: bridge.hasDocument ? bridge.pageWidth : 0
    property real pageH: bridge.hasDocument ? bridge.pageHeight : 0
    property int page: bridge.currentPage
    readonly property real zoom: bridge.zoom
    property string fitMode: "width"
    property var strokes: []
    property bool drawing: false
    property real startX: 0
    property real startY: 0
    property real currentX: 0
    property real currentY: 0
    property bool marquee: false
    property point hoverPoint: Qt.point(0, 0)
    property bool hovering: false
    property bool selectingText: false
    property real lastSelectX: 0
    property real lastSelectY: 0
    property bool erasing: false
    property var erasePoints: []

    readonly property string pageSource: "image://pdftools/page/" + bridge.revision + "/"
                                         + root.page + "/" + root.zoom.toFixed(3) + "/2"
    readonly property string imageState: pageImage.status === Image.Ready ? "ready"
                                        : (pageImage.status === Image.Error ? "error"
                                        : (pageImage.status === Image.Loading ? "loading" : "null"))

    readonly property color canvasTop: Theme.canvas
    readonly property color canvasBottom: Theme.canvasEdge

    function selectionFor() {
        var items = bridge.pageAnnotations
        for (var i = 0; i < items.length; i++) {
            if (items[i].xref === ToolState.selectedXref)
                return items[i]
        }
        return { "x": 0, "y": 0, "width": 0, "height": 0, "xref": -1, "kind": "", "label": "", "content": "" }
    }

    readonly property var selection: selectionFor()

    function fitWidth() {
        if (root.pageW <= 0 || flick.width <= 0)
            return
        root.fitMode = "width"
        var available = Math.max(120, flick.width - 96)
        bridge.setZoom(Math.max(0.25, Math.min(2.5, available / root.pageW)))
    }

    function fitPage() {
        if (root.pageW <= 0 || root.pageH <= 0 || flick.width <= 0)
            return
        root.fitMode = "page"
        var zx = Math.max(120, flick.width - 96) / root.pageW
        var zy = Math.max(120, flick.height - 96) / root.pageH
        bridge.setZoom(Math.max(0.2, Math.min(2.5, Math.min(zx, zy))))
    }

    function zoomBy(delta) {
        root.fitMode = "none"
        bridge.setZoom(Math.round((root.zoom + delta) * 100) / 100)
    }

    function revealPage() {
        pageArea.opacity = 0.35
        pageArea.scale = 0.994
        pageReveal.restart()
    }

    function findAnnotation(px, py) {
        var items = bridge.pageAnnotations
        for (var i = items.length - 1; i >= 0; i--) {
            var a = items[i]
            if (px >= a.x && px <= a.x + a.width && py >= a.y && py <= a.y + a.height)
                return a
        }
        return null
    }

    function selectAt(px, py) {
        var hit = root.findAnnotation(px, py)
        if (hit) {
            ToolState.selectedXref = hit.xref
            ToolState.selectedKind = hit.kind
            ToolState.selectedLabel = hit.content !== "" ? hit.content : hit.kind
        } else {
            ToolState.selectedXref = -1
            ToolState.selectedKind = ""
            ToolState.selectedLabel = ""
        }
    }

    function commitInk() {
        if (root.strokes.length === 0) {
            root.drawing = false
            return
        }
        var payload = JSON.stringify(root.strokes)
        root.strokes = []
        root.drawing = false
        bridge.addInk(root.page, payload, Theme.hex(ToolState.inkColor), ToolState.inkWidth)
    }

    function placeSignature(px, py) {
        if (!ToolState.signatureReady) {
            root.signatureNeeded()
            return
        }
        var placed = false
        if (ToolState.signatureMode === "typed") {
            placed = bridge.placeTypedSignature(root.page, ToolState.signatureText,
                                                Theme.hex(ToolState.inkColor), px, py, ToolState.signatureWidth)
        } else if (ToolState.signatureMode === "image") {
            placed = bridge.placeImageSignature(root.page, ToolState.signatureImage, px, py, ToolState.signatureWidth)
        } else {
            placed = bridge.placeInkSignature(root.page, JSON.stringify(ToolState.signatureStrokes),
                                              420, 160, Theme.hex(ToolState.inkColor),
                                              px, py, ToolState.signatureWidth, ToolState.signatureFlatten)
        }
        if (placed) {
            root.hovering = false
            ToolState.activate("select")
        }
    }

    signal signatureNeeded()

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: root.canvasTop }
            GradientStop { position: 1.0; color: root.canvasBottom }
        }
    }

    Flickable {
        id: flick
        anchors.fill: parent
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: ToolState.tool === "select"
        contentWidth: Math.max(width, root.pageW * root.zoom + 100)
        contentHeight: Math.max(height, root.pageH * root.zoom + 100)
        flickableDirection: Flickable.AutoFlickIfNeeded

        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        ScrollBar.horizontal: ScrollBar { policy: ScrollBar.AsNeeded }

        onWidthChanged: {
            if (root.pageW <= 0)
                return
            if (root.fitMode === "width")
                Qt.callLater(root.fitWidth)
            else if (root.fitMode === "page")
                Qt.callLater(root.fitPage)
        }
        onHeightChanged: {
            if (root.pageW > 0 && root.fitMode === "page")
                Qt.callLater(root.fitPage)
        }

        Item {
            id: pageArea
            objectName: "pageArea"
            x: Math.max(50, (flick.contentWidth - width) / 2)
            y: Math.max(50, (flick.contentHeight - height) / 2)
            width: Math.max(1, root.pageW * root.zoom)
            height: Math.max(1, root.pageH * root.zoom)
            transformOrigin: Item.Center
            opacity: 1
            scale: 1

            ParallelAnimation {
                id: pageReveal
                NumberAnimation { target: pageArea; property: "opacity"; to: 1; duration: Theme.durationPage; easing.type: Easing.OutCubic }
                NumberAnimation { target: pageArea; property: "scale"; to: 1; duration: Theme.durationPage + 30; easing.type: Easing.OutCubic }
            }

            // Layered, soft page shadow.
            Rectangle {
                x: 4
                y: 8
                width: parent.width
                height: parent.height
                radius: 3
                color: Theme.dark ? "#66000000" : "#1A0B1B33"
            }
            Rectangle {
                x: -10
                y: -10
                width: parent.width + 20
                height: parent.height + 20
                radius: 6
                color: Theme.dark ? "#33000000" : "#0A0B1B33"
            }

            Rectangle {
                anchors.fill: parent
                color: Theme.page
                border.width: 1
                border.color: Theme.dark ? "#33FFFFFF" : "#1F000000"
            }

            Image {
                id: pageImage
                objectName: "pageImage"
                anchors.fill: parent
                source: root.pageSource
                fillMode: Image.Stretch
                // The provider renders a page in ~50 ms; loading it synchronously
                // avoids a Qt async-loader stall where the first page can stay
                // on the "Rendering page..." pill until the source changes.
                asynchronous: false
                smooth: true
                cache: true
            }

            // Cursor text selection, one soft band per selected line.
            Repeater {
                model: bridge.textSelectionRects

                delegate: Rectangle {
                    required property var modelData
                    x: modelData.x * root.zoom
                    y: modelData.y * root.zoom
                    width: modelData.width * root.zoom
                    height: modelData.height * root.zoom
                    color: Theme.alpha(Theme.accent, 0.26)
                    border.width: 1
                    border.color: Theme.alpha(Theme.accent, 0.55)
                }
            }

            Rectangle {
                visible: pageImage.status !== Image.Ready && pageImage.status !== Image.Error
                anchors.centerIn: parent
                width: loadingRow.implicitWidth + 28
                height: 34
                radius: 17
                color: Theme.dialog
                border.width: 1
                border.color: Theme.stroke

                Row {
                    id: loadingRow
                    anchors.centerIn: parent
                    spacing: 8
                    Icon { name: "file"; size: 13; color: Theme.textTertiary; anchors.verticalCenter: parent.verticalCenter }
                    Text {
                        text: "Rendering page…"
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }

            // Live ink preview
            Canvas {
                id: inkCanvas
                anchors.fill: parent
                visible: root.strokes.length > 0
                opacity: 0.95

                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.strokeStyle = Theme.hex(ToolState.inkColor)
                    ctx.lineWidth = Math.max(1, ToolState.inkWidth * root.zoom)
                    ctx.lineCap = "round"
                    ctx.lineJoin = "round"
                    for (var i = 0; i < root.strokes.length; i++) {
                        var stroke = root.strokes[i]
                        if (!stroke || stroke.length < 2)
                            continue
                        ctx.beginPath()
                        ctx.moveTo(stroke[0][0] * root.zoom, stroke[0][1] * root.zoom)
                        for (var j = 1; j < stroke.length; j++)
                            ctx.lineTo(stroke[j][0] * root.zoom, stroke[j][1] * root.zoom)
                        ctx.stroke()
                    }
                }
            }

            Connections {
                target: root
                function onStrokesChanged() { inkCanvas.requestPaint() }
            }

            // Selection / marquee / signature ghost
            Rectangle {
                visible: root.marquee
                x: Math.min(root.startX, root.currentX) * root.zoom
                y: Math.min(root.startY, root.currentY) * root.zoom
                width: Math.abs(root.currentX - root.startX) * root.zoom
                height: Math.abs(root.currentY - root.startY) * root.zoom
                color: ToolState.tool === "redact" ? "#CC111111"
                                                   : (ToolState.tool === "text" ? Theme.accentSoft : Theme.alpha(Theme.accent, 0.10))
                border.width: 1
                border.color: ToolState.tool === "redact" ? "#111111" : Theme.accent
            }

            Rectangle {
                visible: ToolState.selectedXref >= 0 && root.selection.xref >= 0
                x: root.selection.x * root.zoom - 1
                y: root.selection.y * root.zoom - 1
                width: root.selection.width * root.zoom + 2
                height: root.selection.height * root.zoom + 2
                color: "transparent"
                border.width: 1.5
                border.color: Theme.accent
            }

            Rectangle {
                id: eraserRing
                visible: ToolState.tool === "eraser" && root.hovering
                width: Math.max(10, ToolState.eraserRadius * 2 * root.zoom)
                height: width
                radius: width / 2
                x: root.hoverPoint.x - width / 2
                y: root.hoverPoint.y - height / 2
                color: Theme.alpha(Theme.danger, 0.10)
                border.width: 1.5
                border.color: Theme.alpha(Theme.danger, 0.85)
                z: 16
            }

            Rectangle {
                id: signatureGhost
                visible: ToolState.tool === "sign" && ToolState.signatureReady && root.hovering
                x: Math.max(0, Math.min(root.hoverPoint.x, pageArea.width - signatureGhost.width))
                y: Math.max(0, Math.min(root.hoverPoint.y, pageArea.height - signatureGhost.height))
                width: Math.min(ToolState.signatureWidth * root.zoom, pageArea.width)
                height: width * 0.32
                radius: 2
                color: Theme.alpha(Theme.accent, 0.07)
                border.width: 1
                border.color: Theme.accent
                opacity: 0.85
            }

            MouseArea {
                id: canvasMouse
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton
                hoverEnabled: true
                cursorShape: ToolState.tool === "text" || ToolState.tool === "select-text" ? Qt.IBeamCursor
                                                       : (ToolState.tool === "select" ? Qt.ArrowCursor : Qt.CrossCursor)

                onEntered: root.hovering = true
                onExited: root.hovering = false

                onPositionChanged: (mouse) => {
                    root.hoverPoint = Qt.point(mouse.x, mouse.y)
                    if (!pressed)
                        return
                    var px = Math.max(0, Math.min(root.pageW, mouse.x / root.zoom))
                    var py = Math.max(0, Math.min(root.pageH, mouse.y / root.zoom))
                    if (ToolState.tool === "select-text" && root.selectingText) {
                        if (Math.abs(px - root.lastSelectX) + Math.abs(py - root.lastSelectY) > 0.6) {
                            root.lastSelectX = px
                            root.lastSelectY = py
                            bridge.selectText(root.page, root.startX, root.startY, px, py)
                        }
                    } else if (ToolState.tool === "eraser" && root.erasing) {
                        var last = root.erasePoints.length > 0 ? root.erasePoints[root.erasePoints.length - 1] : null
                        if (!last || Math.abs(px - last[0]) + Math.abs(py - last[1]) > 2.5) {
                            root.erasePoints.push([px, py])
                            root.erasePoints = root.erasePoints.slice()
                        }
                    } else if (ToolState.tool === "pen" && root.drawing) {
                        var stroke = root.strokes[root.strokes.length - 1]
                        stroke.push([px, py])
                        root.strokes = root.strokes.slice()
                    } else if (root.marquee) {
                        root.currentX = px
                        root.currentY = py
                    }
                }

                onPressed: (mouse) => {
                    var px = Math.max(0, Math.min(root.pageW, mouse.x / root.zoom))
                    var py = Math.max(0, Math.min(root.pageH, mouse.y / root.zoom))
                    root.startX = px
                    root.startY = py
                    root.currentX = px
                    root.currentY = py
                    root.hoverPoint = Qt.point(mouse.x, mouse.y)

                    var tool = ToolState.tool
                    if (tool === "select-text") {
                        root.selectingText = true
                        root.lastSelectX = px
                        root.lastSelectY = py
                        ToolState.selectedXref = -1
                        bridge.selectText(root.page, px, py, px, py)
                    } else if (tool === "eraser") {
                        if (bridge.hasTextSelection)
                            bridge.clearTextSelection()
                        root.erasing = true
                        root.erasePoints = [[px, py]]
                    } else if (tool === "select") {
                        if (bridge.hasTextSelection)
                            bridge.clearTextSelection()
                        root.selectAt(px, py)
                    } else if (tool === "pen") {
                        if (bridge.hasTextSelection)
                            bridge.clearTextSelection()
                        root.drawing = true
                        root.strokes = [[[px, py]]]
                    } else if (tool === "note") {
                        noteDialog.ask(root.page, px, py, 0, 0)
                    } else if (tool === "image") {
                        root.imagePoint = Qt.point(px, py)
                        imagePicker.open()
                    } else if (tool === "sign") {
                        root.placeSignature(px, py)
                    } else {
                        if (bridge.hasTextSelection)
                            bridge.clearTextSelection()
                        root.marquee = true
                    }
                }

                onReleased: (mouse) => {
                    var tool = ToolState.tool
                    if (tool === "select-text") {
                        var tx = Math.max(0, Math.min(root.pageW, mouse.x / root.zoom))
                        var ty = Math.max(0, Math.min(root.pageH, mouse.y / root.zoom))
                        bridge.selectText(root.page, root.startX, root.startY, tx, ty)
                        root.selectingText = false
                        return
                    }
                    if (tool === "eraser") {
                        var path = root.erasePoints
                        root.erasing = false
                        root.erasePoints = []
                        if (path.length > 0)
                            bridge.eraseInk(root.page, JSON.stringify(path), ToolState.eraserRadius)
                        return
                    }
                    if (tool === "pen") {
                        root.commitInk()
                        return
                    }
                    if (tool === "select" || !root.marquee)
                        return

                    root.marquee = false
                    var x = Math.min(root.startX, root.currentX)
                    var y = Math.min(root.startY, root.currentY)
                    var w = Math.abs(root.currentX - root.startX)
                    var h = Math.abs(root.currentY - root.startY)

                    if (tool === "text") {
                        if (w < 16 || h < 12) {
                            x = root.startX
                            y = root.startY
                            w = Math.min(240, Math.max(80, root.pageW - x - 18))
                            h = 62
                        }
                        textDialog.ask(root.page, x, y, w, h)
                    } else if (tool === "redact") {
                        if (w > 3 && h > 3)
                            bridge.markRedaction(root.page, x, y, w, h)
                    } else if (tool === "highlight" || tool === "underline" || tool === "strikeout") {
                        if (w > 2 || h > 2)
                            bridge.markText(root.page, root.startX, root.startY,
                                            root.currentX, root.currentY,
                                            ToolState.markupKind(), Theme.hex(ToolState.markupColor))
                    } else if (tool === "shape") {
                        if (w > 2 || h > 2) {
                            var fx = root.startX
                            var fy = root.startY
                            var tx = root.currentX
                            var ty = root.currentY
                            bridge.addShape(
                                root.page, ToolState.shapeKind,
                                x, y, Math.max(2, w), Math.max(2, h),
                                Theme.hex(ToolState.shapeColor),
                                ToolState.shapeFill ? Theme.hexA(Theme.alpha(ToolState.shapeColor, 0.18)) : "",
                                ToolState.shapeWidth,
                                fx, fy, tx, ty
                            )
                        }
                    }
                }
            }

            // Quick delete chip for the selected annotation
            Rectangle {
                visible: ToolState.selectedXref >= 0 && root.selection.xref >= 0
                x: Math.min(pageArea.width - 30, root.selection.x * root.zoom + root.selection.width * root.zoom - 28)
                y: Math.max(-34, root.selection.y * root.zoom - 34)
                width: 28
                height: 28
                radius: 14
                color: Theme.dialog
                border.width: 1
                border.color: Theme.strokeStrong
                z: 20

                IconButton {
                    anchors.centerIn: parent
                    icon: "trash"
                    size: 24
                    iconSize: 13
                    danger: true
                    showBackground: false
                    tooltip: "Delete annotation"
                    onClicked: bridge.removeAnnotation(root.page, root.selection.xref)
                }
            }
        }
    }

    // Cursor selection actions, floating over the canvas.
    Rectangle {
        id: selectionBar
        objectName: "selectionBar"
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: 14
        height: 40
        width: selectionRow.implicitWidth + 18
        radius: 20
        color: Theme.dialog
        border.width: 1
        border.color: Theme.strokeStrong
        z: 32
        visible: opacity > 0.01
        opacity: bridge.hasTextSelection && bridge.hasDocument ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duration; easing.type: Easing.OutCubic } }

        RowLayout {
            id: selectionRow
            anchors.centerIn: parent
            spacing: 5

            Rectangle {
                width: 16
                height: 16
                radius: 8
                color: ToolState.markupColor
                border.width: 1
                border.color: Theme.dark ? "#66FFFFFF" : "#33000000"
            }
            Text {
                text: "Text selected"
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
            }
            AppButton {
                small: true
                text: "Highlight"
                icon: "highlight"
                primary: true
                onClicked: bridge.highlightTextSelection(Theme.hex(ToolState.markupColor), "highlight")
            }
            IconButton {
                icon: "copy"
                size: 28
                iconSize: 14
                tooltip: "Copy text (Ctrl+C)"
                onClicked: bridge.copyTextSelection()
            }
            IconButton {
                icon: "close"
                size: 28
                iconSize: 13
                tooltip: "Clear selection"
                showBackground: false
                onClicked: bridge.clearTextSelection()
            }
        }
    }

    // Tool hint pill
    Rectangle {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: 16
        height: 34
        width: hintRow.implicitWidth + 24
        radius: 17
        color: Theme.dialog
        border.width: 1
        border.color: Theme.stroke
        visible: opacity > 0.01
        opacity: ToolState.tool !== "select" && bridge.hasDocument && !bridge.hasTextSelection ? 0.96 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duration; easing.type: Easing.OutCubic } }

        Row {
            id: hintRow
            anchors.centerIn: parent
            spacing: 7
            Icon {
                name: ToolState.tool === "pen" ? "pen"
                      : ToolState.tool === "select-text" ? "select-text"
                      : ToolState.tool === "eraser" ? "eraser"
                      : ToolState.tool === "text" ? "text"
                      : ToolState.tool === "highlight" ? "highlight"
                      : ToolState.tool === "shape" ? "square"
                      : ToolState.tool === "note" ? "note"
                      : ToolState.tool === "image" ? "image"
                      : ToolState.tool === "sign" ? "signature"
                      : ToolState.tool === "redact" ? "redact" : "cursor"
                size: 14
                color: Theme.accent
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: ToolState.toolHint()
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    // Page navigation
    Rectangle {
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottomMargin: 18
        width: 158
        height: 40
        radius: 20
        color: Theme.dialog
        border.width: 1
        border.color: Theme.strokeStrong
        z: 30

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 5
            anchors.rightMargin: 5
            spacing: 0

            IconButton {
                icon: "chevron-left"
                size: 30
                iconSize: 15
                tooltip: "Previous page"
                enabled: bridge.currentPage > 0
                onClicked: bridge.previousPage()
            }
            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: (bridge.currentPage + 1) + "  /  " + bridge.pageCount
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                font.weight: Font.DemiBold
            }
            IconButton {
                icon: "chevron-right"
                size: 30
                iconSize: 15
                tooltip: "Next page"
                enabled: bridge.currentPage < bridge.pageCount - 1
                onClicked: bridge.nextPage()
            }
        }
    }

    // Zoom controls
    Rectangle {
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.bottomMargin: 18
        anchors.rightMargin: 18
        width: 236
        height: 40
        radius: 20
        color: Theme.dialog
        border.width: 1
        border.color: Theme.strokeStrong
        z: 30

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 5
            anchors.rightMargin: 5
            spacing: 0

            IconButton {
                icon: "zoom-out"
                size: 30
                iconSize: 15
                tooltip: "Zoom out"
                onClicked: root.zoomBy(-0.1)
            }
            Text {
                Layout.preferredWidth: 46
                horizontalAlignment: Text.AlignHCenter
                text: Math.round(root.zoom * 100) + "%"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                font.weight: Font.DemiBold
            }
            IconButton {
                icon: "zoom-in"
                size: 30
                iconSize: 15
                tooltip: "Zoom in"
                onClicked: root.zoomBy(0.1)
            }
            Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 18; color: Theme.divider }
            IconButton {
                icon: "fit-width"
                size: 30
                iconSize: 14
                checked: root.fitMode === "width"
                tooltip: "Fit width"
                onClicked: root.fitWidth()
            }
            IconButton {
                icon: "fit-page"
                size: 30
                iconSize: 14
                checked: root.fitMode === "page"
                tooltip: "Fit page"
                onClicked: root.fitPage()
            }
        }
    }

    property point imagePoint: Qt.point(0, 0)

    TextDialog {
        id: textDialog
        objectName: "textDialog"
    }

    TextDialog {
        id: noteDialog
        objectName: "noteDialog"
        mode: "note"
    }

    FileDialog {
        id: imagePicker
        title: "Choose an image"
        fileMode: FileDialog.OpenFile
        nameFilters: ["Images (*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff)"]
        onAccepted: {
            bridge.addImageAt(root.page, "" + selectedFile, root.imagePoint.x, root.imagePoint.y, ToolState.imageWidth)
        }
    }

    Connections {
        target: bridge
        function onDocumentChanged() {
            root.fitMode = "width"
            flick.contentX = 0
            flick.contentY = 0
            root.selectingText = false
            root.erasing = false
            root.erasePoints = []
            Qt.callLater(root.fitWidth)
            root.revealPage()
        }
        function onPageChanged() {
            flick.contentX = 0
            flick.contentY = 0
            root.hovering = false
            root.selectingText = false
            root.erasing = false
            root.erasePoints = []
            root.revealPage()
        }
    }

    onPageWChanged: if (root.fitMode === "width" && root.pageW > 0) Qt.callLater(root.fitWidth)
    onPageHChanged: if (root.fitMode === "page" && root.pageH > 0) Qt.callLater(root.fitPage)
}
