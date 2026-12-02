pragma Singleton

import QtQuick

/*!
    Fluent design tokens for PDF Tools.

    The palette follows Windows 11 Fluent in both light and dark mode: the
    signature blue accent, neutral greys, 4/8 px radii and the 12/14/20/28 type
    ramp. ``dark`` is switched from the title bar and persisted by the bridge.
*/
QtObject {
    property bool dark: false

    // Accent -----------------------------------------------------------------
    readonly property color accent: dark ? "#4CC2FF" : "#005FB8"
    readonly property color accentHover: dark ? "#65CBFF" : "#1A6FC7"
    readonly property color accentPressed: dark ? "#3BAFE8" : "#004E96"
    readonly property color accentSoft: dark ? "#1F4CC2FF" : "#14005FB8"
    readonly property color accentSoftStrong: dark ? "#334CC2FF" : "#24005FB8"
    readonly property color accentLight: dark ? "#1B3140" : "#E8F1FB"
    readonly property color accentContrast: dark ? "#08131C" : "#FFFFFF"

    // Neutrals ---------------------------------------------------------------
    readonly property color text: dark ? "#FFFFFF" : "#1B1B1B"
    readonly property color textSecondary: dark ? "#C9C9C9" : "#5B5B5B"
    readonly property color textTertiary: dark ? "#9C9C9C" : "#8A8A8A"
    readonly property color textDisabled: dark ? "#787878" : "#9E9E9E"

    readonly property color micaBase: dark ? "#202020" : "#F3F4F7"
    readonly property color micaTop: dark ? "#282828" : "#FAFBFD"
    readonly property color micaBottom: dark ? "#191919" : "#EEF1F6"

    readonly property color surface: dark ? "#E62B2B2B" : "#F2FFFFFF"
    readonly property color surfaceSolid: dark ? "#303030" : "#FFFFFF"
    readonly property color surfaceAlt: dark ? "#B32E2E2E" : "#B3FFFFFF"
    readonly property color dialog: dark ? "#2C2C2C" : "#FCFCFC"
    readonly property color pane: dark ? "#D91F1F1F" : "#D9FFFFFF"

    readonly property color stroke: dark ? "#1FFFFFFF" : "#14000000"
    readonly property color strokeStrong: dark ? "#33FFFFFF" : "#24000000"
    readonly property color divider: dark ? "#14FFFFFF" : "#0F000000"
    readonly property color hover: dark ? "#10FFFFFF" : "#0A000000"
    readonly property color pressed: dark ? "#1FFFFFFF" : "#16000000"

    readonly property color canvas: dark ? "#161616" : "#E9ECF2"
    readonly property color canvasEdge: dark ? "#0F0F0F" : "#DDE1E9"
    readonly property color page: "#FFFFFF"

    // Semantics --------------------------------------------------------------
    readonly property color danger: dark ? "#FF99A4" : "#C42B1C"
    readonly property color dangerSolid: "#C42B1C"
    readonly property color dangerSoft: dark ? "#26FF99A4" : "#1AC42B1C"
    readonly property color success: dark ? "#6CCB5F" : "#0F7B0F"
    readonly property color successSoft: dark ? "#246CCB5F" : "#170F7B0F"
    readonly property color warning: dark ? "#FCE100" : "#9D5D00"
    readonly property color warningSoft: dark ? "#1FFCE100" : "#1A9D5D00"
    readonly property color info: accent
    readonly property color infoSoft: dark ? "#1F4CC2FF" : "#14005FB8"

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
    readonly property int durationPage: 175
    readonly property int durationPanel: 190
    readonly property int durationWindow: 220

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
