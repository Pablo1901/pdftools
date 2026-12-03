import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Check GitHub for the rolling latest build, download it and install it. */
DialogShell {
    id: root

    readonly property string message: {
        switch (bridge.updateState) {
        case "checking":
            return "Checking GitHub for the newest build…"
        case "current":
            return "You already have the newest build (" + bridge.appVersion + ")."
        case "available":
            return "PDF Tools " + bridge.updateVersion + " is available"
                   + (bridge.updateSizeLabel !== "" ? " (" + bridge.updateSizeLabel + ")" : "")
                   + "."
        case "downloading":
            return "Downloading the Windows installer from GitHub…"
        case "ready":
            return bridge.dirty
                   ? "Save the open document before installing the update."
                   : "The installer is ready. PDF Tools will close, then setup will continue."
        case "error":
            return bridge.updateMessage !== "" ? bridge.updateMessage
                                              : "GitHub could not be reached."
        default:
            return "Check GitHub for a newer build of PDF Tools."
        }
    }

    title: bridge.updateState === "available" ? "Update available"
         : bridge.updateState === "checking" ? "Checking for updates"
         : bridge.updateState === "downloading" ? "Downloading update"
         : bridge.updateState === "ready" ? "Ready to install"
         : bridge.updateState === "current" ? "You are up to date"
         : bridge.updateState === "error" ? "Update check failed"
         : "Check for updates"
    description: message
    primaryText: bridge.updateState === "available" ? "Download and install"
               : bridge.updateState === "ready" ? "Install and restart"
               : bridge.updateState === "downloading" ? "Downloading…"
               : "Close"
    secondaryText: bridge.updateState === "downloading" ? "Cancel download"
                 : bridge.updateState === "available" ? "Later"
                 : ""
    showSecondary: bridge.updateState === "available"
                   || bridge.updateState === "downloading"
    primaryEnabled: bridge.updateState !== "downloading"
                    && !(bridge.updateState === "ready" && bridge.dirty)
    closeOnPrimary: bridge.updateState !== "available"
                    && bridge.updateState !== "ready"

    onAccepted: {
        if (bridge.updateState === "ready")
            bridge.installUpdate()
        else if (bridge.updateState === "available")
            bridge.downloadUpdate()
    }
    onDismissed: {
        if (bridge.updateState === "downloading")
            bridge.cancelUpdate()
    }

    function startCheck() {
        open()
        bridge.checkForUpdates()
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        visible: bridge.updateState === "downloading"

        Rectangle {
            id: progressTrack
            Layout.fillWidth: true
            Layout.preferredHeight: 6
            radius: 3
            color: Theme.surfaceAlt

            Rectangle {
                width: progressTrack.width * bridge.updateProgress
                height: parent.height
                radius: 3
                color: Theme.accent
                Behavior on width { NumberAnimation { duration: Theme.durationFast } }
            }
        }

        Text {
            text: Math.round(bridge.updateProgress * 100) + "%"
            color: Theme.textSecondary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeSmall
            font.weight: Font.Medium
        }
    }

    Text {
        Layout.fillWidth: true
        visible: bridge.updateState === "available" && bridge.updateNotes !== ""
        text: bridge.updateNotes
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeSmall
        lineHeight: 1.35
        wrapMode: Text.WordWrap
        maximumLineCount: 8
        elide: Text.ElideRight
    }
}
