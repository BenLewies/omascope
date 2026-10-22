import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id:root
    property var pointer:({visible:false,clicks:[],monitors:[]})
    property var lastLeft:null
    signal clickPulse(var click,string kind)
    function accept(data) {
        pointer=data
        if(!data.visible){lastLeft=null;return}
        for(const c of data.clicks) {
            let kind=c.button===273?"right":"left"
            if(kind==="left") {
                if(lastLeft && ((c.time-lastLeft.time)>>>0)<=400 && Math.hypot(c.x-lastLeft.x,c.y-lastLeft.y)<=12) {
                    kind="double";lastLeft=null
                } else lastLeft=c
            } else lastLeft=null
            if(data.visible)clickPulse(c,kind)
        }
    }
    Process {
        running:true
        command:["python3",Qt.resolvedUrl("state.py").toString().replace("file://",""),Quickshell.env("OMASCOPE_POINTER_PID"),Quickshell.env("OMASCOPE_POINTER_TICKS")]
        stdout:SplitParser {onRead:function(data){try{root.accept(JSON.parse(data))}catch(e){root.pointer={visible:false,clicks:[],monitors:[]}}}}
        onExited:Qt.quit()
    }
    Variants {
        model:Quickshell.screens
        PanelWindow {
            id:panel
            required property var modelData
            screen:modelData
            anchors {top:true;bottom:true;left:true;right:true}
            exclusionMode:ExclusionMode.Ignore
            color:"transparent"
            visible:root.pointer.visible
            mask:Region {}
            WlrLayershell.namespace:"omascope-pointer-highlight"
            WlrLayershell.layer:WlrLayer.Overlay
            WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
            property var monitor:root.pointer.monitors.find(m=>m.name===modelData.name)
            Canvas {
                width:64;height:64
                x:root.pointer.x-(panel.monitor?panel.monitor.x:0)-32
                y:root.pointer.y-(panel.monitor?panel.monitor.y:0)-32
                onPaint: {
                    const ctx=getContext("2d");ctx.reset()
                    const glow=ctx.createRadialGradient(32,32,4,32,32,29)
                    glow.addColorStop(0,"rgba(255,224,0,0.10)")
                    glow.addColorStop(.65,"rgba(255,224,0,0.25)")
                    glow.addColorStop(1,"rgba(255,224,0,0)")
                    ctx.fillStyle=glow;ctx.beginPath();ctx.arc(32,32,29,0,Math.PI*2);ctx.fill()
                    ctx.strokeStyle="rgba(255,224,0,0.65)";ctx.lineWidth=1.5
                    ctx.beginPath();ctx.arc(32,32,18,0,Math.PI*2);ctx.stroke()
                }
            }
            Connections {
                target:root
                function onClickPulse(click,kind) {
                    if(!panel.monitor)return
                    pulse.createObject(panel.contentItem,{cx:click.x-panel.monitor.x,cy:click.y-panel.monitor.y,kind:kind})
                }
            }
            Component {
                id:pulse
                Item {
                    id:effect
                    property real cx
                    property real cy
                    property string kind
                    property real progress:0
                    x:cx-width/2;y:cy-height/2
                    width:24+84*progress;height:width
                    opacity:1-progress
                    Rectangle {anchors.fill:parent;radius:width/2;color:"transparent";border.width:2.5;border.color:effect.kind==="right"?"#ff9e32":"#ffe600"}
                    Rectangle {anchors.centerIn:parent;width:parent.width+18;height:width;radius:width/2;color:"transparent";border.width:3;border.color:"#ffe600";visible:effect.kind==="double"}
                    Text {x:parent.width/2+25;y:parent.height/2-35;text:"R";color:"#ffbd69";font.bold:true;font.pixelSize:12;visible:effect.kind==="right"}
                    NumberAnimation on progress {from:0;to:1;duration:650;running:true;onFinished:effect.destroy()}
                }
            }
        }
    }
}
