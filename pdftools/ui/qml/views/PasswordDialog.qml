import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Prompt for the password of a protected PDF. */
DialogShell {
    id: root

    property string targetPath: ""

    title: "Password required"
    description: "This PDF is protected. Enter its password to open it."
    primaryText: "Open document"
    secondaryText: "Cancel"
    primaryEnabled: passwordField.text.length > 0

    function ask(path) {
        targetPath = path
        passwordField.text = ""
        open()
        passwordField.forceFocus()
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 10

        AppTextField {
            id: passwordField
            Layout.fillWidth: true
            label: "Password"
            placeholder: "Enter password"
            password: true
            onAccepted: {
                if (root.primaryEnabled) {
                    root.completed = true
                    root.accepted()
                    root.close()
                }
            }
        }

        Text {
            Layout.fillWidth: true
            text: root.targetPath
            color: Theme.textTertiary
            font.family: Theme.fontFamily
            font.pixelSize: Theme.sizeCaption
            elide: Text.ElideMiddle
        }
    }

    onAccepted: {
        var target = root.targetPath
        if (!bridge.openDocumentWithPassword(target, passwordField.text)) {
            passwordField.text = ""
            Qt.callLater(function() { root.open() })
        }
    }

    onDismissed: bridge.cancelPasswordPrompt()
}
