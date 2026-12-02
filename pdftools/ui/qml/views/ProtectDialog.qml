import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Password protection and permission flags, or removal of protection. */
DialogShell {
    id: root

    property bool encrypted: bridge.encrypted

    title: root.encrypted ? "Remove protection" : "Protect PDF"
    description: root.encrypted
                 ? "Save an unencrypted copy of this document with its permissions removed."
                 : "Save a password-protected copy. The open document stays unlocked."
    primaryText: "Choose output file"
    primaryEnabled: root.encrypted || ownerField.text.length > 0

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            visible: root.encrypted
            spacing: 10
            Rectangle {
                width: 34
                height: 34
                radius: 9
                color: Theme.warningSoft
                Icon { anchors.centerIn: parent; name: "lock"; size: 17; color: Theme.warning }
            }
            Text {
                Layout.fillWidth: true
                text: "This document is currently password protected."
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                wrapMode: Text.WordWrap
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 10
            visible: !root.encrypted

            AppTextField {
                id: userField
                Layout.fillWidth: true
                label: "Open password (optional)"
                placeholder: "Required to open the document"
                password: true
            }
            AppTextField {
                id: ownerField
                Layout.fillWidth: true
                label: "Owner password"
                placeholder: "Controls permissions"
                password: true
            }
            Text {
                Layout.fillWidth: true
                text: "The owner password is required. Keep it somewhere safe — it cannot be recovered."
                color: Theme.textTertiary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeCaption
                wrapMode: Text.WordWrap
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: Theme.divider }

            Text {
                text: "Allow"
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                font.weight: Font.Medium
            }

            ToggleRow { id: allowPrint; Layout.fillWidth: true; label: "Printing"; value: true }
            ToggleRow { id: allowCopy; Layout.fillWidth: true; label: "Copying text"; value: true }
            ToggleRow { id: allowModify; Layout.fillWidth: true; label: "Editing content"; value: true }
            ToggleRow { id: allowAnnotate; Layout.fillWidth: true; label: "Adding annotations"; value: true }
            ToggleRow { id: allowForms; Layout.fillWidth: true; label: "Filling form fields"; value: true }
        }
    }

    FileDialog {
        id: picker
        title: "Save protected copy"
        fileMode: FileDialog.SaveFile
        defaultSuffix: "pdf"
        nameFilters: ["PDF documents (*.pdf)"]
        onAccepted: {
            if (root.encrypted) {
                bridge.unprotectTo("" + selectedFile)
                return
            }
            bridge.protectTo("" + selectedFile, userField.text, ownerField.text, {
                "print": allowPrint.value,
                "copy": allowCopy.value,
                "modify": allowModify.value,
                "annotate": allowAnnotate.value,
                "forms": allowForms.value
            })
        }
    }

    onAccepted: picker.open()
}
