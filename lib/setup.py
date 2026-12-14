"""Reversible per-user integration. Package installation never writes to /home."""
import argparse,contextlib,datetime,fcntl,hashlib,json,os,subprocess,sys,tempfile,uuid
from pathlib import Path
SHARE=Path(os.environ.get('OSR_SHARE','/usr/share/omascope'))
LIB=Path(os.environ.get('OSR_LIB','/usr/lib/omascope'))
CONFIG=Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))
STATE=Path(os.environ.get('XDG_STATE_HOME',str(Path.home()/'.local/state')))/'omascope'
DATA=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'omascope'

def jsonc(text):
    # Strip comments and trailing commas only outside quoted strings.
    out=[];i=0;quoted=False;escape=False
    while i<len(text):
        ch=text[i]
        if quoted:
            out.append(ch)
            if escape:escape=False
            elif ch=='\\':escape=True
            elif ch=='"':quoted=False
            i+=1;continue
        if ch=='"':quoted=True
        if text[i:i+2]=='//':
            end=text.find('\n',i);i=len(text) if end<0 else end;continue
        if text[i:i+2]=='/*':
            end=text.find('*/',i+2)
            if end<0:raise ValueError('Unclosed JSONC comment')
            i=end+2;continue
        out.append(ch);i+=1
    text=''.join(out);out=[];i=0;quoted=False;escape=False
    while i<len(text):
        ch=text[i]
        if not quoted and ch==',':
            j=i+1
            while j<len(text) and text[j].isspace():j+=1
            if j<len(text) and text[j] in '}]':i+=1;continue
        out.append(ch)
        if escape:escape=False
        elif quoted and ch=='\\':escape=True
        elif ch=='"':quoted=not quoted
        i+=1
    return json.loads(''.join(out))

