"""Procedural transparent outline loops. No powers, triggers, or camera access."""
import math
import numpy as np
from outline_catalog import KINDS, PALETTES

FACE_SIZE = 480
PADDING = 48
CANVAS_SIZE = FACE_SIZE + 2 * PADDING


def _rgb(hex_color):
    return np.array([int(hex_color[i:i+2],16) for i in (5,3,1)], np.float32)


def _band(distance, center, width):
    return np.clip(1-np.abs(distance-center)/max(width, .5), 0, 1)


class OutlineRenderer:
    def __init__(self):
        y,x = np.mgrid[:CANVAS_SIZE,:CANVAS_SIZE].astype(np.float32)
        center = (CANVAS_SIZE-1)/2
        radius = np.hypot(x-center,y-center)
        self.mask = (radius >= 231) & (radius <= 281)
        self.radius = radius
        self.r = radius[self.mask]-239.5
        self.a = np.arctan2(y-center,x-center)[self.mask]
        self.x = x[self.mask]-center
        self.y = y[self.mask]-center
        self.face_alpha = np.clip(239.5-radius[PADDING:PADDING+FACE_SIZE,PADDING:PADDING+FACE_SIZE],0,1)

    def _fire_layer(self,kind,now,period=6,width=4,animated=True,palette=None):
        t=(now%period)/period*math.tau if animated else 0
        n=CANVAS_SIZE; center=(n-1)/2
        opacity=np.zeros((n,n),np.float32)
        warmth=np.zeros((n,n),np.float32)
        count={'inferno':24,'phoenix':20,'ghostfire':28}[kind]
        for i in range(count):
            angle=i*math.tau/count+.035*math.sin(i*2.399)
            bx=center+238*math.cos(angle); by=center+238*math.sin(angle)
            bias=.4+.6*max(0,math.sin(angle))
            pulse=.8+.2*math.sin(t*2+i*2.399)*math.sin(t+i*.71)
            height=(205 if kind=='ghostfire' else 265 if kind=='phoenix' else 235)*bias*pulse*(.72+.28*abs(math.sin(i*2.399)))+25
            breadth=(20 if kind=='ghostfire' else 28 if kind=='phoenix' else 24)+width*.5
            x0=max(0,int(bx-breadth-18)); x1=min(n,int(bx+breadth+19))
            y0=max(0,int(by-height-2)); y1=min(n,int(by+2))
            y,x=np.mgrid[y0:y1,x0:x1].astype(np.float32)
            z=(by-y)/height
            # Roots never change location. Sway stays within each upright plume.
            sway=np.sin(np.clip(z,0,1)*math.pi)*(11*np.sin(z*5-t*2+i*1.7)+4*np.sin(z*11-t*3+i))
            spread=(2+breadth*np.clip(1-z,0,1)**.8)*(.88+.12*np.sin(z*9-t*2+i))
            cross=np.clip(1-np.abs(x-bx-sway)/spread,0,1)
            plume=cross**.55*np.clip((1-z)*3,0,1)*np.clip((z+.025)/.07,0,1)*(z<=1)
            core=np.clip(cross*(1-z*.75),0,1)
            region=opacity[y0:y1,x0:x1]; colors=warmth[y0:y1,x0:x1]
            stronger=plume>region
            colors[stronger]=core[stronger]
            np.maximum(region,plume*.94,out=region)
        ring=np.clip(1-np.abs(self.radius-239.5)/max(width,3),0,1)
        core=ring>opacity
        warmth[core]=1
        opacity=np.maximum(opacity,ring)
        # Keep the outer canvas transparent, but permit flames over the face.
        opacity*=np.clip((281-self.radius)/8,0,1)
        first,second=PALETTES[kind]
        def bgr(value):return np.array([int(value[j:j+2],16) for j in (5,3,1)],np.float32)
        first,second=(bgr(first),bgr(second)) if palette is None else palette
        color=np.asarray(first)*(1-warmth[:,:,None])+np.asarray(second)*warmth[:,:,None]
        result=np.zeros((n,n,4),np.uint8)
        result[:,:,:3]=np.clip(color,0,255).astype(np.uint8)
        result[:,:,3]=np.rint(opacity*255).astype(np.uint8)
        return result


    def layer(self, kind, now, period=6, width=4, animated=True, palette=None):
        if kind not in KINDS:
            raise ValueError('Unknown outline style')
        if kind in ('inferno','phoenix','ghostfire'):
            return self._fire_layer(kind,now,period,width,animated,palette)
        t = (now % period)/period*math.tau if animated else 0.
        r,a,x,y = self.r,self.a,self.x,self.y
        base = _band(r,0,max(1,width))
        light = base*.65
        mix = (np.sin(a-t)+1)*.5
        # A small, bounded radial region is evaluated, not the face or full frame.
        if kind == 'plasma':
            arc = 9+5*np.sin(11*a+t*2)+2*np.sin(53*a-t*4)
            light=np.maximum(base*.4,_band(r,arc,1.7))
            light=np.maximum(light,_band(r,arc+4,5)*.2)
            mix=np.clip(light,0,1)
        elif kind == 'solar':
            loops = 4+21*np.abs(np.sin(6*a-t))**3
            light=np.maximum(base,_band(r,loops,2.7)*(.45+.55*np.sin(a*9+t)**2))
            light+=np.clip(1-r/28,0,1)*(r>0)*.12
        elif kind == 'aurora':
            for i in range(3):
                ribbon=6+i*6+5*np.sin(3*a-t+i)+3*np.sin(8*a+t)
                light=np.maximum(light,_band(r,ribbon,4)*(.7-i*.12))
            mix=(np.sin(a*3-t+r*.15)+1)/2
        elif kind == 'frost':
            sector=(a*18/math.tau)%1
            crystal=6+24*(1-abs(sector-.5)*2)
            light=np.maximum(base,_band(r,crystal,1.5))
            veins=(np.abs(np.sin(a*36))<.075)&(r>0)&(r<crystal)
            light=np.maximum(light,veins*.8)
            mix=.65+.3*np.sin(a*7-t)**2
        elif kind == 'thunder':
            clouds=6+5*np.sin(a*14)+3*np.sin(a*27-t*.3)
            light=np.maximum(base*.5,_band(r,clouds,8)*.6)
            # Local traveling bolts, no full-frame flashes.
            gate=np.maximum(0,np.cos(a*3-t))**18
            bolt=_band(r,12+7*np.sin(a*39+t),1.2)*gate
            light=np.maximum(light,bolt);mix=np.maximum(.2,bolt)
        elif kind == 'lava':
            crust=_band(r,5,11)
            cracks=np.maximum(0,1-np.abs(np.sin(a*23+np.sin(r*.4)))/.14)
            light=np.maximum(base*.3,crust*(.14+cracks*.8))
            mix=cracks*(.7+.3*np.sin(a*5-t)**2)
        elif kind in ('blackhole','eventhorizon'):
            spiral=6+((a-t+r*.09)%math.tau)*3.8
            light=np.maximum(base*.6,_band(r,spiral,3)*.7)
            light=np.maximum(light,_band(r,4,2)*(.4+.6*np.cos(a-t)**2))
            if kind=='eventhorizon':
                light=np.maximum(light,_band(r,18+7*np.sin(a*2-t),1.2))
                mix=(np.sin(a*4+r*.2-t*2)+1)/2
            else:
                light*=.5+.5*np.cos(a)**2
                mix=np.clip((r+3)/32,0,1)
        elif kind == 'celestial':
            light=np.maximum(base*.35,_band(r,17,1)*.4)
            for i in range(7):
                angle=t*(.25+i*.07)+i*2.399
                radius=250+i%3*8
                size=3+i%3*3
                d=np.hypot(x-radius*math.cos(angle),y-radius*math.sin(angle))
                light=np.maximum(light,np.clip(size-d,0,1))
            mix=(np.sin(a*5)+1)/2
        elif kind == 'prismatic':
            facets=np.floor((a-t*.18)*16/math.tau)
            shell=_band(r,10+3*np.cos(a*16-t*2),10)
            light=np.maximum(base*.7,shell*(.45+.55*np.cos(facets*.8+t)**2))
            mix=(np.sin(facets*2.4+t*.7)+1)/2
        elif kind == 'runes':
            local=((a-t*.15)*16/math.tau+.5)%1-.5
            bars=((abs(local)<.045)&(r>5)&(r<23))
            cross=(abs(r-12-local*15)<1.2)&(abs(local)<.2)
            cap=(abs(r-21)<1)&(abs(local)<.14)
            light=np.maximum(base*.45,(bars|cross|cap)*(.65+.25*np.sin(a*3-t)**2))
            mix=np.clip((r+2)/26,0,1)
        elif kind == 'symbiote':
            tendril=6+12*(.5+.5*np.sin(a*9-t))**3
            light=np.maximum(base*.8,_band(r,tendril,5))
            light=np.maximum(light,_band(r,6+6*np.sin(a*17+t),2)*.65)
            mix=np.maximum(0,np.sin(a*7-t+r*.2))**10
        elif kind == 'dragon':
            scale=((a-t*.07)*28/math.tau)%1
            edge=5+9*np.sin(scale*math.pi)
            light=np.maximum(base*.6,_band(r,edge,4))
            light=np.maximum(light,_band(r,edge+10,3)*.7)
            mix=np.maximum(0,np.cos(a-t))**6
        elif kind == 'bioluminescent':
            vein=6+6*np.sin(a*7+np.sin(a*3-t))
            pulse=.35+.65*np.maximum(0,np.cos(a*3-t))**4
            light=np.maximum(base*.4,_band(r,vein,2.5)*pulse)
            light=np.maximum(light,_band(r,15+5*np.sin(a*11+t*.3),1.6)*pulse)
            mix=(np.sin(a*5-t)+1)/2
        elif kind == 'ink':
            brush=3+3*np.sin(a*25)+2*np.sin(a*61)
            drip=5+24*np.maximum(0,np.sin(a*11-t*.4))**12*np.maximum(0,np.sin(a))
            light=np.maximum(_band(r,brush,4),np.clip((drip-r)/np.maximum(drip,1),0,1)*(r>=0)*.9)
            mix=.25+.5*np.sin(a*4-t*.3)**2
        elif kind == 'spectral':
            local=((a-t*.08)*7/math.tau+.5)%1-.5
            palm=(abs(local)<.19)&(r>10)&(r<23)
            fingers=(np.cos(local*math.pi*24)>.25)&(abs(local)<.19)&(r>-3)&(r<14)
            light=np.maximum(base*.2,(palm|fingers)*(.3+.5*np.sin(a*3-t)**2))
            mix=np.clip(r/25,0,1)
        elif kind == 'chrome':
            shell=_band(r,5,9)
            reflection=(.5+.5*np.sin(a*3-t+r*.15))**4
            light=np.maximum(base*.5,shell*(.45+.55*reflection));mix=reflection
        elif kind == 'glitch':
            segment=np.floor(a*24/math.tau)
            shift=4+6*np.sin(segment*13+np.floor(t*3))
            gaps=np.cos(segment*7+np.floor(t*2))>-.4
            light=np.maximum(base*.25,_band(r,shift,3)*gaps)
            light=np.maximum(light,_band(r,shift+10,1)*gaps*.65)
            mix=(segment%2).astype(np.float32)
        elif kind == 'comet':
            behind=(t-a)%math.tau
            tail=np.exp(-behind*1.7)
            light=np.maximum(base*.25,_band(r,5,2.5)*tail)
            light=np.maximum(light,np.clip(1-np.hypot(x-245*math.cos(t),y-245*math.sin(t))/5,0,1))
            mix=tail
        elif kind == 'shattered':
            sector=np.floor(a*22/math.tau)
            local=(a*22/math.tau)%1
            offset=7+6*np.sin(t+sector*2.4)**2
            shard=(r>offset)&(r<offset+17*(1-local))&(local>.15)
            light=np.maximum(base*.2,shard*(.45+.5*np.sin(sector+t)**2))
            mix=(np.sin(sector*1.7-t)+1)/2
        elif kind == 'reactor':
            segment=(a-t*.2)*12/math.tau%1
            vents=(segment>.12)&(segment<.85)
            light=np.maximum(base,_band(r,13,5)*vents*.75)
            light=np.maximum(light,_band(r,23,1.4)*(.4+.6*np.cos(a*4+t)**2))
            mix=np.maximum(0,np.cos(a*3-t))**4
        elif kind == 'blossom':
            branch=3+3*np.sin(a*5)
            light=np.maximum(base*.4,_band(r,branch,1.6)*.65)
            for i in range(16):
                phase=(t/math.tau+i/16)%1
                angle=i*2.399
                px=247*math.cos(angle)+phase*8
                py=247*math.sin(angle)+phase*18
                dx=x-px;dy=y-py
                petals=np.clip(1-np.hypot(dx,dy)/(6+2*np.cos(np.arctan2(dy,dx)*5)),0,1)
                light=np.maximum(light,petals*(1-phase*.6))
            mix=np.clip((r+5)/18,0,1)
        elif kind == 'relic':
            engraved=(.5+.5*np.sin(a*48))*.5
            light=np.maximum(_band(r,4,6)*(.55+engraved),_band(r,12,1.3))
            gems=(np.abs(np.sin(a*8))<.16)&(r>1)&(r<9)
            glint=np.maximum(0,np.cos(a-t))**40
            light=np.maximum(light,gems*.85)+_band(r,4,8)*glint*.2
            mix=np.clip(engraved+glint,0,1)
        elif kind == 'paper':
            for i in range(4):
                fold=2+i*6+3*np.sin(a*(5+i)-t*.15+i)
                light=np.maximum(light,_band(r,fold,3)*(.9-i*.12))
            mix=(np.floor((a-t*.1)*10/math.tau)%3)/2
        else:
            raise AssertionError(kind)
        pair=PALETTES[kind]
        first,second=(_rgb(pair[0]),_rgb(pair[1])) if palette is None else palette
        # Halo fades out before the canvas edge; the central camera is never painted.
        opacity=np.clip(light,0,1)*np.clip((41-r)/5,0,1)
        colors=np.asarray(first)*(1-mix[:,None])+np.asarray(second)*mix[:,None]
        rgba=np.zeros((CANVAS_SIZE,CANVAS_SIZE,4),np.uint8)
        rgba[self.mask,:3]=np.clip(colors,0,255).astype(np.uint8)
        rgba[self.mask,3]=np.rint(opacity*255).astype(np.uint8)
        return rgba

    def compose(self, face, layer=None):
        if face.shape != (FACE_SIZE,FACE_SIZE,3):
            raise ValueError('Expected a 480x480 BGR camera frame')
        canvas=np.zeros((CANVAS_SIZE,CANVAS_SIZE,4),np.uint8)
        region=canvas[PADDING:PADDING+FACE_SIZE,PADDING:PADDING+FACE_SIZE]
        region[:,:,:3]=face
        region[:,:,3]=np.rint(self.face_alpha*255).astype(np.uint8)
        if layer is not None:
            # Fire may cover the face; other styles retain their annular masks.
            mask = layer[:,:,3] > 0
            # Straight-alpha source-over; retain translucent particles outside the circle.
            sa=layer[mask,3:4].astype(np.float32)/255
            da=canvas[mask,3:4].astype(np.float32)/255
            alpha=sa+da*(1-sa)
            color=(layer[mask,:3]*sa+canvas[mask,:3]*da*(1-sa))/np.maximum(alpha,1e-6)
            canvas[mask,:3]=np.rint(color).astype(np.uint8)
            canvas[mask,3]=np.rint(alpha[:,0]*255).astype(np.uint8)
        return canvas
