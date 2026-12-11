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
        Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
            Layout.fillWidth: true; label: strings.t("ui.camera.filter"); value: root.draft.filter || "original"
            options: [{value:"original",label:strings.t("ui.original.no.filter")},{value:"natural",label:strings.t("ui.natural")},{value:"mono",label:strings.t("ui.black.and.white")},{value:"warm",label:strings.t("ui.warm")},{value:"cool",label:strings.t("ui.cool")},{value:"shimmer",label:strings.t("ui.shimmer.animated")},{value:"hologram",label:strings.t("ui.hologram.animated")},{value:"drift",label:strings.t("ui.theme.color.drift.animated")}]
            onChanged: function(value) { root.edit("filter", value) }
        }
        Ui.Dropdown { onActiveFocusChanged: root.revealFocus(this);
            Layout.fillWidth: true; label: strings.t("ui.filter.strength"); value: String(root.draft.intensity === undefined ? 50 : root.draft.intensity); enabled: root.draft.filter !== "original"
            options: [{value:"25",label:strings.t("ui.subtle.25")},{value:"50",label:strings.t("ui.balanced.50")},{value:"75",label:strings.t("ui.strong.75")},{value:"100",label:strings.t("ui.full.100")}]
            onChanged: function(value) { root.edit("intensity", Number(value)) }
        }
        RowLayout {
            Layout.fillWidth: true
            Ui.Button { onActiveFocusChanged: root.revealFocus(this); Layout.fillWidth: true; text: strings.t("ui.apply.appearance"); focusable: true; bordered: true; enabled: root.dirty; onClicked: root.submit("save") }
            Ui.Button { onActiveFocusChanged: root.revealFocus(this); text: strings.t("ui.reset.defaults"); focusable: true; bordered: true; onClicked: root.submit("reset") }
        }
    }
    Text { textFormat: Text.PlainText; Layout.fillWidth: true; visible: text !== ""; wrapMode: Text.WordWrap; text: root.error || (root.dirty ? "Unsaved changes" : root.ready ? "Saved · applies to the live webcam within one second" : "Loading…"); color: root.error ? "#ef9999" : Commons.Color.foreground; opacity: .8; font.pixelSize: 12; font.family: Style.font.family }
}
