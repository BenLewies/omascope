import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui as Ui

Ui.Panel {
    id:root
    moduleName:"omascope.controls"
    ipcTarget:"omascope.controls"
    implicitWidth:button.implicitWidth
    implicitHeight:button.implicitHeight
    property var state:({phase:"idle",seconds:0,webcam:false,size:0,settings:{capture:"fullscreen",desktop_audio:true,microphone:true,webcam:true}})
    property bool statusReady:false
    property string error:""
    property string folderDraft:""
    property bool folderDirty:false
    property string helper:"/usr/lib/omascope/control.py"
    readonly property bool capturing:state.phase==="recording" || state.phase==="paused"
    readonly property bool busy:state.phase!=="idle"
    function duration(seconds) {return Math.floor(seconds/60).toString().padStart(2,"0")+":"+(seconds%60).toString().padStart(2,"0")}
    function action(name,arg) {
        let args=["python3",helper,name];if(arg!==undefined)args.push(String(arg))
        Quickshell.execDetached(args)
    }
    function setOption(key,value) {
        if(writer.running)return
        writer.command=["python3",helper,"set",key,JSON.stringify(value)];writer.running=true
    }
    Process {id:writer;onExited:function(exitCode,exitStatus){if(exitCode===0)root.folderDirty=false;if(!poll.running)poll.running=true}}
    Process {
        id:poll
        command:["python3",root.helper,"status"]
        stdout:StdioCollector {onStreamFinished: {
            try{root.state=JSON.parse(text);if(!root.folderDirty)root.folderDraft=root.state.settings.folder;root.statusReady=true;root.error=""}
            catch(e){root.statusReady=false;root.error="Recording status unavailable"}
        }}
    }
    Timer {interval:1000;running:true;repeat:true;triggeredOnStart:true;onTriggered:if(!poll.running)poll.running=true}
    Ui.WidgetButton {
        id:button;anchors.fill:parent;bar:root.bar
        text:root.capturing?(root.state.phase==="paused"?"⏸ ":"󰑋 ")+root.duration(root.state.seconds):root.state.phase==="countdown"?"󰑋 …":"󰑋"
        foreground:root.busy?"#ef7777":root.barForeground
        active:root.opened
        tooltipText:root.capturing?(root.state.phase==="paused"?"Paused · ":"Recording · ")+root.duration(root.state.seconds)+"\nClick for recording controls":"Omascope settings"
        onPressed:function(mouseButton){if(mouseButton===Qt.LeftButton)root.toggle()}
    }
    Ui.KeyboardPanel {
        anchorItem:button;bar:root.bar;owner:root;open:root.opened
        contentWidth:Style.space(420)
        contentHeight:content.implicitHeight + 2 * padding + 4
        focusTarget:content
        ColumnLayout {
            id:content;width:parent.width;spacing:8
            Keys.onEscapePressed:root.close()
            Text {text:"Omascope";color:Color.foreground;font.family:Style.font.family;font.pixelSize:20;font.bold:true}
            Text {
                Layout.fillWidth:true;wrapMode:Text.WordWrap
                text:root.error || (root.capturing?(root.state.phase==="paused"?"Paused · ":"Recording · ")+root.duration(root.state.seconds):root.state.phase==="countdown"?"Starting in 3 seconds · adjust your webcam now":"Ready · 3-second countdown before capture")
                color:root.busy?"#ef9999":Color.foreground;font.family:Style.font.family;font.pixelSize:13
            }
            Ui.Dropdown {
                Layout.fillWidth:true;label:"Capture";value:root.state.settings.capture
                options:[{value:"fullscreen",label:"Full screen"},{value:"region",label:"Choose a screen or region"}]
                enabled:!root.busy && !writer.running && root.statusReady;opacity:enabled?1:.5
                onChanged:function(value){root.setOption("capture",value)}
            }
            RowLayout {
                Layout.fillWidth:true;spacing:6
                Ui.Button {Layout.fillWidth:true;text:"Computer audio";selected:root.state.settings.desktop_audio;focusable:true;bordered:true;enabled:!root.busy&&!writer.running&&root.statusReady;opacity:enabled?1:.5;onClicked:root.setOption("desktop_audio",!root.state.settings.desktop_audio)}
                Ui.Button {Layout.fillWidth:true;text:"Microphone";selected:root.state.settings.microphone;focusable:true;bordered:true;enabled:!root.busy&&!writer.running&&root.statusReady;opacity:enabled?1:.5;onClicked:root.setOption("microphone",!root.state.settings.microphone)}
            }
            Ui.Toggle {
                Layout.fillWidth:true;label:root.busy?"Webcam overlay":"Include webcam"
                description:root.busy?"Show or hide without losing position and size":"Mirrored circle with automatic face tracking"
                checked:root.busy?root.state.webcam:root.state.settings.webcam
                enabled:root.statusReady&&!writer.running&&root.state.phase!=="countdown";opacity:enabled?1:.5
                onClicked:root.busy?root.action("webcam"):root.setOption("webcam",!root.state.settings.webcam)
            }
            RowLayout {
                Layout.fillWidth:true
                Ui.Button {Layout.fillWidth:true;focusable:true;bordered:true;selected:true;text:root.capturing?"Stop and save":"Start recording";enabled:root.statusReady&&!writer.running&&root.state.phase!=="countdown";onClicked:{root.close();root.action(root.capturing?"stop":"start")}}
                Ui.Button {visible:root.capturing;focusable:true;bordered:true;text:root.state.phase==="paused"?"Resume":"Pause";onClicked:root.action("pause")}
                Ui.Button {visible:root.busy;focusable:true;bordered:true;text:"Discard…";foreground:"#ef9999";onClicked:{root.close();root.action("discard")}}
            }
            Rectangle {Layout.fillWidth:true;height:1;color:Color.foreground;opacity:.2}
            Text {text:"Webcam position and size";color:Color.foreground;font.family:Style.font.family;font.bold:true;font.pixelSize:14}
            Text {visible:!root.state.webcam;Layout.fillWidth:true;wrapMode:Text.WordWrap;text:"Available during the countdown and while the webcam is visible.";color:Color.foreground;opacity:.6;font.family:Style.font.family;font.pixelSize:12}
            GridLayout {
                Layout.fillWidth:true;columns:3;rowSpacing:4;columnSpacing:4
                enabled:root.state.webcam;opacity:enabled?1:.4
                Repeater {
                    model:[{n:7,t:"↖ Top left"},{n:8,t:"↑ Top center"},{n:9,t:"↗ Top right"},{n:4,t:"← Middle left"},{n:5,t:"• Center"},{n:6,t:"→ Middle right"},{n:1,t:"↙ Bottom left"},{n:2,t:"↓ Bottom center"},{n:3,t:"↘ Bottom right"}]
                    delegate:Ui.Button {required property var modelData;Layout.fillWidth:true;text:modelData.t;fontSize:12;focusable:true;bordered:true;onClicked:root.action("position",modelData.n)}
                }
            }
            RowLayout {
                Layout.fillWidth:true;enabled:root.state.webcam;opacity:enabled?1:.4
                Ui.Button {Layout.fillWidth:true;text:"− Smaller";focusable:true;bordered:true;onClicked:root.action("smaller")}
                Text {text:root.state.size?root.state.size+" px":"—";color:Color.foreground;font.family:Style.font.family;font.pixelSize:12}
                Ui.Button {Layout.fillWidth:true;text:"+ Larger";focusable:true;bordered:true;onClicked:root.action("larger")}
            }
            Text {Layout.fillWidth:true;wrapMode:Text.WordWrap;text:"Yellow pointer halo and click effects are automatic.\nAlt + Print: stop/save · Super + Alt + P: pause/resume\nSuper + Alt + X: discard";color:Color.foreground;opacity:.65;font.family:Style.font.family;font.pixelSize:12}
            Text {text:"Recordings folder";color:Color.foreground;font.family:Style.font.family;font.pixelSize:14;font.bold:true}
            RowLayout {
                Layout.fillWidth:true
                Ui.TextField {
                    id:folderInput;Layout.fillWidth:true
                    text:root.folderDraft;placeholderText:"/path/to/recordings"
                    enabled:!root.busy&&!writer.running&&root.statusReady
                    onTextEdited:{root.folderDraft=text;root.folderDirty=true}
                    onAccepted:if(root.folderDirty)root.setOption("folder",root.folderDraft)
                }
                Ui.Button {text:"Save";bordered:true;focusable:true;enabled:root.folderDirty&&!root.busy&&!writer.running;onClicked:root.setOption("folder",root.folderDraft)}
            }
            Text {Layout.fillWidth:true;wrapMode:Text.WrapAnywhere;text:root.state.settings.folder || "";color:Color.foreground;opacity:.65;font.family:Style.font.family;font.pixelSize:11}
            Ui.Button {Layout.fillWidth:true;text:"Open recordings folder";focusable:true;bordered:true;onClicked:{root.close();root.action("folder")}}
            Text {Layout.fillWidth:true;wrapMode:Text.WrapAnywhere;text:"Monthly subfolders: 2026-10 (October 2026). Changes apply to new recordings.";color:Color.foreground;opacity:.5;font.family:Style.font.family;font.pixelSize:11}
        }
    }
}
