import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as Controls
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui as Ui

Ui.Panel {
    id:root
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
    moduleName:"omascope.controls"
    ipcTarget:"omascope.controls"
    implicitWidth:button.implicitWidth
    implicitHeight:button.implicitHeight
    property var recordingState:({phase:"idle",seconds:0,webcam:false,size:0,settings:{capture:"fullscreen",desktop_audio:true,microphone:true,webcam:true}})
    property bool statusReady:false
    property string error:""
    property string statusError:""
    property string folderDraft:""
    property bool folderDirty:false
    property int page: 0
    onPageChanged: if (scroller) scroller.contentY = 0
    property bool testOpen:false
    property bool encodingDirty:false
    property string draftCodec:"auto"
    property string draftQuality:"high"
    property int draftFps:60
    function revealFocus(item) {
        if (!item.activeFocus || !scroller || !item.visible) return
        let point = item.mapToItem(content, 0, 0)
        if (point.y < scroller.contentY) scroller.contentY = Math.max(0, point.y)
        else if (point.y + item.height > scroller.contentY + scroller.height)
            scroller.contentY = Math.max(0, Math.min(scroller.contentHeight - scroller.height, point.y + item.height - scroller.height))
    }
    function draftEncoding() {return {codec:draftCodec,quality:draftQuality,fps:draftFps}}
    function encodingAction(name) {
        writer.command=["python3",helper,name];writer.running=true
    }
    function codecLabel(value) {return value==="av1"?"AV1":value==="hevc"?"HEVC":value==="h264"?"H.264":value}
    property string helper:"/usr/lib/omascope/control.py"
    readonly property bool capturing:recordingState.phase==="recording" || recordingState.phase==="paused"
    readonly property bool busy:recordingState.phase!=="idle"
    function duration(seconds) {return Math.floor(seconds/60).toString().padStart(2,"0")+":"+(seconds%60).toString().padStart(2,"0")}
    function action(name,arg) {
        let args=["python3",helper,name];if(arg!==undefined)args.push(String(arg))
        Quickshell.execDetached(args)
    }
    function setOption(key,value) {
        if(writer.running)return
        writer.command=["python3",helper,"set",key,JSON.stringify(value)];writer.running=true
    }
    Process {id:writer; stderr: StdioCollector { id: writeFailure } onExited:function(exitCode,exitStatus){if(exitCode!==0) root.error=writeFailure.text.trim() || "Could not save changes"; else root.error=""; if(exitCode===0){if(writer.command[2]==="set" && writer.command[3]==="folder")root.folderDirty=false;if(writer.command[2]==="apply-test" || writer.command[2]==="revert-test" || (writer.command[2]==="set" && writer.command[3]==="encoding"))root.encodingDirty=false;}if(!poll.running)poll.running=true}}
    Process {
        id:poll
        command:["python3",root.helper,"status"]
        stdout:StdioCollector {onStreamFinished: {
            try{root.recordingState=JSON.parse(text);
                if(!root.encodingDirty && root.recordingState.settings.encoding){
                    root.draftCodec=root.recordingState.settings.encoding.codec;root.draftQuality=root.recordingState.settings.encoding.quality;root.draftFps=root.recordingState.settings.encoding.fps;
                }if(!root.folderDirty)root.folderDraft=root.recordingState.settings.folder;root.statusReady=true;root.statusError="";}
            catch(e){root.statusReady=false;root.statusError="Recording status unavailable"}
        }}
    }
    Timer {interval:1000;running:true;repeat:true;triggeredOnStart:true;onTriggered:if(!poll.running)poll.running=true}
    Ui.WidgetButton {
        id:button;anchors.fill:parent;bar:root.bar
        text:root.capturing?(root.recordingState.phase==="paused"?"⏸ ":"󰑋 ")+root.duration(root.recordingState.seconds):root.recordingState.phase==="countdown"?"󰑋 …":"󰑋"
        foreground:root.busy?Commons.Color.accent:root.barForeground
        active:root.opened
        tooltipText:root.capturing?(root.recordingState.phase==="paused"?"Paused · ":"Recording · ")+root.duration(root.recordingState.seconds)+"\nClick for recording controls":"Omascope · Record your screen"
        onPressed:function(mouseButton){if(mouseButton===Qt.LeftButton)root.toggle()}
    }
    Ui.KeyboardPanel {
        id: settingsPanel
        anchorItem: button; bar: root.bar; owner: root; open: root.opened
        contentWidth: fittedContentWidth(Style.space(460))
        contentHeight: fittedContentHeight(Math.min(Style.space(640), shellContent.implicitHeight))
        focusTarget: shellContent
        ColumnLayout {
            id: shellContent
            anchors.fill: parent
            spacing: Style.space(12)
            Keys.onEscapePressed: root.close()
            RowLayout {
                Layout.fillWidth: true
                Text { textFormat: Text.PlainText; text: strings.t("ui.omascope"); font.pixelSize: Style.font.subtitle; font.bold: true; color: Commons.Color.foreground; font.family: Style.font.family; Layout.fillWidth: true }
                Ui.Button { text: strings.t("ui.close"); tooltipText: strings.t("ui.close.panel.esc"); focusable: true; onClicked: root.close() }
            }
            Text { textFormat: Text.PlainText;
                Layout.fillWidth:true;wrapMode:Text.WordWrap
                text:(root.capturing?(root.recordingState.phase==="paused"?"Paused · ":"Recording · ")+root.duration(root.recordingState.seconds):root.recordingState.phase==="countdown"?"Starting in 3 seconds · adjust your webcam now":root.recordingState.phase==="processing"?"Saving recording…":root.recordingState.phase==="testing"?"Preparing encoding test…":root.statusReady?"Ready to record · 3-second countdown":"Connecting to recorder…")
                color:Commons.Color.foreground;font.family:Style.font.family;font.pixelSize:13
            }

            Text { textFormat: Text.PlainText; Layout.fillWidth: true; visible: root.error !== "" || root.statusError !== ""; text: root.statusError || root.error; wrapMode: Text.WrapAnywhere; color: Commons.Color.accent; font.family: Style.font.family; font.pixelSize: Style.font.bodySmall }
            RowLayout {
                Layout.fillWidth: true; spacing: Style.space(4)
                Ui.Button { Layout.fillWidth: true; text: strings.t("ui.record"); selected: root.page === 0; focusable: true; bordered: true; onClicked: root.page = 0 }
                Ui.Button { Layout.fillWidth: true; text: strings.t("ui.webcam"); selected: root.page === 1; focusable: true; bordered: true; onClicked: root.page = 1 }
                Ui.Button { Layout.fillWidth: true; text: strings.t("ui.settings") + (root.encodingDirty || root.folderDirty ? " •" : ""); selected: root.page === 2; focusable: true; bordered: true; onClicked: root.page = 2 }
            }
            Flickable {
                id: scroller
                Layout.fillWidth: true; Layout.fillHeight: true
                Layout.preferredHeight: Math.min(content.implicitHeight, Style.space(440))
                clip: true; contentHeight: content.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                Controls.ScrollBar.vertical: Controls.ScrollBar { policy: scroller.contentHeight > scroller.height ? Controls.ScrollBar.AlwaysOn : Controls.ScrollBar.AsNeeded }
                ColumnLayout {
                    id: content; width: parent.width - Style.space(14); spacing: Style.space(12)
                    ColumnLayout {
                        Layout.fillWidth: true; visible: root.page === 0; spacing: Style.space(12)
                        Text { textFormat: Text.PlainText; text: strings.t("ui.capture.setup"); color: Commons.Color.foreground; font.family: Style.font.family; font.pixelSize: Style.font.body; font.bold: true }
            Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                Layout.fillWidth:true;label:strings.t("ui.capture");value:root.recordingState.settings.capture
                options:[{value:"fullscreen",label:strings.t("ui.full.screen")},{value:"region",label:strings.t("ui.choose.a.screen.or.region")}]
                enabled:!root.busy && !writer.running && root.statusReady;opacity:enabled?1:.5
                onChanged:function(value){root.setOption("capture",value)}
            }
            RowLayout {
                Layout.fillWidth:true;spacing:6
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);Layout.fillWidth:true;text:root.recordingState.settings.desktop_audio?"Computer audio · On":"Computer audio · Off";selected:root.recordingState.settings.desktop_audio;focusable:true;bordered:true;enabled:!root.busy&&!writer.running&&root.statusReady;opacity:enabled?1:.5;onClicked:root.setOption("desktop_audio",!root.recordingState.settings.desktop_audio)}
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);Layout.fillWidth:true;text:root.recordingState.settings.microphone?"Microphone · On":"Microphone · Off";selected:root.recordingState.settings.microphone;focusable:true;bordered:true;enabled:!root.busy&&!writer.running&&root.statusReady;opacity:enabled?1:.5;onClicked:root.setOption("microphone",!root.recordingState.settings.microphone)}
            }
            Ui.Toggle { onActiveFocusChanged: root.revealFocus(this);
                Layout.fillWidth:true;label:root.busy?"Webcam overlay":"Include webcam"
                description:root.busy?"Show or hide without losing position and size":"Mirrored circle with automatic face tracking"
                checked:root.busy?root.recordingState.webcam:root.recordingState.settings.webcam
                enabled:root.statusReady&&!writer.running&&(root.capturing || !root.busy);opacity:enabled?1:.5
                onClicked:root.busy?root.action("webcam"):root.setOption("webcam",!root.recordingState.settings.webcam)
            }

                        Text { textFormat: Text.PlainText; Layout.fillWidth: true; text: root.busy ? "Capture and audio settings are locked until this recording ends." : "Choose what to capture, then start. Pointer highlights and click effects are included automatically."; wrapMode: Text.WordWrap; color: Commons.Color.foreground; opacity: .65; font.family: Style.font.family; font.pixelSize: Style.font.bodySmall }
                        Ui.Button { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; text: strings.t("ui.open.recordings.folder"); bordered: true; focusable: true; onClicked: { root.close(); root.action("folder") } }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true; visible: root.page === 1; spacing: Style.space(12)
            Text { textFormat: Text.PlainText;text:strings.t("ui.webcam.position.and.size");color:Commons.Color.foreground;font.family:Style.font.family;font.bold:true;font.pixelSize:14}
            Text { textFormat: Text.PlainText;visible:!root.recordingState.webcam;Layout.fillWidth:true;wrapMode:Text.WordWrap;text:strings.t("ui.available.during.the.countdown.and.while.the.webcam.is.visible");color:Commons.Color.foreground;opacity:.6;font.family:Style.font.family;font.pixelSize:12}
            GridLayout {
                Layout.fillWidth:true;columns:3;rowSpacing:4;columnSpacing:4
                enabled:root.recordingState.webcam;opacity:enabled?1:.4
                Repeater {
                    model:[{n:7,t:"↖ Top left"},{n:8,t:"↑ Top center"},{n:9,t:"↗ Top right"},{n:4,t:"← Middle left"},{n:5,t:"• Center"},{n:6,t:"→ Middle right"},{n:1,t:"↙ Bottom left"},{n:2,t:"↓ Bottom center"},{n:3,t:"↘ Bottom right"}]
                    delegate:Ui.Button { onActiveFocusChanged: root.revealFocus(this);required property var modelData;Layout.fillWidth:true;text:modelData.t;fontSize:12;focusable:true;bordered:true;onClicked:root.action("position",modelData.n)}
                }
            }
            RowLayout {
                Layout.fillWidth:true;enabled:root.recordingState.webcam;opacity:enabled?1:.4
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);Layout.fillWidth:true;text:strings.t("ui.smaller");focusable:true;bordered:true;onClicked:root.action("smaller")}
                Text { textFormat: Text.PlainText;text:root.recordingState.size?root.recordingState.size+" px":"—";color:Commons.Color.foreground;font.family:Style.font.family;font.pixelSize:12}
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);Layout.fillWidth:true;text:strings.t("ui.larger");focusable:true;bordered:true;onClicked:root.action("larger")}
            }

                        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Commons.Color.foreground; opacity: .15 }
                        Text { textFormat: Text.PlainText; text: strings.t("ui.appearance"); color: Commons.Color.foreground; font.family: Style.font.family; font.pixelSize: Style.font.body; font.bold: true }
                        OverlaySettings { Layout.fillWidth: true; revealFocus: root.revealFocus }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true; visible: root.page === 2; spacing: Style.space(12)
                        Text { textFormat: Text.PlainText; text: strings.t("ui.video.quality"); color: Commons.Color.foreground; font.family: Style.font.family; font.pixelSize: Style.font.body; font.bold: true }
            ColumnLayout {
                Layout.fillWidth:true;spacing:6
                Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                    Layout.fillWidth:true;label:strings.t("ui.video.format");value:root.draftCodec
                    options:[{value:"auto",label:strings.t("ui.auto.best.available.hardware")},{value:"h264",label:strings.t("ui.h.264.widest.compatibility")},{value:"hevc",label:strings.t("ui.hevc.smaller.files")},{value:"av1",label:strings.t("ui.av1.best.compression")}]
                    enabled:!root.busy&&!writer.running&&root.statusReady
                    onChanged:function(value){root.draftCodec=value;root.encodingDirty=true}
                }
                RowLayout {
                    Layout.fillWidth:true
                    Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                        Layout.fillWidth:true;label:strings.t("ui.quality");value:root.draftQuality
                        options:[{value:"high",label:strings.t("ui.high")},{value:"maximum",label:strings.t("ui.maximum")},{value:"small",label:strings.t("ui.smaller.files")}]
                        enabled:!root.busy&&!writer.running&&root.statusReady
                        onChanged:function(value){root.draftQuality=value;root.encodingDirty=true}
                    }
                    Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                        Layout.fillWidth:true;label:strings.t("ui.frame.rate");value:String(root.draftFps)
                        options:[{value:"30",label:strings.t("ui.30.fps")},{value:"60",label:strings.t("ui.60.fps")}]
                        enabled:!root.busy&&!writer.running&&root.statusReady
                        onChanged:function(value){root.draftFps=Number(value);root.encodingDirty=true}
                    }
                }
                    Ui.Button { onActiveFocusChanged: root.revealFocus(this);
                        Layout.fillWidth: true; text:root.encodingDirty?"Save changes":"Saved";focusable:true;bordered:true
                        enabled:root.encodingDirty&&!root.busy&&!writer.running&&root.statusReady
                        onClicked:root.setOption("encoding",root.draftEncoding())
                    }
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);
                    Layout.fillWidth: true; text: root.testOpen ? strings.t("ui.hide.test") : strings.t("ui.show.test")
                    focusable: true; bordered: true; onClicked: root.testOpen = !root.testOpen
                }
                ColumnLayout {
                    Layout.fillWidth: true; visible: root.testOpen; spacing: Style.space(8)
                Text { textFormat: Text.PlainText;
                    Layout.fillWidth:true;wrapMode:Text.WordWrap;color:Commons.Color.foreground;opacity:.7;font.family:Style.font.family;font.pixelSize:12
                    text:strings.t("ui.test.records.your.screen.and.selected.audio.webcam.for.15.seconds.after.startup.scroll.move.windows.and.speak.resolution.and.audio.settings.stay.the.same")
                }
                RowLayout {
                    Layout.fillWidth:true
                    Ui.Button { onActiveFocusChanged: root.revealFocus(this);
                        Layout.fillWidth:true;text:strings.t("ui.record.15s.test");focusable:true;bordered:true
                        enabled:!root.busy&&!writer.running&&root.statusReady
                        onClicked:{root.encodingDirty=true;root.action("test",JSON.stringify(root.draftEncoding()))}
                    }

                }
                Text { textFormat: Text.PlainText;
                    Layout.fillWidth:true;wrapMode:Text.WordWrap;color:Commons.Color.foreground;font.family:Style.font.family;font.pixelSize:12
                    visible:!!root.recordingState.encoding
                    text:root.recordingState.encoding && root.recordingState.encoding.phase==="error"?root.recordingState.encoding.error:
                         root.recordingState.encoding && root.recordingState.encoding.codec?"Last encoder: "+root.codecLabel(root.recordingState.encoding.codec)+" · "+(root.recordingState.encoding.device==="gpu"?"Hardware":"Software"):
                         "Auto tries hardware AV1, HEVC, H.264, then software H.264."
                }
                Text { textFormat: Text.PlainText;
                    Layout.fillWidth:true;wrapMode:Text.WordWrap;color:Commons.Color.foreground;font.family:Style.font.family;font.pixelSize:12
                    visible:!!root.recordingState.test && !!root.recordingState.test.phase
                    text:{
                        let t=root.recordingState.test;if(!t)return "";
                        if(t.phase==="error")return t.error;
                        if(t.phase==="running")return "Test in progress · stops automatically after 15 seconds of capture.";
                        if(!t.report)return "";
                        let r=t.report;
                        return root.codecLabel(r.codec)+" · "+r.width+" × "+r.height+" · "+r.fps+" fps\n"+
                            r.seconds+" seconds · "+r.mb+" MB · ~"+r.mb_per_minute+" MB/min for this scene\n"+
                            "Audio: "+(r.audio.length?r.audio.join(", "):"none")+"\n"+t.warning;
                    }
                }
                RowLayout {
                    Layout.fillWidth:true;visible:!!root.recordingState.test && (root.recordingState.test.phase==="ready" || root.recordingState.test.phase==="error")
                    Ui.Button { onActiveFocusChanged: root.revealFocus(this);visible:!!root.recordingState.test && root.recordingState.test.phase==="ready";text:strings.t("ui.play.sample");focusable:true;bordered:true;onClicked:root.action("play-test")}
                    Ui.Button { onActiveFocusChanged: root.revealFocus(this);visible:!!root.recordingState.test && root.recordingState.test.phase==="ready";text:strings.t("ui.use.tested.settings");focusable:true;bordered:true;enabled:!root.busy&&!writer.running;onClicked:root.encodingAction("apply-test")}
                    Ui.Button { onActiveFocusChanged: root.revealFocus(this);text:strings.t("ui.revert.test");focusable:true;bordered:true;enabled:!root.busy&&!writer.running;onClicked:root.encodingAction("revert-test")}
                }
                Text { textFormat: Text.PlainText;
                    Layout.fillWidth:true;wrapMode:Text.WordWrap;color:Commons.Color.foreground;opacity:.6;font.family:Style.font.family;font.pixelSize:11
                    text:strings.t("ui.test.choices.are.not.saved.until.you.apply.them.samples.remain.in.your.recordings.folder.playback.is.the.quality.check.file.size.varies.with.content")
                }
                }
            }

                        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Commons.Color.foreground; opacity: .15 }
            Text { textFormat: Text.PlainText;text:strings.t("ui.recordings.folder");color:Commons.Color.foreground;font.family:Style.font.family;font.pixelSize:14;font.bold:true}
            RowLayout {
                Layout.fillWidth:true
                Ui.TextField { onActiveFocusChanged: root.revealFocus(this);
                    id:folderInput;Layout.fillWidth:true
                    text:root.folderDraft;placeholderText:strings.t("ui.path.to.recordings")
                    enabled:!root.busy&&!writer.running&&root.statusReady
                    onTextEdited:{root.folderDraft=text;root.folderDirty=true}
                    onAccepted:if(root.folderDirty)root.setOption("folder",root.folderDraft)
                }
                Ui.Button { onActiveFocusChanged: root.revealFocus(this);text:strings.t("ui.save");bordered:true;focusable:true;enabled:root.folderDirty&&!root.busy&&!writer.running;onClicked:root.setOption("folder",root.folderDraft)}
            }
            Ui.Button { onActiveFocusChanged: root.revealFocus(this);Layout.fillWidth:true;text:strings.t("ui.open.recordings.folder");focusable:true;bordered:true;onClicked:{root.close();root.action("folder")}}
            Text { textFormat: Text.PlainText;Layout.fillWidth:true;wrapMode:Text.WordWrap;text:strings.t("ui.recordings.are.organized.into.monthly.folders.changes.apply.to.your.next.recording");color:Commons.Color.foreground;opacity:.5;font.family:Style.font.family;font.pixelSize:11}
                    }
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Commons.Color.foreground; opacity: .15 }
            RowLayout {
                Layout.fillWidth:true
                Ui.Button {Layout.fillWidth:true;focusable:true;bordered:true;selected:true;text:root.capturing?"Stop & save":root.busy?"Please wait…":"Start recording";enabled:root.statusReady&&!writer.running&&(root.capturing || !root.busy);onClicked:{root.close();root.action(root.capturing?"stop":"start")}}
                Ui.Button {visible:root.capturing;focusable:true;bordered:true;text:root.recordingState.phase==="paused"?"Resume":"Pause";onClicked:root.action("pause")}
                Ui.Button {visible:root.capturing || root.recordingState.phase==="countdown";focusable:true;bordered:true;text:strings.t("ui.discard");foreground:"#ef9999";onClicked:{root.close();root.action("discard")}}
            }

            Text { textFormat: Text.PlainText; Layout.fillWidth: true; text: strings.t("ui.alt.print.stop.save.super.alt.p.pause"); color: Commons.Color.foreground; opacity: .6; font.family: Style.font.family; font.pixelSize: Style.font.bodySmall; wrapMode: Text.WordWrap }
        }
    }
}
