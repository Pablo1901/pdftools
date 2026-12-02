pragma Singleton

import QtQuick

/*!
    Fluent design tokens for PDF Tools.

    Values follow the Windows 11 Fluent light palette: the signature #005FB8
    accent, neutral greys, 4/8 px radii and the 12/14/20/28 type ramp.
*/
QtObject {
    // Accent -----------------------------------------------------------------
    readonly property color accent: "#005FB8"
    readonly property color accentHover: "#1A6FC7"
    readonly property color accentPressed: "#004E96"
    readonly property color accentSoft: "#14005FB8"
    readonly property color accentSoftStrong: "#24005FB8"
    readonly property color accentLight: "#E8F1FB"
    readonly property color accentContrast: "#FFFFFF"

    // Neutrals ---------------------------------------------------------------
    readonly property color text: "#1B1B1B"
    readonly property color textSecondary: "#5B5B5B"
    readonly property color textTertiary: "#8A8A8A"
    readonly property color textDisabled: "#9E9E9E"

    readonly property color micaBase: "#F3F4F7"
    readonly property color micaTop: "#FAFBFD"
    readonly property color micaBottom: "#EEF1F6"

    readonly property color surface: "#F2FFFFFF"
    readonly property color surfaceSolid: "#FFFFFF"
    readonly property color surfaceAlt: "#B3FFFFFF"
    readonly property color dialog: "#FCFCFC"
    readonly property color pane: "#D9FFFFFF"

    readonly property color stroke: "#14000000"
    readonly property color strokeStrong: "#24000000"
    readonly property color divider: "#0F000000"
    readonly property color hover: "#0A000000"
    readonly property color pressed: "#16000000"

    readonly property color canvas: "#E9ECF2"
    readonly property color canvasEdge: "#DDE1E9"
    readonly property color page: "#FFFFFF"

    // Semantics --------------------------------------------------------------
    readonly property color danger: "#C42B1C"
    readonly property color dangerSoft: "#1AC42B1C"
    readonly property color success: "#0F7B0F"
    readonly property color successSoft: "#170F7B0F"
    readonly property color warning: "#9D5D00"
    readonly property color warningSoft: "#1A9D5D00"
    readonly property color info: "#005FB8"
    readonly property color infoSoft: "#14005FB8"

    // Shape ------------------------------------------------------------------
    readonly property int radiusSmall: 4
    readonly property int radius: 7
    readonly property int radiusLarge: 11
    readonly property int radiusXLarge: 16

    readonly property int titleBarHeight: 46
    readonly property int commandBarHeight: 54
    readonly property int statusBarHeight: 28
    readonly property int controlHeight: 32

    // Type -------------------------------------------------------------------
    property string fontFamily: "Inter"
    readonly property int sizeCaption: 10
    readonly property int sizeSmall: 11
    readonly property int sizeBody: 12
    readonly property int sizeBodyLarge: 13
    readonly property int sizeSubtitle: 15
    readonly property int sizeTitle: 20
    readonly property int sizeDisplay: 34
    readonly property int sizeHero: 44

    readonly property int durationFast: 90
    readonly property int duration: 140

    function alpha(c, a) {
        return Qt.rgba(c.r, c.g, c.b, a)
    }

    function mix(a, b, t) {
        return Qt.rgba(a.r + (b.r - a.r) * t,
                       a.g + (b.g - a.g) * t,
                       a.b + (b.b - a.b) * t,
                       a.a + (b.a - a.a) * t)
    }

    function lighten(c, t) {
        return mix(c, "#FFFFFF", t)
    }

    function darken(c, t) {
        return mix(c, "#000000", t)
    }

    function _byte(v) {
        var s = Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16)
        return s.length < 2 ? "0" + s : s
    }

    function hex(c) {
        return "#" + _byte(c.r) + _byte(c.g) + _byte(c.b)
    }

    function hexA(c) {
        return "#" + _byte(c.a) + _byte(c.r) + _byte(c.g) + _byte(c.b)
    }
}
