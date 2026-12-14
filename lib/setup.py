"""Reversible per-user integration. Package installation never writes to /home."""
import argparse,contextlib,ctypes,datetime,fcntl,hashlib,json,os,subprocess,sys,tempfile,uuid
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
    changes=ChangePlan()
    shell=CONFIG/'omarchy/shell.json'
    shell_data=changes.read(shell)
    if shell_data is not None:config=json.loads(shell_data)
    else:config=json.loads(Path('/usr/share/omarchy/config/omarchy/shell.json').read_text())
    layout=config.setdefault('bar',{}).setdefault('layout',{})
    plugins=CONFIG/'omarchy/plugins'
    conflicts=[]
    replacements={'omarchy.menu':'omascope.menu'}
    for f in plugins.glob('*/manifest.json'):
        try:m=json.loads(changes.read(f))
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
    changes[shell]=encoded(config)
    for source in (SHARE/'integrations/toasty').glob('*'):
        if source.is_file(): changes[CONFIG/'toasty'/source.name] = source.read_bytes()
    # Migrate preferences from the original personal customization, if present.
    old_settings=CONFIG/'omarchy/recording-settings.json'
    new_settings=CONFIG/'omarchy/omascope.json'
    if old_settings.exists() and changes.read(new_settings) is None:
        changes[new_settings]=changes.read(old_settings)
    state_root=STATE.parent
    old_geometry=state_root/'circular-webcam/geometry.json'
    new_geometry=state_root/'omascope-webcam/geometry.json'
    if old_geometry.exists() and changes.read(new_geometry) is None:
        changes[new_geometry]=changes.read(old_geometry)

    for source in (SHARE/'plugins').rglob('*'):
        if source.is_file():changes[plugins/source.relative_to(SHARE/'plugins')]=source.read_bytes()
    bindings=CONFIG/'hypr/omascope.lua';changes[bindings]=(SHARE/'config/omascope.lua').read_bytes()
    main=CONFIG/'hypr/hyprland.lua'
    text=changes.read(main).decode()
    line='require("hypr.omascope")'
    if line not in text:text+='\n-- Omascope integration (managed by omascope).\n'+line+'\n'
    changes[main]=text.encode()
    menu=CONFIG/'omarchy/extensions/omarchy-menu.jsonc'
    menu_data=changes.read(menu)
    ext=jsonc(menu_data.decode()) if menu_data is not None else {}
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
        return 'link:' + os.readlink(path) + ':' + digest(path.read_bytes())
    return digest(path.read_bytes()) if path.exists() else None


@contextlib.contextmanager
def setup_lock():
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'setup.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def recover_legacy_pending():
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



class ConcurrentEdit(RuntimeError):
    pass


def snapshot(path):
    """Capture the bytes used to derive a replacement, not a later backup read."""
    path = Path(path)
    for _ in range(3):
        try:
            before = path.lstat()
        except FileNotFoundError:
            return {'data': None, 'hash': None, 'mode': 0o644, 'symlink': None}
        link = os.readlink(path) if path.is_symlink() else None
        data = path.read_bytes()
        after = path.lstat()
        if (before.st_ino, before.st_mtime_ns, before.st_size) == (after.st_ino, after.st_mtime_ns, after.st_size):
            key = ('link:' + link + ':' if link is not None else '') + digest(data)
            return {'data': data, 'hash': key, 'mode': path.stat().st_mode & 0o777, 'symlink': link}
    raise ConcurrentEdit('Configuration changed while reading: ' + str(path))


class ChangePlan(dict):
    def __init__(self, values=()):
        super().__init__()
        self.snapshots = {}
        for path, data in dict(values).items():
            self[path] = data

    def read(self, path):
        if path not in self.snapshots:
            self.snapshots[path] = snapshot(path)
        return self.snapshots[path]['data']

    def __setitem__(self, path, data):
        self.read(path)
        super().__setitem__(path, data)

    def verify(self):
        for path, original in self.snapshots.items():
            if fingerprint(path) != original['hash']:
                raise ConcurrentEdit('Configuration changed since planning; retry setup: ' + str(path))


