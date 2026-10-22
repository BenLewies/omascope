import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lib/webcam'))
from framing import Framer

class FramingTests(unittest.TestCase):
    def test_head_and_shoulders_margin(self):
        f=Framer(1920,1080)
        face=[800,280,180,220]
        f.observe([face],0); x,y,s=f.step(0)
        self.assertLess(abs((890-x)/s-.5),.01)
        self.assertGreater((280-y)/s,.1)
        self.assertLess((500-y)/s,.6)
        self.assertGreater(y+s,650)

    def test_smooth_follow_without_jumps(self):
        f=Framer(1920,1080)
        f.observe([[700,280,180,220]],0); before=f.step(0)
        f.observe([[1000,280,180,220]],.1); after=f.step(.1)
        self.assertGreater(after[0],before[0])
        self.assertLess(after[0]-before[0],100)
        for i in range(1,61):
            t=.1+i/30
            f.observe([[1000,280,180,220]],t); x,y,s=f.step(t)
        self.assertLess(abs((1090-x)/s-.5),.03)

    def test_no_face_eventually_widens(self):
        f=Framer(1920,1080); f.observe([[850,300,130,150]],0)
        initial=f.step(0)
        for i in range(1,180): x,y,s=f.step(i/30)
        self.assertGreater(s,initial[2]); self.assertGreater(s,1070)

    def test_bounds_at_all_edges(self):
        for face in ([0,0,180,220],[1740,0,180,220],[0,850,180,220],[1740,850,180,220]):
            f=Framer(1920,1080); f.observe([face],0); x,y,s=f.step(0)
            self.assertGreaterEqual(x,0); self.assertGreaterEqual(y,0)
            self.assertLessEqual(x+s,1920); self.assertLessEqual(y+s,1080)

    def test_nearby_face_retained_when_second_person_appears(self):
        f=Framer(1920,1080); f.observe([[700,280,180,220]],0); f.step(0)
        f.observe([[710,280,180,220],[1400,100,300,450]],.1)
        self.assertEqual(f.face[0],710)

    def test_brief_detection_loss_holds_target(self):
        f=Framer(1920,1080); f.observe([[700,280,180,220]],0); f.step(0)
        before=f.target[:]; f.observe([],.5); f.step(.5)
        self.assertEqual(f.target,before)

if __name__=='__main__': unittest.main()
