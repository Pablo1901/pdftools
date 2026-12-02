import QtQuick
import QtQuick.Shapes
import "../theme"
import "IconPaths.js" as Glyphs

/*! A crisp Fluent line icon on a 24x24 grid. */
Item {
    id: root

    property string name: "file"
    property color color: Theme.text
    property real size: 20
    property real strokeWidth: 1.6
    property bool filled: false

    implicitWidth: size
    implicitHeight: size
    width: size
    height: size

    Shape {
        width: 24
        height: 24
        scale: root.size / 24
        transformOrigin: Item.TopLeft
        antialiasing: true
        preferredRendererType: Shape.GeometryRenderer

        ShapePath {
            strokeColor: root.filled ? "transparent" : root.color
            fillColor: root.filled ? root.color : "transparent"
            strokeWidth: root.strokeWidth
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg {
                path: Glyphs.get(root.name)
            }
        }
    }
}
