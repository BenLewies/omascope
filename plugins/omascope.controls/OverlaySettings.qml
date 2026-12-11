import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui as Ui

ColumnLayout {
    id: root
    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
    spacing: 6
    property var revealFocus: function(item) {}
    readonly property var families: {"clean": ["original", "natural", "mono", "warm", "cool"], "stylized": ["comic", "neon", "shimmer", "hologram", "drift"], "retro": ["pixel", "vhs"], "chaos": ["deepfried"]}
    function familyFor(filter) {
        for (let family in families) if (families[family].indexOf(filter) >= 0) return family
        return "clean"
    }
    function filterOptions() {
        return families[familyFor(draft.filter)].map(function(value) {
            return {value: value, label: strings.t("filter." + value)}
        })
    }
    property var draft: ({})
    property bool ready: false
    property bool dirty: false
    property string error: ""
    readonly property string helper: "/usr/lib/omascope/webcam/overlay_settings.py"
    function edit(key, value) {
        let copy = Object.assign({}, draft); copy[key] = value; draft = copy; dirty = true
    }
    function submit(action) {
        if (request.running) return
        request.command = ["python3", helper, action]
        if (action === "save") request.command = ["python3", helper, action, JSON.stringify(draft)]
        request.running = true
    }
    Component.onCompleted: submit("read")
    Process {
        id: request
        stdout: StdioCollector { id: result }
        stderr: StdioCollector { id: failure }
        onExited: function(code, status) {
            if (code !== 0) { root.error = failure.text.trim() || "Could not save overlay settings"; return }
            try { root.draft = JSON.parse(result.text); root.ready = true; root.dirty = false; root.error = "" }
            catch (e) { root.error = "Could not read overlay settings" }
        }
    }
    Text { textFormat: Text.PlainText; Layout.fillWidth: true; wrapMode: Text.WordWrap; text: strings.t("ui.style.your.webcam.here.then.apply.changes.the.appearance.is.included.in.your.recording"); color: Commons.Color.foreground; opacity: .7; font.pixelSize: 12; font.family: Style.font.family }
    ColumnLayout {
        Layout.fillWidth: true; enabled: root.ready && !request.running; spacing: 6
        Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
            Layout.fillWidth: true; label: strings.t("ui.outline"); value: root.draft.outline || "flow"
            options: [{value:"none",label:strings.t("ui.none")},{value:"static",label:strings.t("ui.static")},{value:"pulse",label:strings.t("ui.brightness.pulse")},{value:"orbit",label:strings.t("ui.orbiting.highlight")},{value:"flow",label:strings.t("ui.color.flow.orbit")}]
            onChanged: function(value) { root.edit("outline", value) }
        }
        Ui.Toggle { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; label: strings.t("ui.use.theme.colors"); checked: root.draft.theme === true; enabled: root.draft.outline !== "none"; onClicked: root.edit("theme", !root.draft.theme) }
        RowLayout {
            Layout.fillWidth: true; visible: root.draft.theme === false && root.draft.outline !== "none"
            Ui.TextField { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; text: root.draft.primary || ""; placeholderText: strings.t("ui.primary.rrggbb"); onTextEdited: root.edit("primary", text) }
            Ui.TextField { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; text: root.draft.secondary || ""; placeholderText: strings.t("ui.secondary.rrggbb"); onTextEdited: root.edit("secondary", text) }
        }
        RowLayout {
            Layout.fillWidth: true; enabled: root.draft.outline !== "none"
            Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                Layout.fillWidth: true; label: strings.t("ui.thickness"); value: String(root.draft.width || 4)
                options: [{value:"2",label:strings.t("ui.thin")},{value:"4",label:strings.t("ui.standard")},{value:"6",label:strings.t("ui.thick")},{value:"8",label:strings.t("ui.bold")}]
                onChanged: function(value) { root.edit("width", Number(value)) }
            }
            Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
                Layout.fillWidth: true; label: strings.t("ui.cycle"); value: String(root.draft.period || 6); enabled: root.draft.outline !== "static"
                options: [{value:"3",label:strings.t("ui.3.seconds")},{value:"6",label:strings.t("ui.6.seconds")},{value:"12",label:strings.t("ui.12.seconds")}]
                onChanged: function(value) { root.edit("period", Number(value)) }
            }
        }
        Ui.Dropdown {
            Layout.fillWidth: true; label: strings.t("filter.family"); value: root.familyFor(root.draft.filter)
            options: [{value:"clean",label:strings.t("family.clean")},{value:"stylized",label:strings.t("family.stylized")},{value:"retro",label:strings.t("family.retro")},{value:"chaos",label:strings.t("family.chaos")}]
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function(value) { root.edit("filter", root.families[value][0]) }
        }
        Ui.Dropdown {
            Layout.fillWidth: true; label: strings.t("ui.camera.filter"); value: root.draft.filter || "original"
            options: root.filterOptions()
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function(value) { root.edit("filter", value) }
        }
        Text {
            Layout.fillWidth: true; textFormat: Text.PlainText; wrapMode: Text.WordWrap
            text: strings.t("filter.description." + (root.draft.filter || "original"))
            color: Commons.Color.foreground; opacity: .7; font.family: Style.font.family; font.pixelSize: Style.font.bodySmall
        }
        RowLayout {
            Layout.fillWidth: true
            Text { Layout.fillWidth: true; textFormat: Text.PlainText; text: strings.t("ui.filter.strength"); color: Commons.Color.foreground; font.family: Style.font.family }
            Text { textFormat: Text.PlainText; text: Commons.I18n.formatNumber(root.draft.intensity === undefined ? 50 : root.draft.intensity) + "%"; color: Commons.Color.foreground; font.family: Style.font.family }
        }
        Ui.PanelSlider {
            Layout.fillWidth: true; minimum: 0; maximum: 100; step: 5; integer: true
            value: root.draft.intensity === undefined ? 50 : root.draft.intensity
            enabled: root.draft.filter !== "original"; opacity: enabled ? 1 : .4
            activeFocusOnTab: true
            onActiveFocusChanged: root.revealFocus(this)
            onMoved: function(value) { root.edit("intensity", Math.round(value)) }
            Keys.onLeftPressed: root.edit("intensity", Math.max(0, value - 5))
            Keys.onRightPressed: root.edit("intensity", Math.min(100, value + 5))
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Home || event.key === Qt.Key_End) {
                    root.edit("intensity", event.key === Qt.Key_Home ? 0 : 100)
                    event.accepted = true
                }
            }
        }
        Ui.Button {
            Layout.fillWidth: true; text: strings.t("filter.restore"); focusable: true; bordered: true
            enabled: root.draft.filter !== "original"
            onActiveFocusChanged: root.revealFocus(this)
            onClicked: { root.edit("filter", "original"); root.submit("save") }
        }
        RowLayout {
            Layout.fillWidth: true
            Ui.Button { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; text: strings.t("ui.apply.appearance"); focusable: true; bordered: true; enabled: root.dirty; onClicked: root.submit("save") }
            Ui.Button { onActiveFocusChanged: root.revealFocus(this); text: strings.t("ui.reset.defaults"); focusable: true; bordered: true; onClicked: root.submit("reset") }
        }
    }
    Text { textFormat: Text.PlainText; Layout.fillWidth: true; visible: text !== ""; wrapMode: Text.WordWrap; text: root.error || (root.dirty ? "Unsaved changes" : root.ready ? "Saved · applies to the live webcam within one second" : "Loading…"); color: root.error ? "#ef9999" : Commons.Color.foreground; opacity: .8; font.pixelSize: 12; font.family: Style.font.family }
}
