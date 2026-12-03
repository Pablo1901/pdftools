import QtQuick
import QtQuick.Controls
import "../theme"

/*! Fluent text box with optional label, icon and inline placeholder. */
Item {
    id: root

    property alias text: input.text
    property alias input: input
    property alias validator: input.validator
    property string placeholder: ""
    property string label: ""
    property string icon: ""
    property bool password: false
    property bool multiline: false
    property int maximumLength: 32767
    property bool invalid: false
    property int textPixelSize: Theme.sizeBody
    signal accepted()
    signal editingFinished()

    implicitHeight: label === "" ? (multiline ? 92 : Theme.controlHeight) : (multiline ? 116 : Theme.controlHeight + 22)
    implicitWidth: 200
    height: implicitHeight

    function forceFocus() {
        input.forceActiveFocus()
    }

    Text {
        id: labelText
        visible: root.label !== ""
        text: root.label
        anchors.left: parent.left
        anchors.leftMargin: 2
        anchors.top: parent.top
        color: Theme.textSecondary
        font.family: Theme.fontFamily
        font.pixelSize: Theme.sizeSmall
        font.weight: Font.Medium
    }

    Rectangle {
        id: field
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: root.label === "" ? parent.top : labelText.bottom
        anchors.topMargin: root.label === "" ? 0 : 6
        height: root.multiline ? root.height - (root.label === "" ? 0 : 22) : Theme.controlHeight
        radius: Theme.radiusSmall + 1
        color: input.activeFocus ? Theme.surfaceSolid : Theme.surfaceAlt
        border.width: 1
        border.color: root.invalid ? Theme.danger : (input.activeFocus ? Theme.accent : Theme.stroke)
        Behavior on border.color { ColorAnimation { duration: Theme.durationFast } }

        Rectangle {
            id: focusLine
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 1
            height: 2
            radius: 1
            color: Theme.accent
            visible: input.activeFocus
        }

        Icon {
            id: leading
            visible: root.icon !== ""
            anchors.left: parent.left
            anchors.leftMargin: 10
            anchors.verticalCenter: parent.verticalCenter
            name: root.icon
            size: 15
            color: input.activeFocus ? Theme.accent : Theme.textTertiary
        }

        TextInput {
            id: input
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: root.multiline ? parent.bottom : undefined
            anchors.leftMargin: root.icon !== "" ? 33 : 11
            anchors.rightMargin: 10
            anchors.topMargin: root.multiline ? 9 : 0
            height: root.multiline ? undefined : parent.height
            verticalAlignment: TextInput.AlignVCenter
            color: Theme.text
            selectionColor: Theme.accent
            selectedTextColor: Theme.accentContrast
            font.family: Theme.fontFamily
            font.pixelSize: root.textPixelSize
            echoMode: root.password ? TextInput.Password : TextInput.Normal
            passwordCharacter: "●"
            maximumLength: root.maximumLength
            selectByMouse: true
            activeFocusOnPress: true
            wrapMode: root.multiline ? TextInput.WrapAnywhere : TextInput.NoWrap
            clip: true
            onAccepted: root.accepted()
            onEditingFinished: root.editingFinished()

            Text {
                visible: input.text === "" && !input.preeditText
                text: root.placeholder
                color: Theme.textTertiary
                font.family: Theme.fontFamily
                font.pixelSize: root.textPixelSize
                anchors.verticalCenter: root.multiline ? undefined : parent.verticalCenter
                anchors.top: root.multiline ? parent.top : undefined
                anchors.topMargin: root.multiline ? 2 : 0
            }
        }
    }
}
