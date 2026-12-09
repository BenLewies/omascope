import QtQuick
import Quickshell
import qs.Commons
import "RecordingActions.js" as RecordingActions
Item {
  readonly property string helper: "/usr/lib/omascope/bin/omascope-file-action"
  function actions(row) {
    if (!RecordingActions.recordingFile(row.summary, row.execArgv, helper)) return []
    return [
      {action: "open", label: "Open", hint: "Open recording"},
      {action: "folder", label: "Open folder", hint: "Open containing folder"},
      {action: "copy", label: "Copy file", hint: "Copy recording to clipboard"}
    ]
  }
  function invoke(row, action) {
    var argv = RecordingActions.actionArgv(row.summary, row.execArgv, helper, action)
    if (argv) Util.execArgv(argv)
  }
}
