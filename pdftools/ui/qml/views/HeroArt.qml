import QtQuick
import QtQuick.Shapes
import "../theme"
import "../components"

/*! Composed, hand-drawn illustration of a signed PDF and its tools. */
Item {
    id: root

    implicitWidth: 420
    implicitHeight: 240
    width: 420
    height: 240

    Rectangle {
        width: 230
        height: 230
        radius: 115
        color: "#1C2E86E8"
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: 18
        anchors.verticalCenterOffset: 4
    }

    // Back sheet
    Rectangle {
        x: 106
        y: 20
        width: 150
        height: 196
        radius: 10
        color: "#F2F7FE"
        border.width: 1
        border.color: "#2A005FB8"
        rotation: -9
        transformOrigin: Item.Center
    }

    // Front sheet
    Item {
        id: sheet
        x: 132
        y: 12
        width: 168
        height: 212
        rotation: 3
        transformOrigin: Item.Center

        Rectangle {
            x: 4
            y: 7
            width: parent.width
            height: parent.height
            radius: 10
            color: "#22001B3A"
        }

        Rectangle {
            anchors.fill: parent
            radius: 10
            color: "#FFFFFF"
            border.width: 1
            border.color: "#1F000000"
            clip: true

            Rectangle {
                x: 18
                y: 18
                width: 34
                height: 9
                radius: 3
                color: "#E5484D"
            }
            Text {
                x: 56
                y: 14
                text: "PDF"
                color: "#C42B1C"
                font.family: Theme.fontFamily
                font.pixelSize: 10
                font.weight: Font.Bold
                font.letterSpacing: 1
            }

            Rectangle { x: 18; y: 42; width: 118; height: 7; radius: 3.5; color: "#D8E4F2" }
            Rectangle { x: 18; y: 56; width: 96; height: 6; radius: 3; color: "#E5ECF5" }
            Rectangle { x: 18; y: 69; width: 108; height: 6; radius: 3; color: "#E5ECF5" }

            Rectangle {
                x: 18
                y: 86
                width: 132
                height: 62
                radius: 6
                color: "#EEF4FB"
                Icon {
                    anchors.centerIn: parent
                    name: "image"
                    size: 20
                    color: "#9BB7D6"
                }
            }

            Rectangle { x: 18; y: 158; width: 100; height: 6; radius: 3; color: "#E5ECF5" }
            Rectangle { x: 18; y: 171; width: 74; height: 6; radius: 3; color: "#E5ECF5" }

            Shape {
                x: 26
                y: 182
                width: 104
                height: 22
                ShapePath {
                    strokeColor: "#D33A47"
                    strokeWidth: 2.4
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    joinStyle: ShapePath.RoundJoin
                    PathSvg { path: "M2 16C10 6 15 19 23 12S35 2 43 11 54 18 64 7 76 13 90 5" }
                }
            }

            Rectangle {
                x: 18
                y: 96
                width: 86
                height: 12
                radius: 3
                color: "#B3FFE07A"
                rotation: -2
            }
        }
    }

    // Floating toolbar
    Rectangle {
        x: 44
        y: 168
        width: 160
        height: 40
        radius: 20
        color: Theme.dialog
        border.width: 1
        border.color: Theme.stroke

        Row {
            anchors.centerIn: parent
            spacing: 11
            Icon { name: "cursor"; size: 16; color: Theme.accent }
            Icon { name: "text"; size: 16; color: Theme.textSecondary }
            Icon { name: "pen"; size: 16; color: Theme.textSecondary }
            Icon { name: "highlight"; size: 16; color: Theme.textSecondary }
            Icon { name: "signature"; size: 16; color: Theme.textSecondary }
        }
    }

    // Signed chip
    Rectangle {
        x: 288
        y: 174
        width: 98
        height: 34
        radius: 17
        color: Theme.accent
        Icon {
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            name: "check"
            size: 12
            color: Theme.accentContrast
            strokeWidth: 2
        }
        Text {
            x: 30
            anchors.verticalCenter: parent.verticalCenter
            text: "Signed"
            color: Theme.accentContrast
            font.family: Theme.fontFamily
            font.pixelSize: 11
            font.weight: Font.DemiBold
        }
    }

    // Tinted accent dots
    Rectangle { x: 78; y: 50; width: 8; height: 8; radius: 4; color: "#5BA7F0" }
    Rectangle { x: 344; y: 96; width: 6; height: 6; radius: 3; color: "#8FBFF0" }
    Rectangle { x: 316; y: 44; width: 5; height: 5; radius: 2.5; color: "#B7D3EE" }
}
