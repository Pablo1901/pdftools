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
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"
    title: (bridge.hasDocument ? bridge.docTitle + " — " : "") + "PDF Tools"

    property string mode: "home"
    property bool allowClose: false
    property string confirmContext: "document"
    property var pendingAction: null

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

    Component.onCompleted: Theme.fontFamily = AppEnv.fontFamily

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

    function handleDrop(files) {
        if (!files.length)
            return
        if (files.length === 1 && !bridge.hasDocument && /\.pdf$/i.test(files[0])) {
            bridge.openDocument(files[0])
            return
        }
        var added = bridge.combineAddFiles(files)
        if (added > 0) {
            root.mode = "combine"
            bridge.showToast("Added to combine", added + (added === 1 ? " file is" : " files are") + " ready to merge.", "success")
        }
    }

    onClosing: (close) => {
        if (root.allowClose || !bridge.dirty) {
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
    Shortcut {
        sequence: "Delete"
        onActivated: {
            var focus = root.activeFocusItem
            if (focus && focus.cursorPosition !== undefined)
                return
            if (root.mode === "editor" && ToolState.selectedXref >= 0)
                bridge.removeAnnotation(bridge.currentPage, ToolState.selectedXref)
        }
    }
    Shortcut { sequence: "PgDown"; onActivated: if (root.mode === "editor" && bridge.hasDocument) bridge.nextPage() }
    Shortcut { sequence: "PgUp"; onActivated: if (root.mode === "editor" && bridge.hasDocument) bridge.previousPage() }

    // ---------------------------------------------------------------- shell
    Rectangle {
        id: shell
        anchors.fill: parent
        radius: 10
        clip: true
        color: AppEnv.mica ? "transparent" : Theme.micaBase

        MicaBackdrop {
            anchors.fill: parent
        }

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            TitleBar {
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

            CommandBar {
                id: commandBar
                Layout.fillWidth: true
                Layout.preferredHeight: root.mode === "editor" ? Theme.commandBarHeight : 0
                visible: root.mode === "editor"
                onOpenRequested: openDialog.open()
                onNewRequested: root.guardUnsaved(() => newDialog.open())
                onSaveAsRequested: saveAsDialog.open()
                onCombineRequested: root.mode = "combine"
                onSplitRequested: splitDialog.open()
                onCompressRequested: compressDialog.open()
                onProtectRequested: protectDialog.open()
                onExportRequested: exportDialog.open()
                onSearchRequested: commandBar.focusSearch()
            }

            Item {
                Layout.fillWidth: true
                Layout.fillHeight: true

                HomeView {
                    anchors.fill: parent
                    visible: root.mode === "home"
                    onOpenRequested: openDialog.open()
                    onNewRequested: root.guardUnsaved(() => newDialog.open())
                    onCombineRequested: root.mode = "combine"
                    onOpenPathRequested: (path) => root.guardUnsaved(() => bridge.openDocument(path))
                }

                EditorView {
                    anchors.fill: parent
                    visible: root.mode === "editor" && bridge.hasDocument
                    onProtectRequested: protectDialog.open()
                }

                CombineView {
                    anchors.fill: parent
                    visible: root.mode === "combine"
                    onBackRequested: root.mode = bridge.hasDocument ? "editor" : "home"
                    onCombineAccepted: (path) => root.guardUnsaved(() => bridge.combineCreate(path))
                }
            }

            StatusBar {
                Layout.fillWidth: true
                Layout.preferredHeight: Theme.statusBarHeight
            }
        }

        // Rounded outer border
        Rectangle {
            anchors.fill: parent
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

        // Window resizing
        ResizeHandle { anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 5; edges: Qt.LeftEdge; z: 950 }
        ResizeHandle { anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: parent.bottom; width: 5; edges: Qt.RightEdge; shape: Qt.SizeHorCursor; z: 950 }
        ResizeHandle { anchors.top: parent.top; anchors.left: parent.left; anchors.right: parent.right; height: 5; edges: Qt.TopEdge; shape: Qt.SizeVerCursor; z: 950 }
        ResizeHandle { anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.right: parent.right; height: 5; edges: Qt.BottomEdge; shape: Qt.SizeVerCursor; z: 950 }
        ResizeHandle { anchors.left: parent.left; anchors.top: parent.top; width: 10; height: 10; edges: Qt.LeftEdge | Qt.TopEdge; shape: Qt.SizeFDiagCursor; z: 951 }
        ResizeHandle { anchors.right: parent.right; anchors.top: parent.top; width: 10; height: 10; edges: Qt.RightEdge | Qt.TopEdge; shape: Qt.SizeBDiagCursor; z: 951 }
        ResizeHandle { anchors.left: parent.left; anchors.bottom: parent.bottom; width: 10; height: 10; edges: Qt.LeftEdge | Qt.BottomEdge; shape: Qt.SizeBDiagCursor; z: 951 }
        ResizeHandle { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 10; height: 10; edges: Qt.RightEdge | Qt.BottomEdge; shape: Qt.SizeFDiagCursor; z: 951 }
    }

    DropArea {
        anchors.fill: parent
        onDropped: (drop) => {
            var files = []
            for (var i = 0; i < drop.urls.length; i++)
                files.push("" + drop.urls[i])
            root.handleDrop(files)
        }
    }

    // -------------------------------------------------------------- dialogs
    FileDialog {
        id: openDialog
        title: "Open PDF"
        fileMode: FileDialog.OpenFile
        nameFilters: ["PDF documents (*.pdf)", "All files (*)"]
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
            } else if (root.mode === "editor" || root.mode === "combine") {
                root.mode = "home"
            }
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
