import argparse,hashlib,importlib.util,json,os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'lib/webcam'))
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
setup=load('setup_osr',ROOT/'lib/setup.py')
control=load('control_osr',ROOT/'lib/control.py')
geometry=load('geometry_osr',ROOT/'lib/webcam/geometry.py')
hover=load('hover_osr',ROOT/'lib/webcam/hover_state.py')

class PackageTests(unittest.TestCase):
    def test_setup_cli_entrypoint(self):
        result=subprocess.run([sys.executable,str(ROOT/'lib/setup.py'),'--help'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('--no-reload',result.stdout)
        result=subprocess.run([sys.executable,str(ROOT/'lib/setup.py'),'invalid-action'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)

    def test_model_checksum(self):
        source=json.loads((ROOT/'lib/webcam/MODEL-SOURCE.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/'lib/webcam/yunet.onnx').read_bytes()).hexdigest(),source['sha256'])
    def test_jsonc_strings_comments_and_trailing_commas(self):
        value=setup.jsonc('{// hi\n"url":"https://x/a,]",/*comment*/"x":[1,2,],}')
        self.assertEqual(value,{'url':'https://x/a,]','x':[1,2]})
    def test_settings_persist_and_invalid_folder_preserves_value(self):
        with tempfile.TemporaryDirectory() as d,patch.object(control,'CONFIG',Path(d)/'settings.json'):
            folder=Path(d)/'folder with spaces'
            control.main(['set','folder',json.dumps(str(folder))])
            self.assertEqual(control.settings()['folder'],str(folder))
            self.assertTrue(folder.is_dir())
            with self.assertRaises(ValueError):control.main(['set','folder','"relative"'])
            self.assertEqual(control.settings()['folder'],str(folder))
    def test_start_flags(self):
        self.assertEqual(control.start_args(dict(capture='region',desktop_audio=False,microphone=False,webcam=False)),[])
        args=control.start_args(control.DEFAULT)
        self.assertEqual(args[:-1],['--fullscreen','--with-desktop-audio','--with-microphone-audio','--with-webcam'])
        self.assertEqual(json.loads(args[-1].removeprefix('--encoding=')), control.DEFAULT['encoding'])
    def test_geometry_roundtrip_and_removed_monitor(self):
        m=dict(name='A',id=0,x=-1920,y=0,width=1920,height=1080,scale=1)
        saved=geometry.saved_geometry(dict(at=[-1700,301],size=[359,359]),m)
        self.assertEqual(geometry.restored_geometry(saved,[m]),(-1700,301,359,359))
        small=dict(name='B',id=1,x=0,y=0,width=300,height=250,scale=1)
        self.assertEqual(geometry.restored_geometry(saved,[small]),(50,0,250,250))
    def test_hover_excludes_transparent_corners(self):
        m=[dict(id=0,name='A',x=0,y=0,width=1920,height=1080,scale=1)]
        c=[dict(title='Omascope Webcam',monitor=0,at=[100,100],size=[200,200])]
        self.assertTrue(hover.snapshot(c,dict(x=200,y=200),m)['hovered'])
        self.assertFalse(hover.snapshot(c,dict(x=100,y=100),m)['hovered'])
    def test_plugin_manifests_and_paths(self):
        for p in (ROOT/'plugins').glob('*/manifest.json'):
            m=json.loads(p.read_text());self.assertTrue(m['id'].startswith('omascope.'))
            for v in m['entryPoints'].values():self.assertTrue((p.parent/v).exists())
    def test_no_personal_paths_in_runtime(self):
        for base in ['lib','plugins','config']:
            for p in (ROOT/base).rglob('*'):
                if p.is_file() and p.suffix not in ('.onnx','.pyc') and '__pycache__' not in p.parts:
                    self.assertNotIn('/home/bjl',p.read_text())
    def test_setup_restore_and_migration(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);cfg=base/'config';state=base/'state/omascope'
            (cfg/'omarchy/extensions').mkdir(parents=True);(cfg/'hypr').mkdir()
            shell=cfg/'omarchy/shell.json';shell.write_text('{"bar":{"layout":{"left":[{"id":"omarchy.menu"}],"right":[]}}}')
            main=cfg/'hypr/hyprland.lua';main.write_text('-- personal\n')
            menu=cfg/'omarchy/extensions/omarchy-menu.jsonc';menu.write_text('{"personal.test":{"label":"Keep"}}')
            (cfg/'omarchy/recording-settings.json').write_text('{"folder":"/tmp/My Recordings"}')
            original={p:p.read_bytes() for p in (shell,main,menu)}
            args=argparse.Namespace(replace_shell_plugins=False,skip_runtime=True,no_reload=True)
            with patch.object(setup,'CONFIG',cfg),patch.object(setup,'STATE',state),patch.object(setup,'SHARE',ROOT):
                setup.setup(args);setup.setup(args)
                self.assertEqual(main.read_text().count('require("hypr.omascope")'),1)
                self.assertEqual(json.loads(menu.read_text())['personal.test']['label'],'Keep')
                self.assertEqual(json.loads((cfg/'omarchy/omascope.json').read_text())['folder'],'/tmp/My Recordings')
                setup.disable(args)
                for p,data in original.items():self.assertEqual(p.read_bytes(),data)
    def test_preserve_later_edits_on_disable(self):
        with tempfile.TemporaryDirectory() as d:
            state=Path(d);target=state/'personal';target.write_text('my edits')
            (state/'installation.json').write_text(json.dumps({str(target):{'sha256':setup.digest(b'old'),'backup':None}}))
            with patch.object(setup,'STATE',state):setup.disable(argparse.Namespace(no_reload=True))
            self.assertEqual(target.read_text(),'my edits')
