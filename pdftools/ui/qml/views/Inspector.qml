import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"
import "../components"

/*! Contextual properties for the active tool, plus document details. */
Rectangle {
    id: root

    signal signatureRequested()
    signal protectRequested()

    width: 320
    implicitWidth: 320
    color: Theme.pane

    property string metaTitle: ""
    property string metaAuthor: ""
    property string metaSubject: ""
    property string metaKeywords: ""

    function syncMetadata() {
        if (!titleField)
            return
        metaTitle = bridge.metaTitle
        metaAuthor = bridge.metaAuthor
        metaSubject = bridge.metaSubject
        metaKeywords = bridge.metaKeywords
        titleField.text = bridge.metaTitle
        authorField.text = bridge.metaAuthor
        subjectField.text = bridge.metaSubject
        keywordsField.text = bridge.metaKeywords
    }

    function toolIcon() {
        var t = ToolState.tool
        return t === "pen" ? "pen"
             : t === "select-text" ? "select-text"
             : t === "eraser" ? "eraser"
             : t === "text" ? "text"
             : t === "highlight" ? "highlight"
             : t === "underline" ? "underline"
             : t === "strikeout" ? "strikeout"
             : t === "shape" ? "square"
             : t === "note" ? "note"
             : t === "image" ? "image"
             : t === "sign" ? "signature"
             : t === "redact" ? "redact" : "cursor"
    }

    function annotationIcon(kind) {
        if (kind === "FreeText")
            return "text"
        if (kind === "Ink")
            return "pen"
        if (kind === "Highlight")
            return "highlight"
        if (kind === "Underline")
            return "underline"
        if (kind === "StrikeOut")
            return "strikeout"
        if (kind === "Square")
            return "square"
        if (kind === "Circle")
            return "circle"
        if (kind === "Line" || kind === "Polygon")
            return "line"
        if (kind === "Text")
            return "note"
        if (kind === "Redact")
            return "redact"
        if (kind === "Stamp")
            return "signature"
        return "file"
    }

    Component.onCompleted: syncMetadata()

    Connections {
        target: bridge
        function onDocumentChanged() { root.syncMetadata() }
    }

    Rectangle {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 1
        color: Theme.divider
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 52

            Segmented {
                anchors.fill: parent
                anchors.margins: 11
                compact: true
                options: [
                    { "value": "format", "label": "Format" },
                    { "value": "document", "label": "Document" }
                ]
                value: ToolState.inspectorTab
                onChanged: (tab) => {
                    ToolState.inspectorTab = tab
                    if (tab === "document")
                        root.syncMetadata()
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1
            color: Theme.divider
        }

        Flickable {
            id: flick
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentWidth: width
            contentHeight: column.implicitHeight + 28
            boundsBehavior: Flickable.StopAtBounds

            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            ColumnLayout {
                id: column
                x: 12
                y: 14
                width: flick.width - 24
                spacing: 12

                // ---------------------------------------------------- tool
                PanelSection {
                    visible: ToolState.inspectorTab === "format"
                    title: ToolState.toolLabel
                    icon: root.toolIcon()
                    hint: "Active tool"

                    Text {
                        Layout.fillWidth: true
                        text: ToolState.toolHint()
                        color: Theme.textSecondary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeSmall
                        lineHeight: 1.35
                        wrapMode: Text.WordWrap
                    }

                    // Text options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "text"

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Font size"
                            from: 7
                            to: 48
                            step: 1
                            value: ToolState.fontSize
                            suffix: " pt"
                            onMoved: (v) => ToolState.fontSize = v
                        }

                        Segmented {
                            Layout.fillWidth: true
                            compact: true
                            options: [
                                { "value": "left", "label": "Left" },
                                { "value": "center", "label": "Centre" },
                                { "value": "right", "label": "Right" }
                            ]
                            value: ToolState.textAlign
                            onChanged: (v) => ToolState.textAlign = v
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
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
                        }

                        ToggleRow {
                            Layout.fillWidth: true
                            label: "Bold"
                            value: ToolState.textBold
                            onToggled: (v) => ToolState.textBold = v
                        }
                        ToggleRow {
                            Layout.fillWidth: true
                            label: "Soft background"
                            value: ToolState.textFill
                            onToggled: (v) => ToolState.textFill = v
                        }
                    }

                    // Cursor text options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "select-text"

                        Text {
                            Layout.fillWidth: true
                            text: "Drag across text on the page. The selection can be highlighted right away or copied."
                            color: Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeSmall
                            lineHeight: 1.35
                            wrapMode: Text.WordWrap
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Text {
                                text: "Marker"
                                color: Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.sizeSmall
                            }
                            ColorSwatches {
                                colors: ["#FFD84D", "#B5F0B5", "#FFC2D6", "#B9DFFF", "#E3D0FF"]
                                value: ToolState.markupColor
                                onPicked: (c) => ToolState.markupColor = c
                            }
                        }

                        AppButton {
                            Layout.fillWidth: true
                            text: "Highlight selection"
                            icon: "highlight"
                            primary: true
                            enabled: bridge.hasTextSelection
                            onClicked: bridge.highlightTextSelection(Theme.hex(ToolState.markupColor), "highlight")
                        }
                        AppButton {
                            Layout.fillWidth: true
                            text: "Copy text"
                            icon: "copy"
                            subtle: true
                            enabled: bridge.hasTextSelection
                            onClicked: bridge.copyTextSelection()
                        }
                    }

                    // Eraser options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "eraser"

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Eraser size"
                            from: 6
                            to: 48
                            step: 2
                            value: ToolState.eraserRadius
                            suffix: " pt"
                            onMoved: (v) => ToolState.eraserRadius = v
                        }
                        Text {
                            Layout.fillWidth: true
                            text: "Drag over handwriting and pen strokes. Whole ink strokes are removed and can be restored with Undo."
                            color: Theme.textTertiary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeCaption
                            lineHeight: 1.35
                            wrapMode: Text.WordWrap
                        }
                    }

                    // Pen options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "pen"

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Thickness"
                            from: 0.5
                            to: 14
                            step: 0.5
                            decimals: 1
                            value: ToolState.inkWidth
                            suffix: " pt"
                            onMoved: (v) => ToolState.inkWidth = v
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Text {
                                text: "Ink"
                                color: Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.sizeSmall
                            }
                            ColorSwatches {
                                colors: ["#101820", "#005FB8", "#C42B1C", "#0F7B0F"]
                                value: ToolState.inkColor
                                onPicked: (c) => ToolState.inkColor = c
                            }
                        }
                    }

                    // Markup options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        visible: ToolState.tool === "highlight" || ToolState.tool === "underline" || ToolState.tool === "strikeout"

                        Text {
                            text: "Marker colour"
                            color: Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeSmall
                        }
                        ColorSwatches {
                            colors: ["#FFD84D", "#B5F0B5", "#FFC2D6", "#B9DFFF", "#E3D0FF"]
                            value: ToolState.markupColor
                            onPicked: (c) => ToolState.markupColor = c
                        }
                        Segmented {
                            Layout.fillWidth: true
                            compact: true
                            options: [
                                { "value": "highlight", "label": "Highlight" },
                                { "value": "underline", "label": "Underline" },
                                { "value": "strikeout", "label": "Strike" }
                            ]
                            value: ToolState.tool
                            onChanged: (v) => ToolState.activate(v)
                        }
                    }

                    // Shape options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "shape"

                        RowLayout {
                            spacing: 4
                            Repeater {
                                model: [
                                    { "value": "rect", "icon": "square", "label": "Rectangle" },
                                    { "value": "ellipse", "icon": "circle", "label": "Ellipse" },
                                    { "value": "line", "icon": "line", "label": "Line" },
                                    { "value": "arrow", "icon": "arrow", "label": "Arrow" }
                                ]
                                delegate: IconButton {
                                    required property var modelData
                                    icon: modelData.icon
                                    tooltip: modelData.label
                                    size: 32
                                    iconSize: 16
                                    checked: ToolState.shapeKind === modelData.value
                                    onClicked: ToolState.shapeKind = modelData.value
                                }
                            }
                        }

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Stroke"
                            from: 0.5
                            to: 10
                            step: 0.5
                            decimals: 1
                            value: ToolState.shapeWidth
                            suffix: " pt"
                            onMoved: (v) => ToolState.shapeWidth = v
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Text {
                                text: "Stroke colour"
                                color: Theme.textSecondary
                                font.family: Theme.fontFamily
                                font.pixelSize: Theme.sizeSmall
                            }
                            ColorSwatches {
                                colors: ["#005FB8", "#1B1B1B", "#C42B1C", "#0F7B0F"]
                                value: ToolState.shapeColor
                                onPicked: (c) => ToolState.shapeColor = c
                            }
                        }

                        ToggleRow {
                            Layout.fillWidth: true
                            label: "Fill shape"
                            value: ToolState.shapeFill
                            onToggled: (v) => ToolState.shapeFill = v
                        }
                    }

                    // Image options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        visible: ToolState.tool === "image"

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Width on page"
                            from: 60
                            to: 480
                            step: 10
                            value: ToolState.imageWidth
                            suffix: " pt"
                            onMoved: (v) => ToolState.imageWidth = v
                        }
                        Text {
                            Layout.fillWidth: true
                            text: "Click the page to choose and place an image."
                            color: Theme.textTertiary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeCaption
                            wrapMode: Text.WordWrap
                        }
                    }

                    // Signature options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "sign"

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 9

                            Rectangle {
                                width: 30
                                height: 30
                                radius: 15
                                color: ToolState.signatureReady ? Theme.successSoft : Theme.hover
                                Icon {
                                    anchors.centerIn: parent
                                    name: ToolState.signatureReady ? "check" : "signature"
                                    size: 15
                                    color: ToolState.signatureReady ? Theme.success : Theme.textSecondary
                                }
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 1
                                Text {
                                    text: ToolState.signatureReady ? "Signature ready" : "No signature yet"
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeBody
                                    font.weight: Font.Medium
                                }
                                Text {
                                    text: ToolState.signatureReady
                                          ? "Click the page to place it."
                                          : "Draw, type or upload one first."
                                    color: Theme.textTertiary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeCaption
                                }
                            }
                        }

                        AppButton {
                            Layout.fillWidth: true
                            text: ToolState.signatureReady ? "Replace signature" : "Create signature"
                            icon: "signature"
                            primary: !ToolState.signatureReady
                            onClicked: root.signatureRequested()
                        }

                        ValueSlider {
                            Layout.fillWidth: true
                            label: "Signature width"
                            from: 80
                            to: 320
                            step: 5
                            value: ToolState.signatureWidth
                            suffix: " pt"
                            onMoved: (v) => ToolState.signatureWidth = v
                        }

                        ToggleRow {
                            Layout.fillWidth: true
                            label: "Flatten ink signatures"
                            value: ToolState.signatureFlatten
                            onToggled: (v) => ToolState.signatureFlatten = v
                        }
                    }

                    // Redaction options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "redact"

                        Rectangle {
                            Layout.fillWidth: true
                            height: 44
                            radius: Theme.radius
                            color: Theme.warningSoft
                            RowLayout {
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 8
                                Icon { name: "warning"; size: 15; color: Theme.warning }
                                Text {
                                    Layout.fillWidth: true
                                    text: (bridge.redactionCount || 0) + " area" + (bridge.redactionCount === 1 ? "" : "s") + " marked on this document"
                                    color: Theme.warning
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeSmall
                                    wrapMode: Text.WordWrap
                                }
                            }
                        }

                        AppButton {
                            Layout.fillWidth: true
                            text: "Apply redactions"
                            icon: "redact"
                            danger: true
                            enabled: bridge.redactionCount > 0
                            onClicked: redactConfirm.open()
                        }
                        AppButton {
                            Layout.fillWidth: true
                            text: "Clear marks on this page"
                            subtle: true
                            enabled: bridge.redactionMarks.length > 0
                            onClicked: bridge.clearRedactions(bridge.currentPage)
                        }
                        Text {
                            Layout.fillWidth: true
                            text: "Applying removes the content underneath permanently. This cannot be undone."
                            color: Theme.textTertiary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeCaption
                            wrapMode: Text.WordWrap
                        }
                    }

                    // Select options
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: ToolState.tool === "select"

                        Rectangle {
                            Layout.fillWidth: true
                            visible: ToolState.selectedXref >= 0
                            height: selectedCol.implicitHeight + 20
                            radius: Theme.radius
                            color: Theme.accentSoft

                            ColumnLayout {
                                id: selectedCol
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 3
                                Text {
                                    text: ToolState.selectedLabel !== "" ? ToolState.selectedLabel : "Selected annotation"
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeSmall
                                    font.weight: Font.Medium
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                    maximumLineCount: 2
                                    wrapMode: Text.Wrap
                                }
                                Text {
                                    text: ToolState.selectedKind
                                    color: Theme.textSecondary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeCaption
                                }
                            }
                        }

                        AppButton {
                            Layout.fillWidth: true
                            visible: ToolState.selectedXref >= 0
                            text: "Delete annotation"
                            icon: "trash"
                            danger: true
                            onClicked: {
                                bridge.removeAnnotation(bridge.currentPage, ToolState.selectedXref)
                                ToolState.selectedXref = -1
                            }
                        }
                    }
                }

                // --------------------------------------------- annotations
                PanelSection {
                    visible: ToolState.inspectorTab === "format" && bridge.pageAnnotations.length > 0
                    title: "Annotations"
                    icon: "layers"
                    hint: bridge.pageAnnotations.length + " on page"

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        Repeater {
                            model: bridge.pageAnnotations

                            delegate: Item {
                                id: annotationRow
                                required property var modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: 38

                                Rectangle {
                                    anchors.fill: parent
                                    radius: Theme.radiusSmall
                                    color: rowMouse.containsMouse ? Theme.hover : "transparent"
                                }

                                RowLayout {
                                    anchors.fill: parent
                                    anchors.leftMargin: 6
                                    anchors.rightMargin: 2
                                    spacing: 8

                                    Rectangle {
                                        width: 24
                                        height: 24
                                        radius: 12
                                        color: Theme.accentSoft
                                        Icon {
                                            anchors.centerIn: parent
                                            name: root.annotationIcon(annotationRow.modelData.kind)
                                            size: 13
                                            color: Theme.accent
                                        }
                                    }
                                    ColumnLayout {
                                        Layout.fillWidth: true
                                        spacing: 0
                                        Text {
                                            Layout.fillWidth: true
                                            text: annotationRow.modelData.content !== "" ? annotationRow.modelData.content : annotationRow.modelData.label
                                            color: Theme.text
                                            font.family: Theme.fontFamily
                                            font.pixelSize: Theme.sizeCaption
                                            elide: Text.ElideRight
                                        }
                                        Text {
                                            visible: annotationRow.modelData.kind !== annotationRow.modelData.label
                                            text: annotationRow.modelData.kind
                                            color: Theme.textTertiary
                                            font.family: Theme.fontFamily
                                            font.pixelSize: 9
                                        }
                                    }
                                    IconButton {
                                        icon: "trash"
                                        size: 24
                                        iconSize: 12
                                        danger: true
                                        showBackground: false
                                        tooltip: "Delete"
                                        onClicked: bridge.removeAnnotation(bridge.currentPage, annotationRow.modelData.xref)
                                    }
                                }

                                MouseArea {
                                    id: rowMouse
                                    anchors.fill: parent
                                    anchors.rightMargin: 28
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        ToolState.activate("select")
                                        ToolState.selectedXref = annotationRow.modelData.xref
                                        ToolState.selectedKind = annotationRow.modelData.kind
                                        ToolState.selectedLabel = annotationRow.modelData.content
                                    }
                                }
                            }
                        }
                    }
                }

                // ------------------------------------------------ document
                PanelSection {
                    visible: ToolState.inspectorTab === "document"
                    title: "Document details"
                    icon: "file-text"

                    AppTextField { id: titleField; Layout.fillWidth: true; label: "Title"; placeholder: "Document title" }
                    AppTextField { id: authorField; Layout.fillWidth: true; label: "Author"; placeholder: "Who wrote it" }
                    AppTextField { id: subjectField; Layout.fillWidth: true; label: "Subject"; placeholder: "Short description" }
                    AppTextField { id: keywordsField; Layout.fillWidth: true; label: "Keywords"; placeholder: "Comma separated" }

                    AppButton {
                        Layout.fillWidth: true
                        text: "Save details"
                        icon: "save"
                        onClicked: bridge.setMetadata(titleField.text, authorField.text, subjectField.text, keywordsField.text)
                    }
                }

                PanelSection {
                    visible: ToolState.inspectorTab === "document"
                    title: "Page"
                    icon: "file"

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 7

                        Repeater {
                            model: [
                                { "k": "Size", "v": bridge.pageSizeLabel },
                                { "k": "Orientation", "v": bridge.pageOrientation },
                                { "k": "Pages", "v": bridge.pageCount + "" },
                                { "k": "File size", "v": bridge.fileSizeLabel }
                            ]
                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 8
                                Text {
                                    text: modelData.k
                                    color: Theme.textSecondary
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeSmall
                                    Layout.fillWidth: true
                                }
                                Text {
                                    text: modelData.v
                                    color: Theme.text
                                    font.family: Theme.fontFamily
                                    font.pixelSize: Theme.sizeSmall
                                    font.weight: Font.Medium
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        AppButton {
                            Layout.fillWidth: true
                            small: true
                            icon: "rotate-ccw"
                            text: "Rotate left"
                            onClicked: bridge.rotatePage(bridge.currentPage, false)
                        }
                        AppButton {
                            Layout.fillWidth: true
                            small: true
                            icon: "rotate-cw"
                            text: "Rotate right"
                            onClicked: bridge.rotatePage(bridge.currentPage, true)
                        }
                    }
                }

                PanelSection {
                    visible: ToolState.inspectorTab === "document" && bridge.formFields.length > 0
                    title: "Form fields"
                    icon: "text"
                    hint: bridge.formFields.length + ""

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        Repeater {
                            model: bridge.formFields

                            delegate: ColumnLayout {
                                id: formField
                                required property var modelData
                                Layout.fillWidth: true
                                spacing: 4

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    Text {
                                        Layout.fillWidth: true
                                        text: (formField.modelData.name !== "" ? formField.modelData.name : "Field") + " · " + formField.modelData.kind
                                        color: Theme.textSecondary
                                        font.family: Theme.fontFamily
                                        font.pixelSize: Theme.sizeCaption
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        text: "p." + (formField.modelData.page + 1)
                                        color: Theme.textTertiary
                                        font.family: Theme.fontFamily
                                        font.pixelSize: 9
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: 6
                                    visible: formField.modelData.kind !== "Checkbox"
                                             && formField.modelData.kind !== "Radio"
                                             && !(formField.modelData.choices.length > 0
                                                  && (formField.modelData.kind === "Dropdown"
                                                      || formField.modelData.kind === "List"))

                                    AppTextField {
                                        id: formValue
                                        Layout.fillWidth: true
                                        text: formField.modelData.value
                                        placeholder: "Value"
                                    }
                                    IconButton {
                                        icon: "check"
                                        size: 30
                                        iconSize: 14
                                        accent: true
                                        tooltip: "Apply value"
                                        onClicked: bridge.fillFormField(formField.modelData.page, formField.modelData.xref, formValue.text)
                                    }
                                }

                                ToggleRow {
                                    Layout.fillWidth: true
                                    visible: formField.modelData.kind === "Checkbox"
                                             || formField.modelData.kind === "Radio"
                                    label: "Selected"
                                    value: formField.modelData.value !== ""
                                           && formField.modelData.value !== "Off"
                                    onToggled: (on) => bridge.fillFormField(
                                        formField.modelData.page,
                                        formField.modelData.xref,
                                        on ? "Yes" : "Off")
                                }

                                ComboBox {
                                    Layout.fillWidth: true
                                    visible: formField.modelData.choices.length > 0
                                             && (formField.modelData.kind === "Dropdown"
                                                 || formField.modelData.kind === "List")
                                    model: formField.modelData.choices
                                    currentIndex: Math.max(0, formField.modelData.choices.indexOf(formField.modelData.value))
                                    font.family: Theme.fontFamily
                                    onActivated: (index) => bridge.fillFormField(
                                        formField.modelData.page,
                                        formField.modelData.xref,
                                        formField.modelData.choices[index])
                                }
                            }
                        }
                    }
                }

                PanelSection {
                    visible: ToolState.inspectorTab === "document"
                    title: "Security"
                    icon: "shield"

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Icon {
                            name: bridge.encrypted ? "lock" : "unlock"
                            size: 16
                            color: bridge.encrypted ? Theme.warning : Theme.success
                        }
                        Text {
                            Layout.fillWidth: true
                            text: bridge.encrypted ? "This document is password protected." : "No password protection."
                            color: Theme.textSecondary
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.sizeSmall
                            wrapMode: Text.WordWrap
                        }
                    }

                    AppButton {
                        Layout.fillWidth: true
                        text: bridge.encrypted ? "Save an unprotected copy" : "Protect a copy"
                        icon: "shield"
                        onClicked: root.protectRequested()
                    }
                }

                PanelSection {
                    visible: ToolState.inspectorTab === "document"
                    title: "About"
                    icon: "info"

                    Text {
                        Layout.fillWidth: true
                        text: "PDF Tools " + bridge.appVersion + " · Fluent design with light and dark themes. Built with Python and Qt Quick."
                        color: Theme.textTertiary
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.sizeCaption
                        lineHeight: 1.4
                        wrapMode: Text.WordWrap
                    }
                }

                Item { Layout.fillWidth: true; Layout.preferredHeight: 4 }
            }
        }
    }

    DialogShell {
        id: redactConfirm
        title: "Apply redactions?"
        description: "The marked areas and everything beneath them are permanently removed from the document. Save a copy first if you may need the original."
        primaryText: "Apply permanently"
        destructive: true
        onAccepted: bridge.applyRedactions()
    }

}
