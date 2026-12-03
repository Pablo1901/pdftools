import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Choose a printer, a page range and copies, then print at 300 DPI. */
DialogShell {
    id: root

    title: "Print"
    description: bridge.printers.length === 0
                 ? "No printers are installed. Add a printer in Windows, then reopen this dialog."
                 : "Print “" + bridge.docTitle + "” — " + bridge.pageCount
                   + (bridge.pageCount === 1 ? " page." : " pages.")
    primaryText: "Print"
    secondaryText: "Cancel"
    primaryEnabled: bridge.printers.length > 0
                    && Number(fromField.text) >= 1
                    && Number(toField.text) >= Number(fromField.text)
                    && Number(toField.text) <= bridge.pageCount

    onOpened: {
        var count = Math.max(1, bridge.pageCount)
        fromField.text = "1"
        toField.text = String(count)
        copiesField.text = "1"
        var current = bridge.printers.indexOf(bridge.defaultPrinterName())
        printerBox.currentIndex = current >= 0 ? current : 0
    }

    onAccepted: {
        var copies = Math.max(1, Math.min(20, Number(copiesField.text) || 1))
        bridge.printDocument(printerBox.currentText,
                             Number(fromField.text),
                             Number(toField.text),
                             copies)
    }

    Text {
        Layout.fillWidth: true
        text: "Printer"
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeSmall
        font.weight: Font.Medium
    }

    ComboBox {
        id: printerBox
        Layout.fillWidth: true
        Layout.preferredHeight: Theme.controlHeight
        model: bridge.printers
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeBody
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10

        AppTextField {
            id: fromField
            Layout.fillWidth: true
            label: "From page"
            text: "1"
            maximumLength: 4
            validator: IntValidator { bottom: 1; top: Math.max(1, bridge.pageCount) }
        }
        AppTextField {
            id: toField
            Layout.fillWidth: true
            label: "To page"
            text: "1"
            maximumLength: 4
            validator: IntValidator { bottom: 1; top: Math.max(1, bridge.pageCount) }
        }
        AppTextField {
            id: copiesField
            Layout.preferredWidth: 86
            label: "Copies"
            text: "1"
            maximumLength: 2
            validator: IntValidator { bottom: 1; top: 20 }
        }
    }

    Text {
        Layout.fillWidth: true
        text: "Pages are printed at 300 DPI on one of the installed Windows printers."
        color: Theme.textTertiary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeCaption
        wrapMode: Text.WordWrap
    }
}
