import QtQuick
import "Brand.js" as Brand
import QtQuick.Layouts
import QtQuick.Controls as Controls
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui as Ui

Ui.Panel {
    id: root
    Commons.Translations {
        id: strings
        directory: Qt.resolvedUrl("i18n")
    }
    moduleName: "omascope.controls"
    ipcTarget: "omascope.controls"
    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight
    property var recordingState: ({
            phase: "idle",
            seconds: 0,
            webcam: false,
            size: 0,
            settings: {
                capture: "fullscreen",
                desktop_audio: true,
                microphone: true,
                webcam: true
            }
        })
    property bool statusReady: false
    property string error: ""
    property string statusError: ""
    property string folderDraft: ""
    property bool folderDirty: false
    property int page: 0
    onPageChanged: if (scroller)
        scroller.contentY = 0
    property bool testOpen: false
    property bool advancedOpen: false
    readonly property color accent: Brand.amber
    onOpenedChanged: if (opened && !encodingDirty && !folderDirty)
        page = 0
    property bool encodingDirty: false
    property string draftCodec: "auto"
    property string draftQuality: "high"
    property int draftFps: 60
    function revealFocus(item) {
        if (!item.activeFocus || !scroller || !item.visible)
            return;
        let point = item.mapToItem(content, 0, 0);
        if (point.y < scroller.contentY)
            scroller.contentY = Math.max(0, point.y);
        else if (point.y + item.height > scroller.contentY + scroller.height)
            scroller.contentY = Math.max(0, Math.min(scroller.contentHeight - scroller.height, point.y + item.height - scroller.height));
    }
    function draftEncoding() {
        return {
            codec: draftCodec,
            quality: draftQuality,
            fps: draftFps
        };
    }
    function encodingAction(name) {
        writer.command = ["python3", helper, name];
        writer.running = true;
    }
    function codecLabel(value) {
        return value === "av1" ? "AV1" : value === "hevc" ? "HEVC" : value === "h264" ? "H.264" : value;
    }
    property string helper: "/usr/lib/omascope/control.py"
    readonly property bool capturing: recordingState.phase === "recording" || recordingState.phase === "paused"
    readonly property bool busy: recordingState.phase !== "idle"
    function duration(seconds) {
        return Math.floor(seconds / 60).toString().padStart(2, "0") + ":" + (seconds % 60).toString().padStart(2, "0");
    }
    function action(name, arg) {
        let args = ["python3", helper, name];
        if (arg !== undefined)
            args.push(String(arg));
        Quickshell.execDetached(args);
    }
    function setOption(key, value) {
        if (writer.running)
            return;
        writer.command = ["python3", helper, "set", key, JSON.stringify(value)];
        writer.running = true;
    }
    Process {
        id: writer
        stderr: StdioCollector {
            id: writeFailure
        }
        onExited: function (exitCode, exitStatus) {
            if (exitCode !== 0)
                root.error = writeFailure.text.trim() || "Could not save changes";
            else
                root.error = "";
            if (exitCode === 0) {
                if (writer.command[2] === "set" && writer.command[3] === "folder")
                    root.folderDirty = false;
                if (writer.command[2] === "apply-test" || writer.command[2] === "revert-test" || (writer.command[2] === "set" && writer.command[3] === "encoding"))
                    root.encodingDirty = false;
            }
            if (!poll.running)
                poll.running = true;
        }
    }
    Process {
        id: poll
        command: ["python3", root.helper, "status"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.recordingState = JSON.parse(text);
                    if (!root.encodingDirty && root.recordingState.settings.encoding) {
                        root.draftCodec = root.recordingState.settings.encoding.codec;
                        root.draftQuality = root.recordingState.settings.encoding.quality;
                        root.draftFps = root.recordingState.settings.encoding.fps;
                    }
                    if (!root.folderDirty)
                        root.folderDraft = root.recordingState.settings.folder;
                    root.statusReady = true;
                    root.statusError = "";
                } catch (e) {
                    root.statusReady = false;
                    root.statusError = "Recording status unavailable";
                }
            }
        }
    }
    Timer {
        interval: 1000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: if (!poll.running)
            poll.running = true
    }
    Ui.WidgetButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        text: ""
        labelVisible: false
        hasVisualContent: true
        fixedWidth: vertical ? barSize : barMark.implicitWidth + Style.space(18)
        fixedHeight: vertical ? barSize : -1
        tooltipText: root.capturing ? (root.recordingState.phase === "paused" ? strings.t("ux.paused") : strings.t("ux.recording")) + " · " + root.duration(root.recordingState.seconds) : strings.t("ux.tooltip")
        Row {
            id: barMark
            anchors.centerIn: parent
            spacing: Style.space(7)
            BrandLogo {
                width: Style.space(23)
                height: width
                anchors.verticalCenter: parent.verticalCenter
            }
            ToolIcon {
                visible: root.busy
                kind: root.recordingState.phase === "paused" ? "pause" : "record"
                color: root.recordingState.phase === "paused" ? Brand.amber : Brand.recording
                width: Style.space(15)
                height: width
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                visible: root.capturing && !button.vertical
                text: root.duration(root.recordingState.seconds)
                textFormat: Text.PlainText
                color: root.accent
                font.family: "monospace"
                font.pixelSize: Style.font.bodySmall
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        onPressed: function (mouseButton) {
            if (mouseButton === Qt.LeftButton)
                root.toggle();
        }
    }
    Ui.KeyboardPanel {
        id: settingsPanel
        borderSpec: Commons.Border.flat(Brand.amber, Style.space(1))
        anchorItem: button
        bar: root.bar
        owner: root
        open: root.opened
        padding: 0
        contentWidth: fittedContentWidth(Style.space(420))
        contentHeight: fittedContentHeight(Math.min(Style.space(720), shellContent.implicitHeight))
        focusTarget: shellContent
        Rectangle {
            anchors.fill: parent
            color: Commons.Color.popups.background
        }
        ColumnLayout {
            id: shellContent
            anchors.fill: parent
            spacing: 0
            Keys.onEscapePressed: {
                if (root.page !== 0)
                    root.page = 0;
                else
                    root.close();
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: Style.space(96)
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop {
                        position: 0
                        color: Qt.tint(Brand.charcoal, Qt.rgba(root.accent.r, root.accent.g, root.accent.b, .16))
                    }
                    GradientStop {
                        position: 1
                        color: Brand.charcoal
                    }
                }
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: Style.space(22)
                    spacing: Style.space(13)
                    Rectangle {
                        Layout.preferredWidth: Style.space(44)
                        Layout.preferredHeight: Style.space(44)
                        radius: Style.space(12)
                        color: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, .12)
                        BrandLogo {
                            anchors.centerIn: parent
                            width: Style.space(32)
                            height: width
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: Style.space(4)
                        Text {
                            text: "Omascope"
                            textFormat: Text.PlainText
                            color: Brand.ivory
                            font.pixelSize: Style.space(23)
                            font.bold: true
                        }
                        Text {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: strings.t("ux.tagline")
                            textFormat: Text.PlainText
                            color: Brand.ivory
                            opacity: .85
                            font.pixelSize: Style.font.bodySmall
                        }
                    }
                    Ui.Button {
                        accent: Brand.amber
                        foreground: Brand.ivory
                        text: "×"
                        fontSize: Style.space(22)
                        focusable: true
                        tooltipText: strings.t("ui.close.panel.esc")
                        Accessible.name: strings.t("ui.close")
                        onClicked: root.close()
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.margins: Style.space(22)
                Layout.bottomMargin: Style.space(16)
                spacing: Style.space(10)
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Style.space(8)
                    Rectangle {
                        width: Style.space(7)
                        height: width
                        radius: width / 2
                        color: root.statusReady ? root.accent : Commons.Color.foreground
                        opacity: root.statusReady ? 1 : .4
                    }
                    Text {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        color: Commons.Color.foreground
                        font.pixelSize: Style.font.body
                        font.bold: true
                        text: !root.statusReady ? strings.t("ux.connecting") : strings.t("ux." + root.recordingState.phase)
                    }
                    Text {
                        visible: root.capturing
                        text: root.duration(root.recordingState.seconds)
                        textFormat: Text.PlainText
                        color: root.accent
                        font.family: "monospace"
                        font.pixelSize: Style.space(30)
                    }
                }
                Text {
                    Layout.fillWidth: true
                    visible: !!root.error || !!root.statusError
                    text: root.statusError || root.error
                    textFormat: Text.PlainText
                    wrapMode: Text.WrapAnywhere
                    color: root.accent
                    font.pixelSize: Style.font.bodySmall
                }
                RowLayout {
                    Layout.fillWidth: true
                    visible: root.page !== 0
                    Ui.Button {
                        accent: Brand.amber
                        text: "‹ " + strings.t("ui.record")
                        focusable: true
                        onClicked: root.page = 0
                    }
                    Text {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignRight
                        text: strings.t(root.page === 1 ? "ui.webcam" : "ui.settings")
                        textFormat: Text.PlainText
                        color: Commons.Color.foreground
                        font.pixelSize: Style.font.body
                        font.bold: true
                    }
                }
            }
            Flickable {
                id: scroller
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.leftMargin: Style.space(22)
                Layout.rightMargin: Style.space(22)
                Layout.preferredHeight: Math.min(content.implicitHeight, Style.space(340))
                clip: true
                contentHeight: content.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                Controls.ScrollBar.vertical: Controls.ScrollBar {
                    policy: scroller.contentHeight > scroller.height ? Controls.ScrollBar.AlwaysOn : Controls.ScrollBar.AsNeeded
                }
                ColumnLayout {
                    id: content
                    width: parent.width - (root.page === 0 ? 0 : Style.space(14))
                    spacing: Style.space(12)
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: root.page === 0
                        spacing: Style.space(12)
                        Ui.Dropdown {
                            Layout.minimumWidth: 0
                            onActiveFocusChanged: root.revealFocus(this)
                            Layout.fillWidth: true
                            label: strings.t("ux.capture")
                            value: root.recordingState.settings.capture
                            options: [
                                {
                                    value: "fullscreen",
                                    label: strings.t("ui.full.screen")
                                },
                                {
                                    value: "region",
                                    label: strings.t("ux.region")
                                }
                            ]
                            enabled: !root.busy && !writer.running && root.statusReady
                            onChanged: value => root.setOption("capture", value)
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: Style.space(8)
                            Repeater {
                                model: [
                                    {
                                        key: "desktop_audio",
                                        title: "ux.sound",
                                        detail: "ux.sound.detail",
                                        icon: "speaker"
                                    },
                                    {
                                        key: "microphone",
                                        title: "ux.mic",
                                        detail: "ux.mic.detail",
                                        icon: "mic"
                                    },
                                    {
                                        key: "webcam",
                                        title: "ux.camera",
                                        detail: "ux.camera.detail",
                                        icon: "camera"
                                    }
                                ]
                                delegate: ToolbarButton {
                                    onActiveFocusChanged: root.revealFocus(this)
                                    required property var modelData
                                    Layout.fillWidth: true
                                    implicitHeight: Style.space(76)
                                    kind: modelData.icon
                                    label: strings.t(modelData.title)
                                    selected: modelData.key === "webcam" && root.busy ? root.recordingState.webcam : !!root.recordingState.settings[modelData.key]
                                    description: strings.t(modelData.detail) + " · " + strings.t(selected ? "ux.on" : "ux.off")
                                    Accessible.role: Accessible.CheckBox
                                    Accessible.checkable: true
                                    Accessible.checked: selected
                                    foreground: selected ? root.accent : Commons.Color.foreground
                                    background: Qt.rgba(foreground.r, foreground.g, foreground.b, selected ? .12 : .025)
                                    enabled: root.statusReady && !writer.running && (!root.busy || (modelData.key === "webcam" && root.capturing))
                                    Rectangle {
                                        anchors.top: parent.top
                                        anchors.right: parent.right
                                        anchors.margins: Style.space(6)
                                        width: Style.space(5)
                                        height: width
                                        radius: width / 2
                                        color: root.accent
                                        visible: parent.selected
                                    }
                                    onClicked: {
                                        if (modelData.key === "webcam" && root.capturing)
                                            root.action("webcam");
                                        else
                                            root.setOption(modelData.key, !root.recordingState.settings[modelData.key]);
                                    }
                                }
                            }
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: root.page === 1
                        spacing: Style.space(12)
                        Text {
                            textFormat: Text.PlainText
                            text: strings.t("ui.webcam.position.and.size")
                            color: Commons.Color.foreground
                            font.family: Style.font.family
                            font.bold: true
                            font.pixelSize: 14
                        }
                        Text {
                            textFormat: Text.PlainText
                            visible: !root.recordingState.webcam
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: strings.t("ui.available.during.the.countdown.and.while.the.webcam.is.visible")
                            color: Commons.Color.foreground
                            opacity: .6
                            font.family: Style.font.family
                            font.pixelSize: 12
                        }
                        GridLayout {
                            Layout.fillWidth: true
                            columns: 3
                            rowSpacing: 4
                            columnSpacing: 4
                            enabled: root.recordingState.webcam
                            opacity: enabled ? 1 : .4
                            Repeater {
                                model: [
                                    {
                                        n: 7,
                                        t: "↖",
                                        label: "Top left"
                                    },
                                    {
                                        n: 8,
                                        t: "↑",
                                        label: "Top center"
                                    },
                                    {
                                        n: 9,
                                        t: "↗",
                                        label: "Top right"
                                    },
                                    {
                                        n: 4,
                                        t: "←",
                                        label: "Middle left"
                                    },
                                    {
                                        n: 5,
                                        t: "•",
                                        label: "Center"
                                    },
                                    {
                                        n: 6,
                                        t: "→",
                                        label: "Middle right"
                                    },
                                    {
                                        n: 1,
                                        t: "↙",
                                        label: "Bottom left"
                                    },
                                    {
                                        n: 2,
                                        t: "↓",
                                        label: "Bottom center"
                                    },
                                    {
                                        n: 3,
                                        t: "↘",
                                        label: "Bottom right"
                                    }
                                ]
                                delegate: Ui.Button {
                                    accent: Brand.amber
                                    onActiveFocusChanged: root.revealFocus(this)
                                    required property var modelData
                                    Layout.fillWidth: true
                                    text: modelData.t
                                    tooltipText: strings.t("ux.position." + modelData.n)
                                    Accessible.name: tooltipText
                                    fontSize: Style.space(20)
                                    focusable: true
                                    bordered: true
                                    onClicked: root.action("position", modelData.n)
                                }
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            enabled: root.recordingState.webcam
                            opacity: enabled ? 1 : .4
                            Ui.Button {
                                accent: Brand.amber
                                onActiveFocusChanged: root.revealFocus(this)
                                Layout.fillWidth: true
                                text: "−"
                                tooltipText: strings.t("ui.smaller")
                                Accessible.name: tooltipText
                                fontSize: Style.space(20)
                                focusable: true
                                bordered: true
                                onClicked: root.action("smaller")
                            }
                            Text {
                                textFormat: Text.PlainText
                                text: root.recordingState.size ? root.recordingState.size + " px" : "—"
                                color: Commons.Color.foreground
                                font.family: Style.font.family
                                font.pixelSize: 12
                            }
                            Ui.Button {
                                accent: Brand.amber
                                onActiveFocusChanged: root.revealFocus(this)
                                Layout.fillWidth: true
                                text: "+"
                                tooltipText: strings.t("ui.larger")
                                Accessible.name: tooltipText
                                fontSize: Style.space(20)
                                focusable: true
                                bordered: true
                                onClicked: root.action("larger")
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 1
                            color: Commons.Color.foreground
                            opacity: .15
                        }
                        Text {
                            textFormat: Text.PlainText
                            text: strings.t("ui.appearance")
                            color: Commons.Color.foreground
                            font.family: Style.font.family
                            font.pixelSize: Style.font.body
                            font.bold: true
                        }
                        OverlaySettings {
                            Layout.fillWidth: true
                            revealFocus: root.revealFocus
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: root.page === 2
                        spacing: Style.space(12)
                        Text {
                            textFormat: Text.PlainText
                            text: strings.t("ui.video.quality")
                            color: Commons.Color.foreground
                            font.family: Style.font.family
                            font.pixelSize: Style.font.body
                            font.bold: true
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 6
                            RowLayout {
                                Layout.fillWidth: true
                                Ui.Dropdown {
                                    Layout.minimumWidth: 0
                                    onActiveFocusChanged: root.revealFocus(this)
                                    Layout.fillWidth: true
                                    label: strings.t("ui.quality")
                                    value: root.draftQuality
                                    options: [
                                        {
                                            value: "high",
                                            label: strings.t("ui.high")
                                        },
                                        {
                                            value: "maximum",
                                            label: strings.t("ui.maximum")
                                        },
                                        {
                                            value: "small",
                                            label: strings.t("ui.smaller.files")
                                        }
                                    ]
                                    enabled: !root.busy && !writer.running && root.statusReady
                                    onChanged: function (value) {
                                        root.draftQuality = value;
                                        root.encodingDirty = true;
                                    }
                                }
                                Ui.Dropdown {
                                    Layout.minimumWidth: 0
                                    onActiveFocusChanged: root.revealFocus(this)
                                    Layout.fillWidth: true
                                    label: strings.t("ui.frame.rate")
                                    value: String(root.draftFps)
                                    options: [
                                        {
                                            value: "30",
                                            label: strings.t("ui.30.fps")
                                        },
                                        {
                                            value: "60",
                                            label: strings.t("ui.60.fps")
                                        }
                                    ]
                                    enabled: !root.busy && !writer.running && root.statusReady
                                    onChanged: function (value) {
                                        root.draftFps = Number(value);
                                        root.encodingDirty = true;
                                    }
                                }
                            }
                            Ui.Button {
                                accent: Brand.amber
                                onActiveFocusChanged: root.revealFocus(this)
                                Layout.fillWidth: true
                                text: root.encodingDirty ? "Save changes" : "Saved"
                                focusable: true
                                bordered: true
                                enabled: root.encodingDirty && !root.busy && !writer.running && root.statusReady
                                onClicked: root.setOption("encoding", root.draftEncoding())
                            }
                            Ui.Button {
                                accent: Brand.amber
                                Layout.fillWidth: true
                                text: strings.t(root.advancedOpen ? "ux.less" : "ux.advanced")
                                focusable: true
                                onClicked: root.advancedOpen = !root.advancedOpen
                            }
                            Ui.Dropdown {
                                Layout.minimumWidth: 0
                                onActiveFocusChanged: root.revealFocus(this)
                                visible: root.advancedOpen
                                Layout.fillWidth: true
                                label: strings.t("ui.video.format")
                                value: root.draftCodec
                                options: [
                                    {
                                        value: "auto",
                                        label: strings.t("ui.auto.best.available.hardware")
                                    },
                                    {
                                        value: "h264",
                                        label: strings.t("ui.h.264.widest.compatibility")
                                    },
                                    {
                                        value: "hevc",
                                        label: strings.t("ui.hevc.smaller.files")
                                    },
                                    {
                                        value: "av1",
                                        label: strings.t("ui.av1.best.compression")
                                    }
                                ]
                                enabled: !root.busy && !writer.running && root.statusReady
                                onChanged: function (value) {
                                    root.draftCodec = value;
                                    root.encodingDirty = true;
                                }
                            }
                            Ui.Button {
                                accent: Brand.amber
                                onActiveFocusChanged: root.revealFocus(this)
                                visible: root.advancedOpen
                                Layout.fillWidth: true
                                text: root.testOpen ? strings.t("ui.hide.test") : strings.t("ui.show.test")
                                focusable: true
                                bordered: true
                                onClicked: root.testOpen = !root.testOpen
                            }
                            ColumnLayout {
                                Layout.fillWidth: true
                                visible: root.testOpen && root.advancedOpen
                                spacing: Style.space(8)
                                Text {
                                    textFormat: Text.PlainText
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    color: Commons.Color.foreground
                                    opacity: .7
                                    font.family: Style.font.family
                                    font.pixelSize: 12
                                    text: strings.t("ui.test.records.your.screen.and.selected.audio.webcam.for.15.seconds.after.startup.scroll.move.windows.and.speak.resolution.and.audio.settings.stay.the.same")
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    Ui.Button {
                                        accent: Brand.amber
                                        onActiveFocusChanged: root.revealFocus(this)
                                        Layout.fillWidth: true
                                        text: strings.t("ui.record.15s.test")
                                        focusable: true
                                        bordered: true
                                        enabled: !root.busy && !writer.running && root.statusReady
                                        onClicked: {
                                            root.encodingDirty = true;
                                            root.action("test", JSON.stringify(root.draftEncoding()));
                                        }
                                    }
                                }
                                Text {
                                    textFormat: Text.PlainText
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    color: Commons.Color.foreground
                                    font.family: Style.font.family
                                    font.pixelSize: 12
                                    visible: !!root.recordingState.encoding
                                    text: root.recordingState.encoding && root.recordingState.encoding.phase === "error" ? root.recordingState.encoding.error : root.recordingState.encoding && root.recordingState.encoding.codec ? "Last encoder: " + root.codecLabel(root.recordingState.encoding.codec) + " · " + (root.recordingState.encoding.device === "gpu" ? "Hardware" : "Software") : "Auto tries hardware AV1, HEVC, H.264, then software H.264."
                                }
                                Text {
                                    textFormat: Text.PlainText
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    color: Commons.Color.foreground
                                    font.family: Style.font.family
                                    font.pixelSize: 12
                                    visible: !!root.recordingState.test && !!root.recordingState.test.phase
                                    text: {
                                        let t = root.recordingState.test;
                                        if (!t)
                                            return "";
                                        if (t.phase === "error")
                                            return t.error;
                                        if (t.phase === "running")
                                            return "Test in progress · stops automatically after 15 seconds of capture.";
                                        if (!t.report)
                                            return "";
                                        let r = t.report;
                                        return root.codecLabel(r.codec) + " · " + r.width + " × " + r.height + " · " + r.fps + " fps\n" + r.seconds + " seconds · " + r.mb + " MB · ~" + r.mb_per_minute + " MB/min for this scene\n" + "Audio: " + (r.audio.length ? r.audio.join(", ") : "none") + "\n" + t.warning;
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    visible: !!root.recordingState.test && (root.recordingState.test.phase === "ready" || root.recordingState.test.phase === "error")
                                    Ui.Button {
                                        accent: Brand.amber
                                        onActiveFocusChanged: root.revealFocus(this)
                                        visible: !!root.recordingState.test && root.recordingState.test.phase === "ready"
                                        text: strings.t("ui.play.sample")
                                        focusable: true
                                        bordered: true
                                        onClicked: root.action("play-test")
                                    }
                                    Ui.Button {
                                        accent: Brand.amber
                                        onActiveFocusChanged: root.revealFocus(this)
                                        visible: !!root.recordingState.test && root.recordingState.test.phase === "ready"
                                        text: strings.t("ui.use.tested.settings")
                                        focusable: true
                                        bordered: true
                                        enabled: !root.busy && !writer.running
                                        onClicked: root.encodingAction("apply-test")
                                    }
                                    Ui.Button {
                                        accent: Brand.amber
                                        onActiveFocusChanged: root.revealFocus(this)
                                        text: strings.t("ui.revert.test")
                                        focusable: true
                                        bordered: true
                                        enabled: !root.busy && !writer.running
                                        onClicked: root.encodingAction("revert-test")
                                    }
                                }
                                Text {
                                    textFormat: Text.PlainText
                                    Layout.fillWidth: true
                                    wrapMode: Text.WordWrap
                                    color: Commons.Color.foreground
                                    opacity: .6
                                    font.family: Style.font.family
                                    font.pixelSize: 11
                                    text: strings.t("ui.test.choices.are.not.saved.until.you.apply.them.samples.remain.in.your.recordings.folder.playback.is.the.quality.check.file.size.varies.with.content")
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 1
                            color: Commons.Color.foreground
                            opacity: .15
                        }
                        Text {
                            textFormat: Text.PlainText
                            text: strings.t("ui.recordings.folder")
                            color: Commons.Color.foreground
                            font.family: Style.font.family
                            font.pixelSize: 14
                            font.bold: true
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Ui.TextField {
                                id: folderInput
                                Layout.minimumWidth: 0
                                onActiveFocusChanged: root.revealFocus(this)
                                Layout.fillWidth: true
                                text: root.folderDraft
                                placeholderText: strings.t("ui.path.to.recordings")
                                enabled: !root.busy && !writer.running && root.statusReady
                                onTextEdited: {
                                    root.folderDraft = text;
                                    root.folderDirty = true;
                                }
                                onAccepted: if (root.folderDirty)
                                    root.setOption("folder", root.folderDraft)
                            }
                            Ui.Button {
                                accent: Brand.amber
                                onActiveFocusChanged: root.revealFocus(this)
                                text: strings.t("ui.save")
                                bordered: true
                                focusable: true
                                enabled: root.folderDirty && !root.busy && !writer.running
                                onClicked: root.setOption("folder", root.folderDraft)
                            }
                        }
                        Ui.Button {
                            accent: Brand.amber
                            onActiveFocusChanged: root.revealFocus(this)
                            Layout.fillWidth: true
                            text: strings.t("ux.recordings")
                            tooltipText: strings.t("ui.recordings.are.organized.into.monthly.folders.changes.apply.to.your.next.recording")
                            focusable: true
                            bordered: true
                            onClicked: {
                                root.close();
                                root.action("folder");
                            }
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.margins: Style.space(22)
                Layout.topMargin: Style.space(18)
                spacing: Style.space(14)
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Style.space(8)
                    Ui.Button {
                        accent: Brand.amber
                        id: primary
                        Layout.fillWidth: true
                        implicitHeight: Style.space(48)
                        focusable: true
                        bordered: true
                        foreground: root.accent
                        background: Qt.rgba(root.accent.r, root.accent.g, root.accent.b, .12)
                        enabled: root.statusReady && !writer.running && (root.capturing || !root.busy)
                        tooltipText: root.capturing ? strings.t("ux.stop") : strings.t("ux.ready.detail")
                        Accessible.name: strings.t(root.capturing ? "ux.stop" : root.busy ? "ux.wait" : "ux.start")
                        Row {
                            anchors.centerIn: parent
                            spacing: Style.space(9)
                            ToolIcon {
                                kind: root.capturing ? "stop" : "record"
                                color: primary.foreground
                                width: Style.space(20)
                                height: width
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: primary.Accessible.name
                                textFormat: Text.PlainText
                                color: primary.foreground
                                font.pixelSize: Style.font.body
                                font.bold: true
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                        onClicked: {
                            root.close();
                            root.action(root.capturing ? "stop" : "start");
                        }
                    }
                    Ui.Button {
                        accent: Brand.amber
                        id: pause
                        visible: root.capturing
                        implicitWidth: Style.space(48)
                        implicitHeight: Style.space(48)
                        focusable: true
                        bordered: true
                        tooltipText: strings.t(root.recordingState.phase === "paused" ? "ux.resume" : "ux.pause")
                        Accessible.name: tooltipText
                        ToolIcon {
                            anchors.centerIn: parent
                            width: Style.space(20)
                            height: width
                            kind: root.recordingState.phase === "paused" ? "play" : "pause"
                            color: pause.foreground
                        }
                        onClicked: root.action("pause")
                    }
                }
                Ui.Button {
                    accent: Brand.amber
                    visible: root.capturing || root.recordingState.phase === "countdown"
                    Layout.alignment: Qt.AlignHCenter
                    text: strings.t("ui.discard")
                    focusable: true
                    foreground: "#ef9999"
                    onClicked: {
                        root.close();
                        root.action("discard");
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 1
                    color: Commons.Color.foreground
                    opacity: .10
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: Style.space(8)
                    ToolbarButton {
                        Layout.fillWidth: true
                        kind: "folder"
                        label: strings.t("ux.recordings")
                        description: strings.t("ui.open.recordings.folder")
                        onClicked: {
                            root.close();
                            root.action("folder");
                        }
                    }
                    ToolbarButton {
                        Layout.fillWidth: true
                        kind: "camera"
                        label: strings.t("ui.webcam")
                        selected: root.page === 1
                        onClicked: root.page = root.page === 1 ? 0 : 1
                    }
                    ToolbarButton {
                        Layout.fillWidth: true
                        kind: "settings"
                        label: strings.t("ui.settings") + (root.encodingDirty || root.folderDirty ? " •" : "")
                        selected: root.page === 2
                        onClicked: root.page = root.page === 2 ? 0 : 2
                    }
                }
                Text {
                    visible: root.capturing
                    Layout.fillWidth: true
                    text: strings.t(root.capturing ? "ui.alt.print.stop.save.super.alt.p.pause" : "ux.footer")
                    textFormat: Text.PlainText
                    color: Commons.Color.foreground
                    opacity: .5
                    font.pixelSize: Style.font.bodySmall
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                }
            }
        }
    }
}