def rename_guarded(source, destination, exchange=False):
    """Linux atomic exchange / no-replace: never discard a racing writer's file."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    flags = 2 if exchange else 1  # RENAME_EXCHANGE / RENAME_NOREPLACE
    if rename(-100, os.fsencode(source), -100, os.fsencode(destination), flags) != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))
    sync_directory(Path(destination).parent)


def identity(path):
    try:
        info = path.lstat()
        return [info.st_dev, info.st_ino]
    except FileNotFoundError:
        return None


def apply_entry(entry):
    path, swap = Path(entry['path']), Path(entry['swap'])
    if fingerprint(path) != entry['before_hash']:
        raise ConcurrentEdit('Configuration changed before replacement: ' + str(path))
    if entry['after_hash'] is None:
        if entry['before_hash'] is not None:
            rename_guarded(path, swap)
    elif entry['before_hash'] is None:
        rename_guarded(swap, path)
    else:
        rename_guarded(swap, path, exchange=True)
    # The displaced file is the exact inode replaced by the kernel. Inspect it
    # too, closing the gap between the preceding check and the atomic rename.
    if entry['before_hash'] is not None and fingerprint(swap) != entry['before_hash']:
        raise ConcurrentEdit('Concurrent save preserved during replacement: ' + str(path))


def restore_entry(entry):
    """Rollback without replacing a concurrently saved destination.

    The displaced inode and a predeclared rescue path survive process death.
    No-replace renames let a new writer win even during rollback itself.
    """
    path, swap, rescue = (Path(entry[key]) for key in ('path', 'swap', 'rescue'))
    stage_id = entry['stage_id']
    # A replacement still in its staging slot was never applied.
    if stage_id is not None and identity(swap) == stage_id:
        return
    # Likewise, an absent deletion staging slot means no removal took place.
    if stage_id is None and not (swap.exists() or swap.is_symlink()):
        return
    if stage_id is not None and identity(rescue) is None and identity(path) is None:
        # We have not moved the installed file to rescue: its absence is a
        # concurrent deletion, not a gap created by our own recovery.
        raise ConcurrentEdit('Concurrent deletion preserved; recovery files retained: ' + str(path))
    if identity(rescue) is None and identity(path) == stage_id and stage_id is not None:
        rename_guarded(path, rescue)
    if identity(rescue) is not None:
        # A save may have raced the move to rescue. Restore that newer value,
        # rather than the old snapshot, unless an even newer save already won.
        if identity(rescue) != stage_id or fingerprint(rescue) != entry['after_hash']:
            if identity(path) is None:
                rename_guarded(rescue, path)
            raise ConcurrentEdit('Newer configuration preserved; recovery files retained: ' + str(path))
    if identity(path) is not None:
        # Never replace a file not proven to be the one installed by this step.
        if fingerprint(path) == entry['before_hash']:
            return
        raise ConcurrentEdit('Newer configuration preserved; recovery files retained: ' + str(path))
    if entry['before_hash'] is not None and identity(swap) is not None:
        try:
            rename_guarded(swap, path)
        except FileExistsError:
            raise ConcurrentEdit('Concurrent save won during recovery: ' + str(path))


def cleanup_staging(entries):
    for entry in entries:
        for key in ('swap', 'rescue'):
            path = Path(entry[key])
            if identity(path) is not None:
                remove_file(path)


def retained_files(transaction):
    files = []
    for entry in transaction['files']:
        for key in ('swap', 'rescue'):
            path = Path(entry[key])
            file_id = identity(path)
            if file_id is not None:
                expected = entry['after_hash'] if file_id == entry['stage_id'] else entry['before_hash']
                files.append({'original': entry['path'], 'retained': str(path),
                              'identity': file_id, 'expected_hash': expected})
    return files


def retain_transaction(transaction, status):
    """Keep the actual displaced inodes, including any writes that finish later.

    A byte-copy backup is insufficient: another settings writer can still hold
    an open descriptor to the displaced inode, even after reload has returned.
    """
    archive = Path(transaction.get('archive', STATE / 'transactions' / uuid.uuid4().hex / 'retained.json'))
    record = {'schema': 1, 'status': status, 'files': retained_files(transaction)}
    atomic_write(archive, encoded(record), 0o600)
    sync_directory(archive.parent.parent)
    return archive


def settings_recovery(export=None):
    """List retained saves, or export changed copies without editing live settings."""
    files = []
    for archive in sorted((STATE / 'transactions').glob('*/retained.json')):
        record = json.loads(archive.read_text())
        for item in record['files']:
            path = Path(item['retained'])
            available = identity(path) == item['identity']
            files.append(dict(item, archive=str(archive), status=record['status'],
                              available=available,
                              changed=available and fingerprint(path) != item['expected_hash']))
    pending = STATE / 'pending.json'
    if pending.exists():
        record = json.loads(pending.read_text())
        if record.get('schema') == 2:
            for item in retained_files(record):
                files.append(dict(item, archive=str(pending), status='pending', available=True,
                                  changed=fingerprint(Path(item['retained'])) != item['expected_hash']))
    if export is not None:
        destination = Path(export).expanduser()
        # Never overwrite an existing export or any live configuration directory.
        destination.mkdir(mode=0o700, parents=True, exist_ok=False)
        for index, item in enumerate(files):
            if item['changed']:
                source = Path(item['retained'])
                if identity(source) != item['identity']:
                    raise ConcurrentEdit('Retained file changed identity: ' + str(source))
                copy = destination / (str(index) + '-' + Path(item['original']).name)
                atomic_write(copy, snapshot(source)['data'], 0o600)
                item['exported'] = str(copy)
        atomic_write(destination / 'manifest.json', encoded({'files': files}), 0o600)
    return files


def recover_pending():
    pending = STATE / 'pending.json'
    if not pending.exists():
        return False
    transaction = json.loads(pending.read_text())
    entries = transaction['files']
    if transaction.get('schema') != 2:
        return recover_legacy_pending()
    archive = Path(transaction['archive']) if transaction.get('archive') else None
    if archive is not None and archive.exists():
        # The durable completion record is the commit point; pending deletion
        # may itself have been interrupted after commit or completed rollback.
        status = json.loads(archive.read_text())['status']
        if status in ('committed', 'rolled-back'):
            remove_file(pending)
            return status == 'rolled-back'
    errors = []
    for entry in reversed(entries):
        try:
            restore_entry(entry)
        except (OSError, RuntimeError) as exc:
            errors.append(str(exc))
    if errors:
        raise ConcurrentEdit('; '.join(errors) + '; recovery journal: ' + str(pending))
    retain_transaction(transaction, 'rolled-back')
    remove_file(pending)
    return True


def apply_transaction(changes, reload=True):
    if not isinstance(changes, ChangePlan):
        changes = ChangePlan(changes)
    changes.verify()
    backup = STATE / 'transactions' / uuid.uuid4().hex
    backup.mkdir(parents=True)
    sync_directory(backup.parent)
    sync_directory(STATE)
    entries = []
    for index, (path, data) in enumerate(changes.items()):
        original = changes.snapshots[path]
        before = backup / str(index) if original['data'] is not None else None
        if before is not None:
            atomic_write(before, original['data'], 0o600)
        path.parent.mkdir(parents=True, exist_ok=True)
        swap = path.with_name('.omascope-' + uuid.uuid4().hex)
        rescue = path.with_name('.omascope-' + uuid.uuid4().hex)
        if data is not None:
            atomic_write(swap, data, original['mode'])
        entries.append({'path': str(path), 'before': str(before) if before else None,
                        'symlink': original['symlink'], 'before_hash': original['hash'],
                        'after_hash': digest(data) if data is not None else None,
                        'mode': original['mode'], 'swap': str(swap), 'rescue': str(rescue),
                        'stage_id': identity(swap)})
    pending = STATE / 'pending.json'
    try:
        changes.verify()
    except BaseException:
        cleanup_staging(entries)
        raise
    transaction = {'schema': 2, 'files': entries, 'archive': str(backup / 'retained.json')}
    atomic_write(pending, encoded(transaction), 0o600)
    try:
        for entry in entries:
            apply_entry(entry)
        # Detect writes made during a multi-file transaction or to a displaced inode.
        for entry in entries:
            if fingerprint(Path(entry['path'])) != entry['after_hash']:
                raise ConcurrentEdit('Configuration saved during setup: ' + entry['path'])
            if entry['before_hash'] is not None and fingerprint(Path(entry['swap'])) != entry['before_hash']:
                raise ConcurrentEdit('Configuration saved during setup: ' + entry['path'])
        if reload:
            reload_shell()
        retain_transaction(transaction, 'committed')
        remove_file(pending)
    except BaseException:
        recover_pending()
        if reload:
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
        if not isinstance(changes, ChangePlan):changes=ChangePlan(changes)
        if not args.skip_runtime:setup_runtime()
        journal=STATE/'installation.json'
        journal_data=changes.read(journal)
        records=json.loads(journal_data) if journal_data is not None else {}
        backup=STATE/'backups'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup.mkdir(parents=True)
        for i,(path,data) in enumerate(changes.items()):
            key=str(path)
            original=changes.snapshots[path]['data']
            if key not in records:
                saved=backup/str(i)
                if original is not None:atomic_write(saved,original,0o600)
                records[key]={'backup':str(saved) if saved.exists() else None}
            elif original is not None and digest(original)!=records[key]['sha256']:
                atomic_write(backup/(str(i)+'.user-edits'),original,0o600)
            records[key]['sha256']=digest(data)
        changes[journal]=encoded(records)
        apply_transaction(changes,reload=not args.no_reload)
    print('Omascope enabled. Configuration backups: '+str(STATE/'backups'))
    print('Displaced settings are retained. Inspect late saves with: omascope recover-settings')


def disable(args):
    with setup_lock():
        if recover_pending() and not args.no_reload:
            reload_shell()
        journal=STATE/'installation.json'
        if not journal.exists():print('No managed installation found.');return
        changes=ChangePlan()
        records=json.loads(changes.read(journal))
        for name in records:changes.read(Path(name))
        conflicts=[name for name,entry in records.items() if changes.read(Path(name)) is not None and digest(changes.read(Path(name)))!=entry['sha256']]
        if conflicts:
            print('Omascope left enabled to avoid a partial rollback. These files contain newer edits:')
            for name in conflicts:print(name)
            print('Compare with backups before removing the managed integration.')
            return
        for name,entry in records.items():
            changes[Path(name)]=Path(entry['backup']).read_bytes() if entry['backup'] else None
        changes[journal]=None
        apply_transaction(changes,reload=not args.no_reload)
    print('Managed files restored where unchanged. Recordings and preferences were kept.')

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['setup','setup-runtime','disable','recover-settings'])
    p.add_argument('--replace-shell-plugins',action='store_true');p.add_argument('--skip-runtime',action='store_true');p.add_argument('--no-reload',action='store_true')
    p.add_argument('--export', metavar='NEW_DIRECTORY', help='Export retained settings saves to a new directory without changing live settings')
    args=p.parse_args()
    if args.export and args.action != 'recover-settings':p.error('--export requires recover-settings')
    if args.action=='recover-settings':
        with setup_lock():
            print(json.dumps({'files': settings_recovery(args.export)}, indent=2))
    elif args.action=='setup':setup(args)
    elif args.action=='disable':disable(args)
    else:setup_runtime()

if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Omascope setup failed: {exc}', file=sys.stderr)
        sys.exit(1)
