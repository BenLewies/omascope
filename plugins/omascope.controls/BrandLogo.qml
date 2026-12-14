// SPDX-License-Identifier: MIT
import QtQuick

Image {
    width: 24
    height: 24
    source: Qt.resolvedUrl("assets/omascope.svg")
    sourceSize.width: Math.ceil(width * Screen.devicePixelRatio)
    sourceSize.height: Math.ceil(height * Screen.devicePixelRatio)
    fillMode: Image.PreserveAspectFit
    smooth: true
}
