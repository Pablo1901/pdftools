pragma Singleton

import QtQuick

/*!
    Shared editing state for the tool rail, canvas and inspector.

    Keeping it in one singleton means a tool chosen on the rail immediately
    drives both the canvas interaction and the inspector options.
*/
QtObject {
    property string tool: "select"
    property string toolLabel: "Select"

    // Text
    property real fontSize: 12
    property bool textBold: false
    property bool textFill: false
    property string textAlign: "left"
    property color textColor: "#1B1B1B"
    property color inkColor: "#1B1B1B"
    property real inkWidth: 2.2
    property real eraserRadius: 16
    property color markupColor: "#FFD84D"
    property color shapeColor: "#005FB8"
    property real shapeWidth: 2
    property bool shapeFill: false
    property string shapeKind: "rect"

    // Image / signature
    property real imageWidth: 220
    property string signatureMode: "draw"
    property var signatureStrokes: []
    property string signatureText: "Alex Morgan"
    property string signatureImage: ""
    property real signatureWidth: 170
    property bool signatureFlatten: true
    property bool signatureReady: false
    property string signaturePreview: ""

    // Select tool
    property int selectedXref: -1
    property string selectedKind: ""
    property string selectedLabel: ""

    // Panels
    property bool showPages: true
    property bool showInspector: true
    property string inspectorTab: "format"

    // Zone text (not a brush): used by the text dialog
    property real pendingX: 0
    property real pendingY: 0
    property real pendingWidth: 0
    property real pendingHeight: 0
    property int pendingPage: 0

    property var toolInfo: ({
        select: ["Select", "Click an annotation, or choose Text to select words with the cursor."],
        "select-text": ["Select text", "Drag across text to select it, then highlight or copy."],
        text: ["Text box", "Drag a box on the page, then type your text."],
        pen: ["Draw", "Draw freehand with the mouse or a pen."],
        eraser: ["Eraser", "Drag over ink to erase whole strokes."],
        highlight: ["Highlight", "Drag across text to mark it, or drag anywhere for a freeform highlight."],
        underline: ["Underline", "Drag across text to underline it."],
        strikeout: ["Strike out", "Drag across text to strike it out."],
        shape: ["Shape", "Drag to draw the selected shape."],
        note: ["Sticky note", "Click anywhere to pin a note."],
        image: ["Image", "Click to place an image on the page."],
        sign: ["Signature", "Click to place your signature."],
        redact: ["Redact", "Drag over content to mark it for removal."]
    })

    function activate(name) {
        tool = name
        var info = toolInfo[name]
        toolLabel = info ? info[0] : name
        if (name !== "select") {
            selectedXref = -1
            selectedKind = ""
            selectedLabel = ""
        }
    }

    function toolHint() {
        var info = toolInfo[tool]
        return info ? info[1] : ""
    }

    function markupKind() {
        if (tool === "underline")
            return "underline"
        if (tool === "strikeout")
            return "strikeout"
        return "highlight"
    }
}