def digest(data):return hashlib.sha256(data).hexdigest()
def encoded(obj):return (json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode()

def setup_runtime():
    DATA.mkdir(parents=True,exist_ok=True)
    subprocess.run(['uv','venv','--allow-existing','--python','3.12',str(DATA/'venv')],check=True)
    subprocess.run(['uv','pip','install','--python',str(DATA/'venv/bin/python'),'--require-hashes','-r',str(SHARE/'requirements.lock')],check=True)

def plan(replace_custom=False):
    shell=CONFIG/'omarchy/shell.json'
    if shell.exists():config=json.loads(shell.read_text())
    else:config=json.loads(Path('/usr/share/omarchy/config/omarchy/shell.json').read_text())
    layout=config.setdefault('bar',{}).setdefault('layout',{})
    plugins=CONFIG/'omarchy/plugins'
    conflicts=[]
    replacements={'omarchy.menu':'omascope.menu'}
    for f in plugins.glob('*/manifest.json'):
        try:m=json.loads(f.read_text())
        except (OSError,ValueError):continue
        origin=m.get('omarchy',{}).get('clonedFrom')
        if origin in replacements and m['id']!=replacements[origin]:
            active=any(e.get('id')==m['id'] for section in layout.values() for e in section) or any(e.get('id')==m['id'] for e in config.get('plugins',[]))
            if active:
                if not replace_custom:conflicts.append(m['id'])
                else:replacements[m['id']]=replacements[origin]
    if conflicts:raise RuntimeError('Custom shell plugins are active: '+', '.join(conflicts)+'. Review backups and use setup --replace-shell-plugins to replace their active entries.')
    for section in layout.values():
        for entry in section:
            if entry.get('id') in replacements:entry['id']=replacements[entry['id']]
    if not any(e.get('id')=='omascope.controls' for section in layout.values() for e in section):
        layout.setdefault('right',[]).insert(0,{'id':'omascope.controls'})
    entries=config.setdefault('plugins',[])
    for e in entries:
        if e.get('id') in replacements:e['id']=replacements[e['id']]
    disabled=config.setdefault('disabledPlugins',[])
    for name in ['omarchy.menu']:
        if name not in disabled:disabled.append(name)
    config['disabledPlugins']=[n for n in disabled if n not in ('omascope.menu','omascope.controls')]
    # Migrate only our former daemon; leave third-party notification services alone.
    for entry in entries:
        if entry.get('id') == 'omascope.notifications': entry['id'] = 'toasty.notifications'
    changes={shell:encoded(config)}
    for source in (SHARE/'integrations/toasty').glob('*'):
        if source.is_file(): changes[CONFIG/'toasty'/source.name] = source.read_bytes()
    # Migrate preferences from the original personal customization, if present.
    old_settings=CONFIG/'omarchy/recording-settings.json'
    new_settings=CONFIG/'omarchy/omascope.json'
    if old_settings.exists() and not new_settings.exists():
        changes[new_settings]=old_settings.read_bytes()
    state_root=STATE.parent
    old_geometry=state_root/'circular-webcam/geometry.json'
    new_geometry=state_root/'omascope-webcam/geometry.json'
    if old_geometry.exists() and not new_geometry.exists():
        changes[new_geometry]=old_geometry.read_bytes()

    for source in (SHARE/'plugins').rglob('*'):
        if source.is_file():changes[plugins/source.relative_to(SHARE/'plugins')]=source.read_bytes()
    bindings=CONFIG/'hypr/omascope.lua';changes[bindings]=(SHARE/'config/omascope.lua').read_bytes()
    main=CONFIG/'hypr/hyprland.lua'
    text=main.read_text()
    line='require("hypr.omascope")'
    if line not in text:text+='\n-- Omascope integration (managed by omascope).\n'+line+'\n'
    changes[main]=text.encode()
    menu=CONFIG/'omarchy/extensions/omarchy-menu.jsonc'
    ext=jsonc(menu.read_text()) if menu.exists() else {}
    ext.update(json.loads((SHARE/'config/menu.json').read_text()));changes[menu]=encoded(ext)
    return changes

def reload_shell():
    subprocess.run(['hyprctl','reload'],check=True)
    errors=subprocess.check_output(['hyprctl','configerrors'],text=True).strip()
    if errors:raise RuntimeError('Hyprland reports configuration errors: '+errors)
    subprocess.run(['omarchy','restart','shell'],check=True)


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path, data, mode=None):
    """Replace one complete file, preserving permissions, then persist its directory."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if mode is None:
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            name = stream.name
            os.fchmod(stream.fileno(), mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync_directory(path.parent)
    finally:
        if name:
            Path(name).unlink(missing_ok=True)


def remove_file(path):
    path.unlink(missing_ok=True)
    sync_directory(path.parent)


def fingerprint(path):
    if path.is_symlink():
        return 'link:' + os.readlink(path)
    return digest(path.read_bytes()) if path.exists() else None


@contextlib.contextmanager
def setup_lock():
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'setup.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def recover_pending():
    """Undo an incomplete transaction; keep evidence if newer user edits conflict."""
    pending = STATE / 'pending.json'
    if not pending.exists():
        return False
    entries = json.loads(pending.read_text())['files']
    conflicts = [entry['path'] for entry in entries
                 if fingerprint(Path(entry['path'])) not in (entry['before_hash'], entry['after_hash'])]
    if conflicts:
        raise RuntimeError('Interrupted setup has newer edits; recovery kept its backups in '
                           + str(pending) + ': ' + ', '.join(conflicts))
    for entry in reversed(entries):
        path = Path(entry['path'])
        current_hash = fingerprint(path)
        if current_hash == entry['before_hash']:
            continue
        if current_hash != entry['after_hash']:
            raise RuntimeError('Recovery preserved a newer edit: ' + str(path))
        if entry.get('symlink') is not None:
            # Restore the original link, not a copy of its target.
            name = path.with_name(path.name + '.restore-' + uuid.uuid4().hex)
            try:
                name.symlink_to(entry['symlink'])
                os.replace(name, path)
                sync_directory(path.parent)
            finally:
                name.unlink(missing_ok=True)
        elif entry['before'] is None:
            remove_file(path)
        else:
            atomic_write(path, Path(entry['before']).read_bytes(), entry['mode'])
    remove_file(pending)
    return True


def apply_transaction(changes, reload=True):
    """Persist undo data before touching shared files, including the install journal."""
    backup = STATE / 'transactions' / uuid.uuid4().hex
    backup.mkdir(parents=True)
    sync_directory(backup.parent)
    sync_directory(STATE)
    entries = []
    for index, (path, data) in enumerate(changes.items()):
        before = backup / str(index) if path.exists() and not path.is_symlink() else None
        if before is not None:
            atomic_write(before, path.read_bytes(), 0o600)
        entries.append({'path': str(path), 'before': str(before) if before else None,
                        'symlink': os.readlink(path) if path.is_symlink() else None,
                        'before_hash': fingerprint(path),
                        'after_hash': digest(data) if data is not None else None,
                        'mode': path.stat().st_mode & 0o777 if path.exists() else 0o644})
    pending = STATE / 'pending.json'
    atomic_write(pending, encoded({'files': entries}), 0o600)
    try:
        for entry, (path, data) in zip(entries, changes.items()):
            if data is None:
                if path.exists() or path.is_symlink():
                    remove_file(path)
            else:
                atomic_write(path, data, entry['mode'])
        if reload:
            reload_shell()
        remove_file(pending)
    except BaseException:
        recover_pending()
        if reload:
            # Restore the live desktop as well as its files when a reload failed.
            try:
                reload_shell()
            except Exception as exc:
                print('Configuration restored; desktop reload still failed: ' + str(exc), file=sys.stderr)
        raise


def setup(args):
    with setup_lock():
        if recover_pending() and not args.no_reload:
            reload_shell()
        changes=plan(args.replace_shell_plugins)
        if not args.skip_runtime:setup_runtime()
        journal=STATE/'installation.json'
        records=json.loads(journal.read_text()) if journal.exists() else {}
        backup=STATE/'backups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup.mkdir(parents=True)
        for i,(path,data) in enumerate(changes.items()):
            key=str(path)
            if key not in records:
                saved=backup/str(i)
                if path.exists():atomic_write(saved,path.read_bytes(),0o600)
                records[key]={'backup':str(saved) if saved.exists() else None}
            elif path.exists() and digest(path.read_bytes())!=records[key]['sha256']:
                atomic_write(backup/(str(i)+'.user-edits'),path.read_bytes(),0o600)
            records[key]['sha256']=digest(data)
        changes[journal]=encoded(records)
        apply_transaction(changes,reload=not args.no_reload)
    print('Omascope enabled. Configuration backups: '+str(STATE/'backups'))


def disable(args):
    with setup_lock():
        if recover_pending() and not args.no_reload:
            reload_shell()
        journal=STATE/'installation.json'
        if not journal.exists():print('No managed installation found.');return
        records=json.loads(journal.read_text())
        conflicts=[name for name,entry in records.items() if Path(name).exists() and digest(Path(name).read_bytes())!=entry['sha256']]
        if conflicts:
            print('Omascope left enabled to avoid a partial rollback. These files contain newer edits:')
            for name in conflicts:print(name)
            print('Compare with backups before removing the managed integration.')
            return
        changes={Path(name):Path(entry['backup']).read_bytes() if entry['backup'] else None
                 for name,entry in records.items()}
        changes[journal]=None
        apply_transaction(changes,reload=not args.no_reload)
    print('Managed files restored where unchanged. Recordings and preferences were kept.')

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','setup-runtime','disable'])
    p.add_argument('--replace-shell-plugins',action='store_true');p.add_argument('--skip-runtime',action='store_true');p.add_argument('--no-reload',action='store_true')
    args=p.parse_args()
    if args.action=='setup':setup(args)
    elif args.action=='disable':disable(args)
    else:setup_runtime()

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Omascope setup failed: {exc}', file=sys.stderr)
        sys.exit(1)
