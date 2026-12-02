import QtQuick
import QtQuick.Layouts
import "../theme"

/*! Translucent Fluent card with a title and free-form content. */
Rectangle {
    id: root

    property string title: ""
    property string hint: ""
    property string icon: ""
    default property alias content: body.data

    Layout.fillWidth: true
    implicitHeight: outer.implicitHeight + 30
    radius: Theme.radiusLarge
    color: Theme.surface
    border.width: 1
    border.color: Theme.stroke

    ColumnLayout {
        id: outer
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 15
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            spacing: 7

            Icon {
                visible: root.icon !== ""
                name: root.icon
                size: 14
                color: Theme.textSecondary
            }
            Text {
                text: root.title
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeSmall
                font.weight: Font.DemiBold
                Layout.fillWidth: true
                elide: Text.ElideRight
            }
            Text {
                visible: root.hint !== ""
                text: root.hint
                color: Theme.textTertiary
                font.family: Theme.fontFamily
                font.pixelSize: Theme.sizeCaption
                elide: Text.ElideRight
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            spacing: 10
        }
    }
}
