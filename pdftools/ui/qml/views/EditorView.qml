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
            Layout.fillHeight: true
            visible: ToolState.showPages
        }

        PageCanvas {
            Layout.fillWidth: true
            Layout.fillHeight: true
            onSignatureNeeded: root.askSignature()
        }

        Inspector {
            Layout.fillHeight: true
            visible: ToolState.showInspector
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
