"""Smooth, bounded head-and-shoulders framing, independent of camera/UI."""
import math


class Framer:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.maximum = min(width, height)
        self.center = [width / 2, height / 2]
        self.side = float(self.maximum)
        self.target = [*self.center, self.side]
        self.face = None
        self.last_seen = -math.inf
        self.last_time = None

    def observe(self, faces, now):
        faces = [f for f in faces if f[2] > 0 and f[3] > 0]
        if not faces:
            return
        if self.face is not None and now - self.last_seen < 2:
            px, py, pw, ph = self.face[:4]
            def cost(f):
                x, y, w, h = f[:4]
                distance = math.hypot(x + w / 2 - px - pw / 2, y + h / 2 - py - ph / 2)
                return distance / self.maximum + .2 * abs(math.log((w*h)/(pw*ph)))
            face = min(faces, key=cost)
            if cost(face) > .65:
                return  # Briefly hold rather than jump to a different person.
        else:
            face = max(faces, key=lambda f: f[2] * f[3])
        self.face, self.last_seen = face, now
        x, y, w, h = face[:4]
        # Place the face above the circle's center, leaving space for shoulders.
        side = min(self.maximum, max(self.maximum * .45, h * 3.2, w * 3.6))
        self.target = [x + w / 2, y + .95 * h, side]

    def step(self, now):
        dt = 1/30 if self.last_time is None else min(.1, max(.001, now-self.last_time))
        first = self.last_time is None
        self.last_time = now
        if now - self.last_seen > 1.0:
            self.target = [self.width/2, self.height/2, self.maximum]
        tx, ty, target_side = self.target
        if first and self.face is not None:
            self.center = [tx, ty]
            self.side = target_side
        else:
            # Fast enough to follow a chair movement; a dead zone removes jitter.
            alpha = 1 - math.exp(-dt / .32)
            for i, value in enumerate((tx, ty)):
                delta = value - self.center[i]
                dead = self.side * .015
                self.center[i] += math.copysign(max(0, abs(delta)-dead), delta) * alpha
            # Zoom out faster than in, to keep approaching heads in the frame.
            tau = .45 if target_side > self.side else 1.2
            self.side += (target_side-self.side) * (1-math.exp(-dt/tau))
        side = max(2, min(self.maximum, round(self.side)))
        x = min(self.width-side, max(0, round(self.center[0]-side/2)))
        y = min(self.height-side, max(0, round(self.center[1]-side/2)))
        return x, y, side
