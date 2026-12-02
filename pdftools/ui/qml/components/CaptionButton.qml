import QtQuick
import "../theme"

/*! Windows 11 style caption button (minimise / maximise / close). */
Item {
    id: root

    property string icon: "minimize"
    property bool closeButton: false

    width: 46
    height: Theme.titleBarHeight

    Rectangle {
        anchors.fill: parent
        color: mouse.containsMouse
               ? (root.closeButton ? "#C42B1C" : Theme.hover)
               : "transparent"
        Behavior on color { ColorAnimation { duration: 80 } }
    }

    Icon {
        anchors.centerIn: parent
        name: root.icon
        size: 16
        color: mouse.containsMouse && root.closeButton ? "#FFFFFF" : Theme.textSecondary
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        onClicked: {
            var w = Window.window
            if (!w)
                return
            if (root.closeButton) {
                if (w.animateClose)
                    w.animateClose()
                else
                    w.close()
            } else if (root.icon === "maximize" || root.icon === "restore") {
                if (w.toggleMaximizeAnimated)
                    w.toggleMaximizeAnimated()
            } else {
                if (w.animateMinimize)
                    w.animateMinimize()
                else
                    w.showMinimized()
            }
        }
    }
}
