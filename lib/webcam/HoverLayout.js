function placement(s, width, height) {
  if (!s.present) return { x: 0, y: 0 }
  var gap = 16, margin = 12
  var right = s.x + s.w + gap, left = s.x - width - gap
  var x, y = s.y + (s.h-height)/2
  if (right + width <= s.sw-margin) x = right
  else if (left >= margin) x = left
  else {
    x = s.x + (s.w-width)/2
    y = s.y-height-gap >= margin ? s.y-height-gap : s.y+s.h+gap
  }
  return { x: Math.max(margin, Math.min(x, s.sw-width-margin)),
           y: Math.max(36, Math.min(y, s.sh-height-margin)) }
}
if (typeof module !== 'undefined') module.exports = { placement: placement }
