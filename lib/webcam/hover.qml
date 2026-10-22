import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import "HoverLayout.js" as HoverLayout

ShellRoot {
  id: root
  property var state: ({ hovered: false, present: false })
  property bool shown: false
  property bool hovering: state.hovered === true
  onHoveringChanged: {
    if (hovering) delay.restart()
    else { delay.stop(); shown = false }
  }
  Timer { id: delay; interval: 350; onTriggered: root.shown = root.hovering }

  Process {
    running: true
    command: ["python3", Qt.resolvedUrl("hover_state.py").toString().replace("file://", "")]
    stdout: SplitParser {
      onRead: function(data) {
        try { root.state = JSON.parse(data) } catch (e) { root.shown = false }
      }
    }
    onExited: Qt.quit()
  }

  Variants {
    model: Quickshell.screens
    PanelWindow {
      id: panel
      required property var modelData
      screen: modelData
      visible: root.shown && root.state.present && root.state.screen === modelData.name
      anchors { top: true; bottom: true; left: true; right: true }
      color: "transparent"
      exclusionMode: ExclusionMode.Ignore
      WlrLayershell.namespace: "webcam-shortcut-reference"
      WlrLayershell.layer: WlrLayer.Overlay
      WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
      // Read-only help: never intercept dragging or clicks on the webcam.
      mask: Region {}

      Rectangle {
        id: card
        property var position: HoverLayout.placement(root.state, width, height)
        x: position.x; y: position.y
        width: Math.min(450, panel.width-24)
        height: contents.implicitHeight+32
        color: "#0b1021"
        border.color: "#efbc99"
        border.width: 1
        radius: 10

        ColumnLayout {
          id: contents
          anchors { top: parent.top; left: parent.left; right: parent.right; margins: 16 }
          spacing: 12
          Text {
            text: "Omascope Webcam shortcuts"
            font.family: "Liberation Sans"; font.pixelSize: 19; font.bold: true
            color: "#f5e5d8"
          }
          Repeater {
            model: [
              { label: "Move", keys: "Super + drag" },
              { label: "Smaller / larger", keys: "Super + Alt + [ / ]" },
              { label: "Webcam on / off", keys: "Super + Alt + W" },
              { label: "Pause / resume", keys: "Super + Alt + P" },
              { label: "Stop and save", keys: "Alt + Print" },
              { label: "Cancel / discard", keys: "Super + Alt + X · confirm" }
            ]
            delegate: RowLayout {
              required property var modelData
              Layout.fillWidth: true
              Text {
                text: modelData.label; color: "#d4c7bd"
                font.family: "Liberation Sans"; font.pixelSize: 15
                Layout.fillWidth: true
              }
              Text {
                text: modelData.keys; color: "#f3c2a1"
                font.family: "Liberation Sans"; font.pixelSize: 15
              }
            }
          }
          Rectangle { Layout.fillWidth: true; height: 1; color: "#414052" }
          Text {
            text: "Position · Super + Alt + numpad"
            font.family: "Liberation Sans"; font.pixelSize: 15; font.bold: true
            color: "#f5e5d8"
          }
          GridLayout {
            Layout.fillWidth: true
            columns: 3; columnSpacing: 6; rowSpacing: 6
            Repeater {
              model: ["7  Top-left", "8  Top-center", "9  Top-right",
                      "4  Middle-left", "5  Center", "6  Middle-right",
                      "1  Bottom-left", "2  Bottom-center", "3  Bottom-right"]
              delegate: Rectangle {
                required property string modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 132; Layout.preferredHeight: 34
                radius: 4; color: "#20243a"
                Text {
                  anchors.centerIn: parent; text: parent.modelData
                  font.family: "Liberation Sans"; font.pixelSize: 14
                  color: "#f3c2a1"
                }
              }
            }
          }
        }
      }
    }
  }
}
