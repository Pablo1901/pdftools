import QtQuick
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Collects text for a new text box or sticky note and commits it. */
DialogShell {
    id: root

    property string mode: "text"
    property int targetPage: 0
    property real boxX: 0
    property real boxY: 0
    property real boxWidth: 180
    property real boxHeight: 40

    title: root.mode === "note" ? "Add a note" : "Add text"
    description: root.mode === "note"
                 ? "The note is pinned to the page and opens with the document."
                 : "Type the text to place. You can add more boxes afterwards."
    primaryText: root.mode === "note" ? "Pin note" : "Place text"
    primaryEnabled: textField.text.trim().length > 0

    function ask(page, x, y, w, h) {
        targetPage = page
        boxX = x
        boxY = y
        boxWidth = w
        boxHeight = h
        textField.text = ""
        open()
        textField.forceFocus()
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 12

        AppTextField {
            id: textField
            Layout.fillWidth: true
            multiline: root.mode !== "note"
            placeholder: root.mode === "note" ? "Note text" : "Type your text here"
            textPixelSize: root.mode === "note" ? Theme.sizeBody : Math.max(11, ToolState.fontSize * 1.2)
            onAccepted: {
                if (root.primaryEnabled) {
                    root.completed = true
                    root.accepted()
                    root.close()
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 10
            visible: root.mode === "text"

            ValueSlider {
                Layout.fillWidth: true
                label: "Font size"
                from: 7
                to: 42
                step: 1
                value: ToolState.fontSize
                suffix: " pt"
                onMoved: (v) => ToolState.fontSize = v
            }

            Rectangle {
                Layout.preferredWidth: 148
                Layout.preferredHeight: 32
                Layout.alignment: Qt.AlignBottom
                radius: Theme.radiusSmall + 1
                color: Theme.surfaceAlt
                border.width: 1
                border.color: Theme.stroke
                Row {
                    anchors.centerIn: parent
                    spacing: 2
                    Repeater {
                        model: [{ "v": "left", "i": "arrow-left" }, { "v": "center", "i": "line" }, { "v": "right", "i": "arrow-right" }]
                        delegate: Item {
                            required property var modelData
                            width: 44
                            height: 26
                            Rectangle {
                                anchors.fill: parent
                                radius: 3
                                color: ToolState.textAlign === modelData.v ? Theme.surfaceSolid : "transparent"
                                border.width: ToolState.textAlign === modelData.v ? 1 : 0
                                border.color: Theme.stroke
                            }
                            Icon {
                                anchors.centerIn: parent
                                name: modelData.i
                                size: 13
                                color: ToolState.textAlign === modelData.v ? Theme.accent : Theme.textSecondary
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: ToolState.textAlign = modelData.v
                            }
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: root.mode === "text"
            spacing: 12

            Text {
                text: "Colour"
                color: Theme.textSecondary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
            }
            ColorSwatches {
                colors: ["#1B1B1B", "#005FB8", "#C42B1C", "#0F7B0F", "#7A3FA8"]
                value: ToolState.textColor
                onPicked: (c) => ToolState.textColor = c
            }
            Item { Layout.fillWidth: true }
        }
    }

    onAccepted: {
        var value = textField.text.trim()
        if (value === "")
            return
        if (root.mode === "note") {
            bridge.addNote(root.targetPage, root.boxX, root.boxY, value)
            return
        }
        var height = Math.max(root.boxHeight, ToolState.fontSize * 1.7 + 8)
        bridge.addTextBox(
            root.targetPage,
            root.boxX,
            root.boxY,
            root.boxWidth,
            height,
            value,
            ToolState.fontSize,
            Theme.hex(ToolState.textColor),
            ToolState.textAlign,
            ToolState.textBold,
            ToolState.textFill ? "#FFF4C2" : ""
        )
    }

    onOpened: {
        if (root.mode === "note")
            textField.textPixelSize = Theme.sizeBody
    }
}
