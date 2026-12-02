import QtQuick
import "../theme"

/*!
    Windows 11 Mica. On Windows the DWM paints the real system backdrop behind
    a translucent window and ``AppEnv.mica`` is true, so only a light scrim is
    drawn here. Elsewhere a layered wallpaper-like fallback is painted so the
    design still reads as Mica.
*/
Item {
    id: root
    clip: true

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.micaTop }
            GradientStop { position: 0.55; color: Theme.micaBase }
            GradientStop { position: 1.0; color: Theme.micaBottom }
        }
    }

    Image {
        width: parent.width * 0.95
        height: width
        x: parent.width - width * 0.58
        y: -height * 0.42
        source: AppEnv.assets + "/mica/blob_blue.png"
        fillMode: Image.PreserveAspectFit
        opacity: Theme.dark ? 0.16 : 0.48
        visible: !AppEnv.mica
        asynchronous: false
    }

    Image {
        width: parent.width * 0.8
        height: width
        x: -width * 0.34
        y: parent.height - height * 0.52
        source: AppEnv.assets + "/mica/blob_lilac.png"
        fillMode: Image.PreserveAspectFit
        opacity: Theme.dark ? 0.12 : 0.42
        visible: !AppEnv.mica
        asynchronous: false
    }

    Image {
        anchors.fill: parent
        source: AppEnv.assets + "/mica/blob_warm.png"
        fillMode: Image.PreserveAspectFit
        opacity: Theme.dark ? 0.06 : 0.14
        visible: !AppEnv.mica
        asynchronous: false
    }

    Image {
        anchors.fill: parent
        source: AppEnv.assets + "/mica/grain.png"
        fillMode: Image.Tile
        opacity: Theme.dark ? 0.28 : 0.5
        visible: !AppEnv.mica
        asynchronous: false
    }

    // A soft highlight along the top edge, like light catching the Mica layer.
    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        height: 180
        gradient: Gradient {
            GradientStop { position: 0.0; color: Theme.dark ? "#12FFFFFF" : "#66FFFFFF" }
            GradientStop { position: 1.0; color: "#00FFFFFF" }
        }
        visible: !AppEnv.mica
    }

    // Over a real DWM backdrop a scrim keeps text contrast high.
    Rectangle {
        anchors.fill: parent
        visible: AppEnv.mica
        color: Theme.dark ? "#66000000" : "#59FFFFFF"
    }
}
