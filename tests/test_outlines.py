import json
from pathlib import Path
import re
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'lib/webcam'))
from outline_catalog import KINDS
from outline_effects import OutlineRenderer, CANVAS_SIZE, FACE_SIZE, PADDING
import overlay_settings

class EpicOutlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.renderer=OutlineRenderer()
        cls.face=np.full((FACE_SIZE,FACE_SIZE,3),(80,110,150),np.uint8)

    def test_catalog_matches_ui_and_settings(self):
        ui=(ROOT/'plugins/omascope.controls/OverlaySettings.qml').read_text()
        groups=json.JSONDecoder().raw_decode(re.search(r'readonly property var outlineFamilies:\s*([\s\S]*)',ui)[1])[0]
        listed=[key for group in groups.values() for key in group]
        self.assertEqual(set(listed),set(overlay_settings.CHOICES['outline']))
        self.assertEqual(len(listed),len(set(listed)))
        labels=json.loads((ROOT/'plugins/omascope.controls/i18n/en.json').read_text())
        for kind in KINDS:
            self.assertIn('outline.'+kind,labels)
            self.assertIn('outline.description.'+kind,labels)
            self.assertEqual(overlay_settings.validate({'outline':kind})['outline'],kind)

    def test_every_style_preserves_face_and_has_transparent_edges(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                layer=self.renderer.layer(kind,1.2)
                self.assertEqual(layer.shape,(CANVAS_SIZE,CANVAS_SIZE,4))
                self.assertEqual(layer.dtype,np.uint8)
                self.assertGreater(layer[:,:,3].sum(),0)
                self.assertFalse(layer[0,:,3].any())
                self.assertFalse(layer[-1,:,3].any())
                self.assertFalse(layer[:,0,3].any())
                self.assertFalse(layer[:,-1,3].any())
                self.assertFalse(layer[self.renderer.radius<231,3].any())
                self.assertTrue(layer[self.renderer.radius>241,3].any())
                result=self.renderer.compose(self.face,layer)
                center=CANVAS_SIZE//2
                np.testing.assert_array_equal(result[center-100:center+100,center-100:center+100,:3],self.face[140:340,140:340])
                self.assertTrue((result[center-100:center+100,center-100:center+100,3]==255).all())

    def test_reduced_motion_freezes_each_style(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                np.testing.assert_array_equal(self.renderer.layer(kind,0,animated=False),self.renderer.layer(kind,39,animated=False))

    def test_each_style_animates_and_loops(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                first=self.renderer.layer(kind,.25)
                self.assertFalse(np.array_equal(first,self.renderer.layer(kind,1.75)))
                np.testing.assert_array_equal(first,self.renderer.layer(kind,6.25))

    def test_custom_palette_and_alpha_composition(self):
        color=(30,100,180)
        layer=self.renderer.layer('inferno',1,palette=(color,color))
        active=layer[:,:,3]>0
        np.testing.assert_allclose(layer[active,:3],np.broadcast_to(color,(active.sum(),3)),atol=1)
        result=self.renderer.compose(self.face,layer)
        outside=(self.renderer.radius>241)&active
        np.testing.assert_array_equal(result[outside,3],layer[outside,3])
        self.assertTrue(np.allclose(result[outside,:3],layer[outside,:3],atol=1))

    def test_invalid_palette_and_outline_rejected(self):
        for value in ({'outline':'bad'},{'outline_palette':'bad'}):
            with self.assertRaises(ValueError):overlay_settings.validate(value)
        with self.assertRaises(ValueError):self.renderer.layer('bad',1)

    def test_player_raw_dimensions_match_canvas(self):
        from unittest.mock import patch
        import tracker
        with patch.object(tracker.subprocess, 'Popen') as process:
            tracker.player('medium')
        command=process.call_args.args[0]
        self.assertIn(f'--demuxer-rawvideo-w={CANVAS_SIZE}',command)
        self.assertIn(f'--demuxer-rawvideo-h={CANVAS_SIZE}',command)
        self.assertIn('--demuxer-rawvideo-mp-format=bgra',command)

    def test_fire_has_visible_body_and_tall_tips_throughout_cycle(self):
        # Guard the requested stronger silhouette without pinning an exact image.
        for kind in ('inferno','phoenix','ghostfire'):
            for time in (0,.75,1.5,3):
                with self.subTest(kind=kind,time=time):
                    layer=self.renderer.layer(kind,time)
                    body=(layer[:,:,3]>100)&(self.renderer.radius>251)
                    tips=(layer[:,:,3]>30)&(self.renderer.radius>265)
                    self.assertGreater(body.sum(),9000)
                    self.assertGreater(tips.sum(),1500)
