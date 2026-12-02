import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Draws, types or uploads a signature and arms it for placement. */
DialogShell {
    id: root

    property string mode: "draw"
    property var strokes: []
    property string imagePath: ""
    property string previewSource: ""
    property color ink: "#101820"

    title: "Create your signature"
    description: "Draw, type or upload a signature. Then click anywhere on the page to place it."
    primaryText: "Use signature"
    primaryEnabled: root.canUse()
    width: 600

    function reset() {
        mode = "draw"
        strokes = []
        imagePath = ""
        previewSource = ""
        ink = ToolState.inkColor
        padCanvas.requestPaint()
    }

    function clearPad() {
        strokes = []
        padCanvas.requestPaint()
    }

    function publishStrokes() {
        // Reassign so bindings that depend on the stroke list re-evaluate.
        strokes = strokes.slice()
    }

    function canUse() {
        if (mode === "draw")
            return strokes.length > 0
        if (mode === "typed")
            return nameField.text.trim().length > 0
        return imagePath !== ""
    }

    onOpened: {
        reset()
        if (ToolState.signatureStrokes && ToolState.signatureStrokes.length > 0) {
            strokes = ToolState.signatureStrokes.slice()
            padCanvas.requestPaint()
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 14

        Segmented {
            Layout.fillWidth: true
            options: [
                { "value": "draw", "label": "Draw" },
                { "value": "typed", "label": "Type" },
                { "value": "image", "label": "Upload" }
            ]
            value: root.mode
            onChanged: (v) => {
                root.mode = v
                padCanvas.requestPaint()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 176
            visible: root.mode === "draw"

            Rectangle {
                anchors.fill: parent
                radius: Theme.radius
                color: "#FFFFFF"
                border.width: 1
                border.color: Theme.strokeStrong
            }

            Canvas {
                id: padCanvas
                anchors.fill: parent
                anchors.margins: 6

                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.strokeStyle = Theme.hex(root.ink)
                    ctx.lineWidth = 2.4
                    ctx.lineCap = "round"
                    ctx.lineJoin = "round"
                    for (var i = 0; i < root.strokes.length; i++) {
                        var s = root.strokes[i]
                        if (!s || s.length < 2)
                            continue
                        ctx.beginPath()
                        ctx.moveTo(s[0][0], s[0][1])
                        for (var j = 1; j < s.length; j++)
                            ctx.lineTo(s[j][0], s[j][1])
                        ctx.stroke()
                    }
                }

                Text {
                    anchors.centerIn: parent
                    visible: root.strokes.length === 0
                    text: "Sign here with your mouse or pen"
                    color: Theme.textTertiary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                }

                MouseArea {
                    id: padMouse
                    anchors.fill: parent
                    cursorShape: Qt.CrossCursor

                    onPressed: (mouse) => {
                        if (root.strokes.length === 0 || padMouse.lastStrokeDone) {
                            root.strokes.push([])
                        }
                        root.strokes[root.strokes.length - 1].push([mouse.x, mouse.y])
                        root.publishStrokes()
                        padMouse.lastStrokeDone = false
                        padCanvas.requestPaint()
                    }
                    onPositionChanged: (mouse) => {
                        if (!pressed)
                            return
                        root.strokes[root.strokes.length - 1].push([mouse.x, mouse.y])
                        root.publishStrokes()
                        padCanvas.requestPaint()
                    }
                    onReleased: {
                        padMouse.lastStrokeDone = true
                        if (root.strokes.length > 0 && root.strokes[root.strokes.length - 1].length < 2)
                            root.strokes.pop()
                        root.publishStrokes()
                        padCanvas.requestPaint()
                    }

                    property bool lastStrokeDone: true
                }
            }

            IconButton {
                anchors.top: parent.top
                anchors.right: parent.right
                anchors.margins: 8
                icon: "trash"
                size: 26
                iconSize: 13
                tooltip: "Clear"
                visible: root.strokes.length > 0
                onClicked: root.clearPad()
            }

            Text {
                anchors.bottom: parent.bottom
                anchors.right: parent.right
                anchors.margins: 10
                text: Math.round(root.ink.r * 255) + ""
                visible: false
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 10
            visible: root.mode === "typed"

            AppTextField {
                id: nameField
                Layout.fillWidth: true
                label: "Name to sign"
                placeholder: "e.g. Alex Morgan"
                text: ToolState.signatureText
                onTextChanged: previewText.text = text
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 118
                radius: Theme.radius
                color: "#FFFFFF"
                border.width: 1
                border.color: Theme.strokeStrong

                Text {
                    id: previewText
                    anchors.centerIn: parent
                    text: nameField.text
                    color: Theme.hex(root.ink)
                    font.family: "Serif"
                    font.pixelSize: 34
                    font.italic: true
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 10
            visible: root.mode === "image"

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 132
                radius: Theme.radius
                color: "#FFFFFF"
                border.width: 1
                border.color: Theme.strokeStrong

                Image {
                    id: imagePreview
                    anchors.fill: parent
                    anchors.margins: 12
                    source: root.imagePath !== "" ? "file://" + root.imagePath : ""
                    fillMode: Image.PreserveAspectFit
                    visible: root.imagePath !== ""
                }

                Text {
                    anchors.centerIn: parent
                    visible: root.imagePath === ""
                    text: "Choose a PNG or JPG with a transparent background"
                    color: Theme.textTertiary
                    font.family: Theme.fontFamily
                    font.pixelSize: Theme.sizeSmall
                }
            }

            AppButton {
                Layout.alignment: Qt.AlignLeft
                icon: "upload"
                text: "Choose signature image"
                onClicked: signaturePicker.open()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                ValueSlider {
                    Layout.fillWidth: true
                    label: "Placement width"
                    from: 80
                    to: 320
                    step: 5
                    value: ToolState.signatureWidth
                    suffix: " pt"
                    onMoved: (v) => ToolState.signatureWidth = v
                }
            }

            ColorSwatches {
                Layout.alignment: Qt.AlignBottom
                colors: ["#101820", "#005FB8", "#1B1B1B", "#8A1538"]
                value: root.ink
                onPicked: (c) => {
                    root.ink = c
                    padCanvas.requestPaint()
                }
            }
        }

        ToggleRow {
            Layout.fillWidth: true
            visible: root.mode === "draw"
            label: "Flatten into the page"
            hint: "Embeds the ink so it can no longer be edited as an annotation."
            value: ToolState.signatureFlatten
            onToggled: (v) => ToolState.signatureFlatten = v
        }
    }

    FileDialog {
        id: signaturePicker
        title: "Choose a signature image"
        fileMode: FileDialog.OpenFile
        nameFilters: ["Images (*.png *.jpg *.jpeg)"]
        onAccepted: {
            root.imagePath = "" + selectedFile
            root.imagePath = root.imagePath.replace("file://", "")
        }
    }

    onAccepted: {
        if (!canUse())
            return
        ToolState.inkColor = root.ink
        ToolState.signatureMode = root.mode
        ToolState.signatureStrokes = root.strokes.slice()
        ToolState.signatureText = nameField.text.trim()
        ToolState.signatureImage = root.imagePath
        ToolState.signatureReady = true
        ToolState.activate("sign")
    }
}
