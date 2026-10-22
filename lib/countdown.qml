import QtQuick
import Quickshell
import Quickshell.Wayland

ShellRoot {
    id: root
    property var area: JSON.parse(Quickshell.env("OMASCOPE_COUNTDOWN_AREA"))
    property int number: 3
    property real pulse: 0
    SequentialAnimation on pulse {
        loops: 3
        NumberAnimation { from: 0; to: 1; duration: 160 }
        PauseAnimation { duration: 540 }
        NumberAnimation { from: 1; to: 0; duration: 180 }
        PauseAnimation { duration: 120 }
        ScriptAction { script: root.number-- }
        onFinished: Qt.quit()
    }
    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: panel
            required property var modelData
            property var monitor: root.area.monitors.find(m => m.name === modelData.name)
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            color: "transparent"
            mask: Region {}
            WlrLayershell.namespace: "omascope-countdown"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            Text {
                x: root.area.x + root.area.width / 2 - (panel.monitor ? panel.monitor.x : 0) - width / 2
                y: root.area.y + root.area.height / 2 - (panel.monitor ? panel.monitor.y : 0) - height / 2
                text: Math.max(1, root.number)
                font.pixelSize: Math.min(320, root.area.width * .65, root.area.height * .65)
                font.bold: true
                color: "white"
                style: Text.Outline
                styleColor: "#202020"
                opacity: root.pulse
                scale: .85 + root.pulse * .15
            }
        }
    }
}
