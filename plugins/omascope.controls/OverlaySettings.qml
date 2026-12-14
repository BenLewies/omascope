import QtQuick
import "Brand.js" as Brand
import QtQuick.Layouts
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui as Ui

ColumnLayout {
    id: root
    Commons.Translations {
        id: strings
        directory: Qt.resolvedUrl("i18n")
    }
    spacing: 6
    property var revealFocus: function (item) {}
    readonly property var families: {
        "clean": ["original", "natural", "mono", "warm", "cool", "studio", "golden", "cinema", "matte", "highkey"],
        "stylized": ["comic", "neon", "shimmer", "hologram", "drift", "rotoscope", "blueprint", "risograph", "pencil", "popart"],
        "retro": ["pixel", "vhs", "gameboy", "crt", "super8", "earlycam", "dither"],
        "chaos": ["deepfried", "thermal", "datamosh", "fisheye", "bulge", "pinch", "swirl", "slitscan", "echo", "photocopier"]
    }
    function familyFor(filter) {
        for (let family in families)
            if (families[family].indexOf(filter) >= 0)
                return family;
        return "clean";
    }
    function filterOptions() {
        return families[familyFor(draft.filter)].map(function (value) {
            return {
                value: value,
                label: strings.t("filter." + value)
            };
        });
    }
    readonly property var outlineFamilies: {
        "basic": ["none", "static", "pulse", "orbit", "flow"],
        "elemental": ["inferno", "phoenix", "ghostfire", "plasma", "solar", "aurora", "frost", "thunder", "lava"],
        "cosmic": ["blackhole", "eventhorizon", "celestial", "prismatic"],
        "arcane": ["runes", "symbiote", "dragon", "bioluminescent", "ink", "spectral"],
        "crafted": ["chrome", "glitch", "comet", "shattered", "reactor", "blossom", "relic", "paper"]
    }
    function outlineFamily() {
        for (let family in outlineFamilies)
            if (outlineFamilies[family].indexOf(draft.outline) >= 0)
                return family;
        return "basic";
    }
    function outlineOptions() {
        return outlineFamilies[outlineFamily()].map(function (value) {
            return {
                value: value,
                label: strings.t("outline." + value)
            };
        });
    }
    readonly property bool epicOutline: outlineFamily() !== "basic"
    readonly property bool customOutline: epicOutline ? draft.outline_palette === "custom" : draft.theme === false
    property var draft: ({})
    property bool ready: false
    property bool dirty: false
    property string error: ""
    readonly property string helper: "/usr/lib/omascope/webcam/overlay_settings.py"
    function edit(key, value) {
        let copy = Object.assign({}, draft);
        copy[key] = value;
        draft = copy;
        dirty = true;
    }
    function submit(action) {
        if (request.running)
            return;
        request.command = ["python3", helper, action];
        if (action === "save")
            request.command = ["python3", helper, action, JSON.stringify(draft)];
        request.running = true;
    }
    Component.onCompleted: submit("read")
    Process {
        id: request
        stdout: StdioCollector {
            id: result
        }
        stderr: StdioCollector {
            id: failure
        }
        onExited: function (code, status) {
            if (code !== 0) {
                root.error = failure.text.trim() || "Could not save overlay settings";
                return;
            }
            try {
                root.draft = JSON.parse(result.text);
                root.ready = true;
                root.dirty = false;
                root.error = "";
            } catch (e) {
                root.error = "Could not read overlay settings";
            }
        }
    }
    ColumnLayout {
        Layout.fillWidth: true
        enabled: root.ready && !request.running
        spacing: 6
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            label: strings.t("outline.collection")
            value: root.outlineFamily()
            options: [
                {
                    value: "basic",
                    label: strings.t("outline.family.basic")
                },
                {
                    value: "elemental",
                    label: strings.t("outline.family.elemental")
                },
                {
                    value: "cosmic",
                    label: strings.t("outline.family.cosmic")
                },
                {
                    value: "arcane",
                    label: strings.t("outline.family.arcane")
                },
                {
                    value: "crafted",
                    label: strings.t("outline.family.crafted")
                }
            ]
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("outline", root.outlineFamilies[value][0]);
            }
        }
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            label: strings.t("ui.outline")
            value: root.draft.outline || "flow"
            options: root.outlineOptions()
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("outline", value);
            }
        }
        Text {
            Layout.fillWidth: true
            visible: root.epicOutline
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            text: root.epicOutline ? strings.t("outline.description." + root.draft.outline) : ""
            color: Commons.Color.foreground
            opacity: .7
            font.family: Style.font.family
            font.pixelSize: Style.font.bodySmall
        }
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            visible: root.epicOutline
            label: strings.t("outline.colors")
            value: root.draft.outline_palette || "style"
            options: [
                {
                    value: "style",
                    label: strings.t("outline.palette.style")
                },
                {
                    value: "theme",
                    label: strings.t("outline.palette.theme")
                },
                {
                    value: "custom",
                    label: strings.t("outline.palette.custom")
                }
            ]
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("outline_palette", value);
            }
        }
        Ui.Toggle {
            onActiveFocusChanged: root.revealFocus(this)
            Layout.fillWidth: true
            visible: !root.epicOutline
            label: strings.t("ui.use.theme.colors")
            checked: root.draft.theme === true
            enabled: root.draft.outline !== "none"
            onClicked: root.edit("theme", !root.draft.theme)
        }
        RowLayout {
            Layout.fillWidth: true
            visible: root.customOutline && root.draft.outline !== "none"
            Ui.TextField {
                Layout.minimumWidth: 0
                onActiveFocusChanged: root.revealFocus(this)
                Layout.fillWidth: true
                text: root.draft.primary || ""
                placeholderText: strings.t("ui.primary.rrggbb")
                onTextEdited: root.edit("primary", text)
            }
            Ui.TextField {
                Layout.minimumWidth: 0
                onActiveFocusChanged: root.revealFocus(this)
                Layout.fillWidth: true
                text: root.draft.secondary || ""
                placeholderText: strings.t("ui.secondary.rrggbb")
                onTextEdited: root.edit("secondary", text)
            }
        }
        RowLayout {
            Layout.fillWidth: true
            enabled: root.draft.outline !== "none"
            Ui.Dropdown {
                Layout.minimumWidth: 0
                onActiveFocusChanged: root.revealFocus(this)
                Layout.fillWidth: true
                label: strings.t("ui.thickness")
                value: String(root.draft.width || 4)
                options: [
                    {
                        value: "2",
                        label: strings.t("ui.thin")
                    },
                    {
                        value: "4",
                        label: strings.t("ui.standard")
                    },
                    {
                        value: "6",
                        label: strings.t("ui.thick")
                    },
                    {
                        value: "8",
                        label: strings.t("ui.bold")
                    }
                ]
                onChanged: function (value) {
                    root.edit("width", Number(value));
                }
            }
            Ui.Dropdown {
                Layout.minimumWidth: 0
                onActiveFocusChanged: root.revealFocus(this)
                Layout.fillWidth: true
                label: strings.t("ui.cycle")
                value: String(root.draft.period || 6)
                enabled: root.draft.outline !== "static"
                options: [
                    {
                        value: "3",
                        label: strings.t("ui.3.seconds")
                    },
                    {
                        value: "6",
                        label: strings.t("ui.6.seconds")
                    },
                    {
                        value: "12",
                        label: strings.t("ui.12.seconds")
                    }
                ]
                onChanged: function (value) {
                    root.edit("period", Number(value));
                }
            }
        }
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            label: strings.t("filter.family")
            value: root.familyFor(root.draft.filter)
            options: [
                {
                    value: "clean",
                    label: strings.t("family.clean")
                },
                {
                    value: "stylized",
                    label: strings.t("family.stylized")
                },
                {
                    value: "retro",
                    label: strings.t("family.retro")
                },
                {
                    value: "chaos",
                    label: strings.t("family.chaos")
                }
            ]
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("filter", root.families[value][0]);
            }
        }
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            label: strings.t("ui.camera.filter")
            value: root.draft.filter || "original"
            options: root.filterOptions()
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("filter", value);
            }
        }
        Text {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            text: strings.t("filter.description." + (root.draft.filter || "original"))
            color: Commons.Color.foreground
            opacity: .7
            font.family: Style.font.family
            font.pixelSize: Style.font.bodySmall
        }
        Ui.Dropdown {
            Layout.minimumWidth: 0
            Layout.fillWidth: true
            label: strings.t("ui.filter.strength")
            value: String(root.draft.intensity === undefined ? 50 : root.draft.intensity)
            enabled: root.draft.filter !== "original"
            options: [
                {
                    value: "25",
                    label: strings.t("ui.subtle.25")
                },
                {
                    value: "50",
                    label: strings.t("ui.balanced.50")
                },
                {
                    value: "75",
                    label: strings.t("ui.strong.75")
                },
                {
                    value: "100",
                    label: strings.t("ui.full.100")
                }
            ]
            onActiveFocusChanged: root.revealFocus(this)
            onChanged: function (value) {
                root.edit("intensity", Number(value));
            }
        }
        Ui.Button {
            accent: Brand.amber
            Layout.fillWidth: true
            text: strings.t("filter.restore")
            focusable: true
            bordered: true
            enabled: root.draft.filter !== "original"
            onActiveFocusChanged: root.revealFocus(this)
            onClicked: {
                root.edit("filter", "original");
                root.submit("save");
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Ui.Button {
                accent: Brand.amber
                onActiveFocusChanged: root.revealFocus(this)
                Layout.fillWidth: true
                text: strings.t("ui.apply.appearance")
                tooltipText: strings.t("ui.style.your.webcam.here.then.apply.changes.the.appearance.is.included.in.your.recording")
                focusable: true
                bordered: true
                enabled: root.dirty
                onClicked: root.submit("save")
            }
            Ui.Button {
                accent: Brand.amber
                onActiveFocusChanged: root.revealFocus(this)
                text: strings.t("ui.reset.defaults")
                focusable: true
                bordered: true
                onClicked: root.submit("reset")
            }
        }
    }
    Text {
        textFormat: Text.PlainText
        Layout.fillWidth: true
        visible: text !== ""
        wrapMode: Text.WordWrap
        text: root.error || (root.dirty ? "Unsaved changes" : root.ready ? "Saved" : "Loading…")
        color: root.error ? "#ef9999" : Commons.Color.foreground
        opacity: .8
        font.pixelSize: 12
        font.family: Style.font.family
    }
}
