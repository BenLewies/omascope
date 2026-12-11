"""Additional local creator effects, using bounded per-camera temporal state."""
from collections import deque
import math
import numpy as np
try:
    import cv2
except ImportError:
    cv2 = None

from creator_catalog import KINDS, TEMPORAL


def gray(image):
    return image @ np.array([.114, .587, .299], dtype=np.float32)


def smooth(image):
    if cv2 is not None:
        return cv2.blur(image, (3, 3), borderType=cv2.BORDER_REPLICATE)
    padded = np.pad(image, ((1, 1), (1, 1), (0, 0)), mode='edge')
    return sum(padded[y:y+image.shape[0], x:x+image.shape[1]] for y in range(3) for x in range(3)) / 9


def pixels(image, block):
    h, w = image.shape[:2]
    block = max(1, block)
    padded = np.pad(image, ((0, (-h) % block), (0, (-w) % block), (0, 0)), mode='edge')
    small = padded.reshape(padded.shape[0]//block, block, padded.shape[1]//block, block, 3).mean(axis=(1, 3))
    return np.repeat(np.repeat(small, block, 0), block, 1)[:h, :w]


def sample(image, x, y):
    # Use the existing webcam OpenCV dependency; keep a NumPy fallback for tests.
    if cv2 is not None:
        return cv2.remap(image, np.asarray(x, dtype=np.float32), np.asarray(y, dtype=np.float32),
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # Bilinear interpolation avoids jagged curved distortions.
    h, w = image.shape[:2]
    x = np.clip(x, 0, w-1); y = np.clip(y, 0, h-1)
    x0 = x.astype(np.int32); y0 = y.astype(np.int32)
    x1 = np.minimum(x0+1, w-1); y1 = np.minimum(y0+1, h-1)
    fx = (x-x0).astype(np.float32)[..., None]; fy = (y-y0).astype(np.float32)[..., None]
    return (image[y0, x0]*(1-fx)+image[y0, x1]*fx)*(1-fy) + (image[y1, x0]*(1-fx)+image[y1, x1]*fx)*fy


class CreatorEffects:
    def __init__(self):
        self.reset()

    def reset(self):
        self.frames = deque(maxlen=12)
        self.previous = None
        self.last_time = None
        self.last_sample = None
        self.kind = None
        self.shape = None

    def apply(self, image, kind, now, animated, accent):
        if (kind != self.kind or image.shape != self.shape or not animated or
                self.last_time is not None and not 0 <= now-self.last_time <= .5):
            self.reset()
        self.kind, self.shape = kind, image.shape
        elapsed = now-self.last_time if self.last_time is not None else 1/30
        self.last_time = now
        h, w = image.shape[:2]
        y, x = np.mgrid[:h, :w].astype(np.float32)
        nx = (x-(w-1)/2)/max(w/2, 1); ny = (y-(h-1)/2)/max(h/2, 1)
        radius = np.sqrt(nx*nx+ny*ny)
        luminance = gray(image)
        grain = np.sin(x*12.9898+y*78.233)*43758.5453
        grain = (grain-np.floor(grain))-.5
        if kind == 'studio':
            effect = image*.88 + 20 + (smooth(image)-image)*.18
        elif kind == 'golden':
            effect = image*np.array([.88, 1.02, 1.1], np.float32)+np.array([0, 8, 14], np.float32)
        elif kind == 'cinema':
            shadows = 1-luminance[..., None]/255
            effect = (image-128)*1.08+128 + shadows*np.array([20, 10, -8]) + (1-shadows)*np.array([-8, 2, 14])
        elif kind == 'matte':
            effect = (luminance[..., None]*.2 + image*.8)*.82+24+grain[..., None]*4
        elif kind == 'highkey':
            effect = 255*np.sqrt(np.clip(image/255, 0, 1))*.9+18
        elif kind == 'rotoscope':
            from filters import _edges
            base = smooth(smooth(image))
            effect = (np.floor(base/42)*42+21)*(1-.85*(_edges(base)>.17)[..., None])
        elif kind == 'blueprint':
            from filters import _edges
            lines = np.maximum(_edges(image)*2, ((x%32==0)|(y%32==0))*.12)
            effect = np.array([65, 24, 8])+np.clip(lines, 0, 1)[..., None]*np.array([190, 210, 90])
        elif kind == 'risograph':
            paper = np.array([211, 237, 246], np.float32)
            ink1 = (1-luminance/255)*.85
            ink2 = np.roll((image[..., 2]-image[..., 0])/255, 2, axis=1)
            dots = np.where((x+y)%4==0, .83, 1)
            effect = paper-ink1[..., None]*np.array([45, 145, 210])*dots[..., None]-np.maximum(ink2, 0)[..., None]*np.array([150, 110, 10])+grain[..., None]*9
        elif kind == 'pencil':
            from filters import _edges
            graphite = 248-_edges(image)*200-(255-luminance)*.28
            graphite -= ((x+y)%6==0)*(255-luminance)*.13
            effect = graphite[..., None]*np.array([.94, .98, 1])+grain[..., None]*5
        elif kind == 'popart':
            palette = np.array([[35, 15, 45], [230, 70, 220], [40, 220, 255], accent[::-1]], np.float32)
            effect = palette[np.minimum((luminance/64).astype(int), 3)]
        elif kind == 'gameboy':
            base = gray(pixels(image, max(2, min(h,w)//80)))
            palette = np.array([[15, 56, 15], [48, 98, 48], [15, 172, 139], [15, 188, 155]], np.float32)
            effect = palette[np.minimum((base/64).astype(int), 3)]
        elif kind == 'crt':
            factor = 1+.12*radius**2
            effect = sample(image, nx*factor*w/2+(w-1)/2, ny*factor*h/2+(h-1)/2)
            phosphor = np.ones((h,w,3), np.float32)*.72
            for channel in range(3): phosphor[..., channel][(x.astype(int)%3)==channel] = 1.12
            effect = (effect*.85+smooth(image)*.15)*phosphor*np.where(y%3==0, .72, 1)[..., None]
            effect *= np.clip(1-.25*radius**2, .35, 1)[..., None]
        elif kind == 'super8':
            phase = now if animated else 0
            jitter = math.sin(phase*7)*.8 if animated else 0
            base = sample(image, x+jitter, y+math.sin(phase*5)*.6 if animated else y)
            filmgrain = np.sin(grain*93+phase*13)*7
            effect = (base*np.array([.82, .98, 1.08])+np.array([8, 9, 15])+filmgrain[..., None])*np.clip(1-.25*radius**2, .4, 1)[..., None]
        elif kind == 'earlycam':
            base = pixels(image, max(2, min(h,w)//60))
            effect = np.rint((base*.62+gray(base)[..., None]*.18+28)/16)*16
            effect -= ((x%16==0)|(y%16==0))[..., None]*8
        elif kind == 'dither':
            bayer = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])
            threshold = (bayer[y.astype(int)%4, x.astype(int)%4]+.5)*16
            effect = np.repeat((luminance>threshold)[..., None]*255, 3, axis=2)
        elif kind == 'thermal':
            palette = np.array([[40,0,0],[180,10,40],[130,20,210],[0,120,255],[20,240,255],[240,255,255]], np.float32)
            position = luminance/255*(len(palette)-1)
            lower = position.astype(int); upper = np.minimum(lower+1, len(palette)-1)
            blend = (position-lower)[..., None]
            effect = palette[lower]*(1-blend)+palette[upper]*blend
        elif kind in ('fisheye','bulge','pinch','swirl'):
            if kind == 'swirl':
                angle = np.arctan2(ny,nx)+2.4*np.maximum(0, 1-radius)**2
                sx, sy = radius*np.cos(angle), radius*np.sin(angle)
            else:
                power = {'fisheye':1.6, 'bulge':2.2, 'pinch':.55}[kind]
                factor = np.maximum(radius,.001)**(power-1)
                factor = np.where(radius<1, factor, 1)
                sx, sy = nx*factor, ny*factor
            effect = sample(image, sx*w/2+(w-1)/2, sy*h/2+(h-1)/2)
        elif kind == 'photocopier':
            sx = x+np.sin(y/max(h/12,1))*w*.025
            base = gray(sample(image, sx, y))
            effect = np.repeat(np.where(base+grain*35>145, 238, 22)[..., None], 3, 2).astype(np.float32)
            effect -= ((y.astype(int)%max(2,h//15))==0)[..., None]*22
        elif kind == 'datamosh':
            base = pixels(image, max(2, min(h,w)//40))
            if animated and self.previous is not None:
                shifted = np.roll(self.previous, max(1,w//80), axis=1)
                changed = np.abs(base-self.previous).mean(axis=2)>15
                blocks = ((x.astype(int)//16+y.astype(int)//16)%3)!=0
                decay = math.exp(-elapsed/.2)
                effect = np.where((changed & blocks)[..., None], base*(1-decay)+shifted*decay, base)
            else:
                effect = base.copy()
                effect[..., 2] = np.roll(base[..., 2], max(1,w//40), axis=1)
            if animated: self.previous = np.clip(effect,0,255).astype(np.uint8)
        elif kind == 'slitscan':
            if animated:
                if self.last_sample is None or now-self.last_sample>=.05:
                    self.frames.append(image.astype(np.uint8)); self.last_sample=now
                effect = image.copy()
                count=len(self.frames)
                for index, previous in enumerate(self.frames):
                    start=index*h//count; end=(index+1)*h//count
                    effect[start:end] = previous[start:end]
                # A subtle scan tint also identifies the effect before history fills.
                effect *= np.array([1.03,1,.97], np.float32)
            else:
                effect = sample(image, x+np.sin(y/max(h/7,1))*w*.06, y)
        elif kind == 'echo':
            from filters import _edges
            silhouette = np.maximum(_edges(image), (luminance>145)*.3)[..., None]
            current = silhouette*np.array(accent[::-1], np.float32)
            effect = image*.65+current*.6
            if animated and self.previous is not None:
                inset = sample(self.previous.astype(np.float32), (x-(w-1)/2)/.88+(w-1)/2, (y-(h-1)/2)/.88+(h-1)/2)
                mask=(np.abs(nx)<.88)&(np.abs(ny)<.88)
                current = np.maximum(current, inset*math.exp(-elapsed/.35)*mask[..., None])
                effect = image*.65+current*.6
            if animated: self.previous = np.clip(current,0,255).astype(np.uint8)
        else:
            return image
        return effect
