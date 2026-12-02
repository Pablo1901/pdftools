import QtQuick

/*! Invisible grab area that lets the frameless window be resized natively. */
MouseArea {
    property int edges: Qt.LeftEdge
    property int shape: Qt.SizeHorCursor

    cursorShape: shape
    preventStealing: false
    acceptedButtons: Qt.LeftButton

    onPressed: {
        if (Window.window)
            Window.window.startSystemResize(edges)
    }
}
