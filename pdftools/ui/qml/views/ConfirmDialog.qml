import QtQuick
import "../theme"
import "../components"

/*! Small confirmation dialog for destructive or discarding actions. */
DialogShell {
    id: root

    property string context: ""

    signal confirmed()

    primaryText: "Discard changes"
    destructive: true
    showSecondary: true

    onAccepted: root.confirmed()
}
