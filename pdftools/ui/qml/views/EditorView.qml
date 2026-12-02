import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! The document workspace: tools, pages, canvas and properties. */
Item {
    id: root

    signal protectRequested()

    RowLayout {
        anchors.fill: parent
        spacing: 0

        ToolRail {
            Layout.fillHeight: true
            onSignatureRequested: root.askSignature()
            onPropertiesRequested: ToolState.inspectorTab = "document"
        }

        PagesPanel {
            id: pagesPanel
            Layout.fillHeight: true
            Layout.preferredWidth: pagesPanel.revealWidth
            property real revealWidth: ToolState.showPages ? 190 : 0
            visible: revealWidth > 0.5
            clip: true
            Behavior on revealWidth { NumberAnimation { duration: Theme.durationPanel; easing.type: Easing.OutCubic } }
        }

        PageCanvas {
            Layout.fillWidth: true
            Layout.fillHeight: true
            onSignatureNeeded: root.askSignature()
        }

        Inspector {
            id: inspector
            Layout.fillHeight: true
            Layout.preferredWidth: inspector.revealWidth
            property real revealWidth: ToolState.showInspector ? 320 : 0
            visible: revealWidth > 0.5
            clip: true
            Behavior on revealWidth { NumberAnimation { duration: Theme.durationPanel; easing.type: Easing.OutCubic } }
            onSignatureRequested: root.askSignature()
            onProtectRequested: root.protectRequested()
        }
    }

    function askSignature() {
        if (ToolState.signatureReady) {
            ToolState.activate("sign")
            bridge.showToast("Signature", "Click the page to place your signature.", "info")
        } else {
            signatureDialog.open()
        }
    }

    SignatureDialog {
        id: signatureDialog
        objectName: "signatureDialog"
        onAccepted: ToolState.activate("sign")
        onDismissed: {
            if (!ToolState.signatureReady)
                ToolState.activate("select")
        }
    }
}
