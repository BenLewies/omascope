// Recognize recording notifications while preserving filename arguments as data.
function recordingFile(summary, serialized, helper) {
  if (summary !== "Omascope Recording saved") return ""
  var argv
  try { argv = JSON.parse(serialized || "[]") } catch (e) { return "" }
  if (!Array.isArray(argv) || argv.length !== 3) return ""
  var known = (argv[0] === helper && argv[1] === "open") ||
    ((argv[0] === "mpv" || argv[0] === "/usr/bin/mpv") && argv[1] === "--")
  if (!known || typeof argv[2] !== "string" || argv[2].charAt(0) !== "/") return ""
  return argv[2]
}

function actionArgv(summary, serialized, helper, action) {
  if (["open", "folder", "copy"].indexOf(action) < 0) return null
  var file = recordingFile(summary, serialized, helper)
  return file ? [helper, action, file] : null
}

if (typeof module !== "undefined") module.exports = { recordingFile: recordingFile, actionArgv: actionArgv }
