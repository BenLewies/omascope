-- Omascope controls; loaded after personal bindings.
-- Replace stock portrait webcam resizing with square bubble resizing.
hl.unbind("SUPER + ALT + code:34")
hl.unbind("SUPER + ALT + code:35")
hl.unbind("SUPER + ALT + code:34")
o.bind("SUPER + ALT + code:34", "Omascope Webcam smaller", "/usr/lib/omascope/bin/omascope-webcam-resize smaller")
hl.unbind("SUPER + ALT + code:35")
o.bind("SUPER + ALT + code:35", "Omascope Webcam larger", "/usr/lib/omascope/bin/omascope-webcam-resize larger")

-- Recording controls. Alt + Print replaces the stock start/stop menu binding.
hl.unbind("ALT + PRINT")
hl.unbind("ALT + PRINT")
o.bind("ALT + PRINT", "Omascope start or stop and save", "/usr/lib/omascope/bin/omascope-controls menu")
hl.unbind("SUPER + ALT + W")
o.bind("SUPER + ALT + W", "Omascope Toggle webcam", "/usr/lib/omascope/bin/omascope-controls webcam")
hl.unbind("SUPER + ALT + X")
o.bind("SUPER + ALT + X", "Omascope Cancel or discard recording (confirm)", "/usr/lib/omascope/bin/omascope-controls discard")

hl.unbind("SUPER + ALT + P")
o.bind("SUPER + ALT + P", "Omascope Pause or resume recording", "/usr/lib/omascope/bin/omascope-controls pause")

-- Webcam placement: physical numpad layout, independent of Num Lock.
hl.unbind("SUPER + ALT + code:87")
o.bind("SUPER + ALT + code:87", "Omascope Webcam bottom-left (numpad 1)", "/usr/lib/omascope/bin/omascope-webcam-position 1")
hl.unbind("SUPER + ALT + code:88")
o.bind("SUPER + ALT + code:88", "Omascope Webcam bottom-center (numpad 2)", "/usr/lib/omascope/bin/omascope-webcam-position 2")
hl.unbind("SUPER + ALT + code:89")
o.bind("SUPER + ALT + code:89", "Omascope Webcam bottom-right (numpad 3)", "/usr/lib/omascope/bin/omascope-webcam-position 3")
hl.unbind("SUPER + ALT + code:83")
o.bind("SUPER + ALT + code:83", "Omascope Webcam middle-left (numpad 4)", "/usr/lib/omascope/bin/omascope-webcam-position 4")
hl.unbind("SUPER + ALT + code:84")
o.bind("SUPER + ALT + code:84", "Omascope Webcam center (numpad 5)", "/usr/lib/omascope/bin/omascope-webcam-position 5")
hl.unbind("SUPER + ALT + code:85")
o.bind("SUPER + ALT + code:85", "Omascope Webcam middle-right (numpad 6)", "/usr/lib/omascope/bin/omascope-webcam-position 6")
hl.unbind("SUPER + ALT + code:79")
o.bind("SUPER + ALT + code:79", "Omascope Webcam top-left (numpad 7)", "/usr/lib/omascope/bin/omascope-webcam-position 7")
hl.unbind("SUPER + ALT + code:80")
o.bind("SUPER + ALT + code:80", "Omascope Webcam top-center (numpad 8)", "/usr/lib/omascope/bin/omascope-webcam-position 8")
hl.unbind("SUPER + ALT + code:81")
o.bind("SUPER + ALT + code:81", "Omascope Webcam top-right (numpad 9)", "/usr/lib/omascope/bin/omascope-webcam-position 9")
-- Personal circular webcam overlay; loaded after Omarchy defaults.
o.window({ class = "^Omascope-Webcam-(small|medium|large)$", title = "^Omascope Webcam$" }, {
  tag = "-default-opacity",
  float = true,
  pin = true,
  no_initial_focus = true,
  no_dim = true,
  opacity = "1 1",
  rounding = 0,
  rounding_power = 2.0,
  border_size = 0,
  no_shadow = true,
  no_blur = true,
  keep_aspect_ratio = true,
})
for name, diameter in pairs({ small = "monitor_h*9/50", medium = "monitor_h/4", large = "monitor_h*27/80" }) do
  o.window("^Omascope-Webcam-" .. name .. "$", {
    size = { "(" .. diameter .. ")", "(" .. diameter .. ")" },
    move = { "(monitor_w-(" .. diameter .. ")-40)", "(monitor_h-(" .. diameter .. ")-40)" },
  })
end

-- Transparent particles must not acquire a titlebar from optional hyprbars.
if hl.plugin and hl.plugin.hyprbars then
  o.window("^Omascope-Webcam-(small|medium|large)$", {
    ["hyprbars:no_bar"] = true,
  })
end
