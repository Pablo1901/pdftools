import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import "theme"
import "components"
import "views"

ApplicationWindow {
    id: root

    visible: true
    width: 1400
    height: 900
    minimumWidth: 1120
    minimumHeight: 720
    // On Windows the window keeps its real frame — resize borders, shadow,
    // Aero snap and native window animations — and the app draws its Fluent
    // title row inside the caption band. CustomizeWindowHint keeps Qt from
    // painting its own caption over that row; the transparent, input-less
    // title-bar window Qt adds for the expanded client area stays empty.
    // Elsewhere the window stays frameless and the shell rounds itself.
    readonly property bool nativeFrame: Qt.platform.os === "windows"
    flags: Qt.Window
           | (root.nativeFrame
              ? (Qt.ExpandedClientAreaHint | Qt.NoTitleBarBackgroundHint | Qt.CustomizeWindowHint)
              : Qt.FramelessWindowHint)
    color: "transparent"
    // An expanded client area insets the content below the caption band; the
    // custom title bar is the caption band here.
    topPadding: 0
    title: (bridge.hasDocument ? bridge.docTitle + " — " : "") + "PDF Tools"

    property string mode: "home"
    property bool allowClose: false
    property string confirmContext: "document"
    property var pendingAction: null

    // Window chrome state. Maximise and full screen animate the window
    // geometry itself so the restore bounds stay in step with the title bar.
    property bool windowMaximized: false
    property bool windowFullScreen: false
    property rect restoreGeometry: Qt.rect(0, 0, 1400, 900)
    property rect preFullScreenGeometry: Qt.rect(0, 0, 1400, 900)
    property bool closingAnimated: false

    // Files dragged over the window.
    property bool dropActive: false

    // Runs a destructive document transition only after the user confirms
    // discarding unsaved edits. Used by open, new, recent files and combine.
    function guardUnsaved(action) {
        if (bridge.hasDocument && bridge.dirty) {
            root.pendingAction = action
            root.confirmContext = "pending"
            confirmClose.title = "Discard unsaved changes?"
            confirmClose.description = "“" + bridge.docTitle + "” has changes that have not been saved. Continue and discard them?"
            confirmClose.primaryText = "Discard and continue"
            confirmClose.open()
            return
        }
        action()
    }

    Component.onCompleted: {
        Theme.fontFamily = AppEnv.fontFamily
        Theme.dark = bridge.darkMode
    }

    function requestCloseDocument() {
        if (!bridge.hasDocument)
            return
        if (bridge.dirty) {
            root.confirmContext = "document"
            confirmClose.title = "Discard unsaved changes?"
            confirmClose.description = "“" + bridge.docTitle + "” has changes that have not been saved yet."
            confirmClose.primaryText = "Discard and close"
            confirmClose.open()
        } else {
            bridge.closeDocument()
            root.mode = "home"
        }
    }

    function handleDrop(droppedFiles) {
        root.dropActive = false
        if (!droppedFiles || !droppedFiles.length)
            return

        // DropArea hands us file:/// URLs; normalize before comparing one with
        // the open document's local path (otherwise it is added twice).
        var files = []
        for (var index = 0; index < droppedFiles.length; index++) {
            var path = bridge.localPath("" + droppedFiles[index])
            if (path !== "")
                files.push(path)
        }
        if (!files.length)
            return

        // A single PDF, Word or text document with no open document: open it.
        // Recognized legacy formats also take this path so they can explain
        // that LibreOffice is required instead of silently falling into Combine.
        if (!bridge.hasDocument && files.length === 1
                && (bridge.canOpenDocument(files[0]) || bridge.isOpenableDocument(files[0]))) {
            bridge.openDocument(files[0])
            return
        }

        var skippedOpenDocument = false
        var openPath = bridge.docPath !== "" ? bridge.localPath(bridge.docPath) : ""
        if (bridge.hasDocument && openPath !== "" && bridge.combineCount === 0) {
            if (bridge.dirty) {
                skippedOpenDocument = true
            } else if (files.indexOf(openPath) === -1) {
                bridge.combineAddFiles([openPath])
            }
        }

        var added = bridge.combineAddFiles(files)
        if (added > 0) {
            root.mode = "combine"
            bridge.showToast("Ready to combine",
                             added + (added === 1 ? " file was" : " files were")
                             + " added. Choose a name, then merge.",
                             "success")
            if (skippedOpenDocument) {
                bridge.showToast("Open document not included",
                                 "Save it first if you want it in the combined PDF.",
                                 "info")
            }
        }
    }

    // ---------------------------------------------------------- window motion
    function screenRect(full) {
        // QML's Window.screen has no geometry object; ask the host for the real
        // QScreen geometry/work area, including the work-area origin used by a
        // top or left Windows taskbar.
        if (AppEnv && AppEnv.screenRect) {
            var hostArea = AppEnv.screenRect(root.x, root.y, full)
            if (hostArea && hostArea.width > 0 && hostArea.height > 0)
                return Qt.rect(hostArea.x, hostArea.y, hostArea.width, hostArea.height)
        }
        var target = root.screen
        if (!target)
            return Qt.rect(root.x, root.y, root.width, root.height)
        var areaWidth = full ? target.width : target.desktopAvailableWidth
        var areaHeight = full ? target.height : target.desktopAvailableHeight
        if (areaWidth <= 0 || areaHeight <= 0) {
            areaWidth = target.width
            areaHeight = target.height
        }
        return Qt.rect(target.virtualX, target.virtualY, areaWidth, areaHeight)
    }

    function animateWindowTo(target, done) {
        windowMotion.stop()
        xMotion.from = root.x
        xMotion.to = target.x
        yMotion.from = root.y
        yMotion.to = target.y
        widthMotion.from = root.width
        widthMotion.to = Math.max(root.minimumWidth, target.width)
        heightMotion.from = root.height
        heightMotion.to = Math.max(root.minimumHeight, target.height)
        windowMotion.finish = done || null
        windowMotion.start()
    }

    function toggleMaximizeAnimated() {
        if (root.windowFullScreen) {
            root.toggleFullScreen()
            return
        }
        if (root.windowMaximized) {
            var target = root.restoreGeometry
            root.windowMaximized = false
            root.animateWindowTo(target)
        } else {
            root.restoreGeometry = Qt.rect(root.x, root.y, root.width, root.height)
            root.windowMaximized = true
            root.animateWindowTo(root.screenRect(false))
        }
    }

    function toggleFullScreen() {
        windowMotion.stop()
        if (root.windowFullScreen) {
            root.windowFullScreen = false
            root.animateWindowTo(root.preFullScreenGeometry)
        } else {
            root.preFullScreenGeometry = Qt.rect(root.x, root.y, root.width, root.height)
            root.windowFullScreen = true
            root.animateWindowTo(root.screenRect(true))
        }
    }

    function prepareWindowDrag(pointerX) {
        if (!root.windowMaximized || root.windowFullScreen)
            return
        windowMotion.stop()
        root.windowMaximized = false
        var target = root.restoreGeometry
        var area = root.screenRect(false)
        // Keep the cursor at the same relative spot on the title bar instead of
        // teleporting the restored window to its old top-left corner.
        pointerX = Number(pointerX)
        if (!isFinite(pointerX))
            pointerX = root.width / 2
        var ratio = root.width > 0 ? Math.max(0, Math.min(1, pointerX / root.width)) : 0.5
        var pointerScreenX = root.x + (pointerX || 0)
        root.width = target.width
        root.height = target.height
        root.x = Math.round(Math.max(area.x, Math.min(pointerScreenX - target.width * ratio,
                                                       area.x + area.width - target.width)))
        // Keep the current top edge: the pointer is inside the title bar, so
        // moving to the old restore y would drop it below the restored window.
        root.y = Math.round(Math.max(area.y, Math.min(root.y, area.y + area.height - target.height)))
    }

    function animateMinimize() {
        if (root.visibility === Window.Minimized || minimizeMotion.running)
            return
        restoreMotion.stop()
        minimizeMotion.start()
    }

    function animateClose() {
        if (root.closingAnimated)
            return
        if (bridge.hasDocument && bridge.dirty) {
            root.close()
            return
        }
        root.closingAnimated = true
        closeMotion.start()
    }

    ParallelAnimation {
        id: windowMotion
        property var finish: null
        onFinished: {
            var callback = finish
            finish = null
            if (callback)
                callback()
        }
        NumberAnimation { id: xMotion; target: root; property: "x"; duration: Theme.durationWindow; easing.type: Easing.OutCubic }
        NumberAnimation { id: yMotion; target: root; property: "y"; duration: Theme.durationWindow; easing.type: Easing.OutCubic }
        NumberAnimation { id: widthMotion; target: root; property: "width"; duration: Theme.durationWindow; easing.type: Easing.OutCubic }
        NumberAnimation { id: heightMotion; target: root; property: "height"; duration: Theme.durationWindow; easing.type: Easing.OutCubic }
    }

    ParallelAnimation {
        id: minimizeMotion
        NumberAnimation { target: shell; property: "opacity"; to: 0; duration: 130; easing.type: Easing.InCubic }
        NumberAnimation { target: shell; property: "scale"; to: 0.965; duration: 150; easing.type: Easing.InCubic }
        onFinished: {
            root.showMinimized()
            shell.opacity = 1
            shell.scale = 1
        }
    }

    ParallelAnimation {
        id: restoreMotion
        NumberAnimation { target: shell; property: "opacity"; from: 0.55; to: 1; duration: 170; easing.type: Easing.OutCubic }
        NumberAnimation { target: shell; property: "scale"; from: 0.985; to: 1; duration: 190; easing.type: Easing.OutCubic }
    }

    ParallelAnimation {
        id: closeMotion
        NumberAnimation { target: shell; property: "opacity"; to: 0; duration: 120; easing.type: Easing.InCubic }
        NumberAnimation { target: shell; property: "scale"; to: 0.985; duration: 140; easing.type: Easing.InCubic }
        onFinished: {
            root.allowClose = true
            root.close()
        }
    }

    onVisibilityChanged: {
        if (root.visibility === Window.Minimized || !root.visible || minimizeMotion.running)
            return
        shell.opacity = 0.55
        shell.scale = 0.985
        restoreMotion.restart()
    }

    onClosing: (close) => {
        if (root.allowClose || !bridge.hasDocument || !bridge.dirty) {
            close.accepted = true
            return
        }
        close.accepted = false
        root.confirmContext = "quit"
        confirmClose.title = "Discard unsaved changes?"
        confirmClose.description = "“" + bridge.docTitle + "” has changes that have not been saved. Closing now discards them."
        confirmClose.primaryText = "Discard and quit"
        confirmClose.open()
    }

    // ------------------------------------------------------------- shortcuts
    Shortcut { sequence: "Ctrl+O"; onActivated: openDialog.open() }
    Shortcut { sequence: "Ctrl+S"; onActivated: { if (root.mode === "editor" && bridge.hasDocument) { if (bridge.docPath === "") saveAsDialog.open(); else bridge.saveDocument() } } }
    Shortcut { sequence: "Ctrl+Shift+S"; onActivated: if (root.mode === "editor" && bridge.hasDocument) saveAsDialog.open() }
    Shortcut { sequence: "Ctrl+Z"; onActivated: if (root.mode === "editor" && bridge.canUndo) bridge.undo() }
    Shortcut { sequence: "Ctrl+Y"; onActivated: if (root.mode === "editor" && bridge.canRedo) bridge.redo() }
    Shortcut { sequence: "Ctrl+Shift+Z"; onActivated: if (root.mode === "editor" && bridge.canRedo) bridge.redo() }
    Shortcut { sequence: "Ctrl+F"; onActivated: if (root.mode === "editor") commandBar.focusSearch() }
    Shortcut { sequence: "Ctrl+P"; onActivated: if (root.mode === "editor" && bridge.hasDocument) printDialog.open() }
    Shortcut { sequence: "Ctrl+C"; enabled: bridge.hasTextSelection; onActivated: bridge.copyTextSelection() }
    Shortcut { sequence: "F11"; onActivated: root.toggleFullScreen() }
    Shortcut { sequence: "Escape"; enabled: root.windowFullScreen; onActivated: root.toggleFullScreen() }
    Shortcut {
        sequence: "Delete"
        onActivated: {
            var focus = root.activeFocusItem
            if (focus && focus.cursorPosition !== undefined)
                return
            if (root.mode === "editor" && ToolState.selectedXref >= 0)
                bridge.removeAnnotation(bridge.currentPage, ToolState.selectedXref)
            else if (root.mode === "editor" && ToolState.tool === "select-text" && bridge.hasTextSelection)
                bridge.clearTextSelection()
        }
    }
    Shortcut { sequence: "PgDown"; onActivated: if (root.mode === "editor" && bridge.hasDocument) bridge.nextPage() }
    Shortcut { sequence: "PgUp"; onActivated: if (root.mode === "editor" && bridge.hasDocument) bridge.previousPage() }

    // ---------------------------------------------------------------- shell
    Rectangle {
        id: shell
        anchors.fill: parent
        radius: root.nativeFrame ? 0 : 10
        clip: true
        transformOrigin: Item.Center
        opacity: 1
        scale: 1
        color: AppEnv.mica ? "transparent" : Theme.micaBase

        MicaBackdrop {
            anchors.fill: parent
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            TitleBar {
                id: titleBar
                Layout.fillWidth: true
                Layout.preferredHeight: Theme.titleBarHeight
                onDocumentCloseRequested: root.requestCloseDocument()
                onSaveRequested: {
                    if (bridge.docPath === "")
                        saveAsDialog.open()
                    else
                        bridge.saveDocument()
                }
            }

            // The command bar slides out of view when leaving the editor.
            Item {
                id: commandHost
                objectName: "commandHost"
                Layout.fillWidth: true
                Layout.preferredHeight: commandHost.revealHeight
                property real revealHeight: root.mode === "editor" ? Theme.commandBarHeight : 0
                Behavior on revealHeight { NumberAnimation { duration: Theme.durationPanel; easing.type: Easing.OutCubic } }
                visible: revealHeight > 0.01
                clip: true

                CommandBar {
                    id: commandBar
                    objectName: "commandBar"
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    height: Theme.commandBarHeight
                    // Hide at the start of the collapse, while the host still has
                    // its full height. Hiding inside a zero-height clipped parent
                    // leaves stale pixels on some renderers.
                    visible: root.mode === "editor"
                    onOpenRequested: openDialog.open()
                    onNewRequested: root.guardUnsaved(() => newDialog.open())
                    onSaveAsRequested: saveAsDialog.open()
                    onCombineRequested: root.mode = "combine"
                    onSplitRequested: splitDialog.open()
                    onCompressRequested: compressDialog.open()
                    onProtectRequested: protectDialog.open()
                    onExportRequested: exportDialog.open()
                    onPrintRequested: printDialog.open()
                    onSearchRequested: commandBar.focusSearch()
                }
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true
                // Never let a view's scrolling content paint over the title or
                // status bars when the view fades as a layer.
                clip: true

                HomeView {
                    objectName: "homeView"
                    anchors.fill: parent
                    opacity: root.mode === "home" ? 1 : 0
                    visible: opacity > 0.001
                    enabled: root.mode === "home"
                    Behavior on opacity { NumberAnimation { duration: Theme.durationPage; easing.type: Easing.OutCubic } }
                    onOpenRequested: openDialog.open()
                    onNewRequested: root.guardUnsaved(() => newDialog.open())
                    onCombineRequested: root.mode = "combine"
                    onOpenPathRequested: (path) => root.guardUnsaved(() => bridge.openDocument(path))
                }

                EditorView {
                    objectName: "editorView"
                    anchors.fill: parent
                    opacity: root.mode === "editor" && bridge.hasDocument ? 1 : 0
                    visible: opacity > 0.001
                    enabled: root.mode === "editor"
                    Behavior on opacity { NumberAnimation { duration: Theme.durationPage; easing.type: Easing.OutCubic } }
                    onProtectRequested: protectDialog.open()
                }

                CombineView {
                    objectName: "combineView"
                    anchors.fill: parent
                    opacity: root.mode === "combine" ? 1 : 0
                    visible: opacity > 0.001
                    enabled: root.mode === "combine"
                    Behavior on opacity { NumberAnimation { duration: Theme.durationPage; easing.type: Easing.OutCubic } }
                    onBackRequested: root.mode = bridge.hasDocument ? "editor" : "home"
                    onCombineAccepted: (path) => root.guardUnsaved(() => bridge.combineCreate(path))
                }
            }

            StatusBar {
                objectName: "statusBar"
                Layout.fillWidth: true
                Layout.preferredHeight: Theme.statusBarHeight
                onUpdateRequested: updateDialog.startCheck()
            }
        }

        // Rounded outer border. A native frame draws its own border and
        // shadow, so the shell adds none.
        Rectangle {
            anchors.fill: parent
            visible: !root.nativeFrame
            radius: shell.radius
            color: "transparent"
            border.width: 1
            border.color: Theme.strokeStrong
            z: 900
        }

        ToastHost {
            id: toast
            anchors.fill: parent
            anchors.bottomMargin: 90
            z: 700
        }

        // Window resizing. The native frame resizes the window itself; these
        // handles are the fallback for the frameless platforms. A manually
        // maximized or fullscreen window must not be resizable, or its saved
        // restore bounds go stale.
        Item {
            anchors.fill: parent
            z: 948
            visible: !root.nativeFrame && !root.windowMaximized && !root.windowFullScreen

            ResizeHandle { anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 5; edges: Qt.LeftEdge; z: 950 }
            ResizeHandle { anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 5; edges: Qt.RightEdge; shape: Qt.SizeHorCursor; z: 950 }
            ResizeHandle { anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right; height: 5; edges: Qt.TopEdge; shape: Qt.SizeVerCursor; z: 950 }
            ResizeHandle { anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.right: parent.right; height: 5; edges: Qt.BottomEdge; shape: Qt.SizeVerCursor; z: 950 }
            ResizeHandle { anchors.left: parent.left; anchors.top: parent.top; width: 10; height: 10; edges: Qt.LeftEdge | Qt.TopEdge; shape: Qt.SizeFDiagCursor; z: 951 }
            ResizeHandle { anchors.right: parent.right; anchors.top: parent.top; width: 10; height: 10; edges: Qt.RightEdge | Qt.TopEdge; shape: Qt.SizeBDiagCursor; z: 951 }
            ResizeHandle { anchors.left: parent.left; anchors.bottom: parent.bottom; width: 10; height: 10; edges: Qt.LeftEdge | Qt.BottomEdge; shape: Qt.SizeBDiagCursor; z: 951 }
            ResizeHandle { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 10; height: 10; edges: Qt.RightEdge | Qt.BottomEdge; shape: Qt.SizeFDiagCursor; z: 951 }
        }
    }

    // ------------------------------------------------------------- drag & drop
    Rectangle {
        id: dropOverlay
        anchors.fill: parent
        anchors.margins: 10
        radius: Theme.radiusLarge
        color: Theme.alpha(Theme.micaBase, 0.94)
        border.width: 2
        border.color: Theme.alpha(Theme.accent, 0.65)
        z: 860
        visible: opacity > 0.01
        opacity: root.dropActive ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.duration } }

        Column {
            anchors.centerIn: parent
            spacing: 10

            Rectangle {
                width: 62
                height: 62
                radius: 31
                color: Theme.accentSoftStrong
                anchors.horizontalCenter: parent.horizontalCenter
                Icon {
                    anchors.centerIn: parent
                    name: "folder-plus"
                    size: 28
                    color: Theme.accent
                }
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Drop to combine"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeTitle
                font.weight: Font.DemiBold
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "PDFs, images and Office files become one document."
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeBody
            }
        }
    }

    DropArea {
        anchors.fill: parent
        z: 870
        onEntered: (drag) => { root.dropActive = drag.hasUrls }
        onExited: root.dropActive = false
        onDropped: (drop) => {
            root.dropActive = false
            var files = []
            for (var i = 0; i < drop.urls.length; i++)
                files.push("" + drop.urls[i])
            root.handleDrop(files)
        }
    }

    // -------------------------------------------------------------- dialogs
    FileDialog {
        id: openDialog
        title: "Open document"
        fileMode: FileDialog.OpenFile
        nameFilters: bridge.openNameFilters
        onAccepted: root.guardUnsaved(() => bridge.openDocument("" + selectedFile))
    }

    FileDialog {
        id: saveAsDialog
        title: "Save PDF as"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "pdf"
        nameFilters: ["PDF documents (*.pdf)"]
        onAccepted: bridge.saveDocumentAs("" + selectedFile)
    }

    NewDocumentDialog {
        id: newDialog
        objectName: "newDialog"
    }

    CompressDialog {
        id: compressDialog
        objectName: "compressDialog"
    }

    SplitDialog {
        id: splitDialog
        objectName: "splitDialog"
    }

    ProtectDialog {
        id: protectDialog
        objectName: "protectDialog"
    }

    ExportDialog {
        id: exportDialog
        objectName: "exportDialog"
    }

    PrintDialog {
        id: printDialog
        objectName: "printDialog"
    }

    UpdateDialog {
        id: updateDialog
        objectName: "updateDialog"
    }

    PasswordDialog {
        id: passwordDialog
        objectName: "passwordDialog"
    }

    ConfirmDialog {
        id: confirmClose
        objectName: "confirmDialog"
        title: "Discard unsaved changes?"
        description: "This document has changes that have not been saved."
        primaryText: "Discard"
        onConfirmed: {
            if (root.confirmContext === "quit") {
                root.allowClose = true
                root.close()
            } else if (root.confirmContext === "pending") {
                var action = root.pendingAction
                root.pendingAction = null
                if (action)
                    action()
            } else {
                bridge.closeDocument()
                root.mode = "home"
            }
        }
    }

    Connections {
        target: bridge
        function onDocumentChanged() {
            if (bridge.hasDocument) {
                root.mode = "editor"
                // Converted Word/text documents have a text layer and are
                // usually opened to mark passages, so start in Text mode.
                if (bridge.isConvertedDocument)
                    ToolState.activate("select-text")
            } else if (root.mode === "editor" || root.mode === "combine") {
                root.mode = "home"
            }
        }
        function onDarkModeChanged() {
            Theme.dark = bridge.darkMode
        }
        function onPasswordRequired(path) {
            passwordDialog.ask(path)
        }
        function onNotify(title, message, kind) {
            toast.show(title, message, kind)
        }
        function onErrorOccurred(title, message) {
            toast.show(title, message, "error")
        }
    }
}
