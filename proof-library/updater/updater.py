"""Proof Library offline, version-checked, in-place updater (V2.28.0 edition).

Uses only Python standard library (3.10+). Fails closed on unexpected app files.
Only software files explicitly in a signed-off SHA256 manifest are modified.
No auto-discovery, downloads, workbook migration, or customer data changes.
"""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

SCRIPT_DIR = Path(__file__).resolve().parent
MANIFEST_NAME = 'update_manifest.json'
HISTORY = 'Update_Backups'
DATA_NAMES = {'host_configuration.json', 'proof_registry_optimized.xlsx', 'proof_registry.xlsx'}
# V2.17-V2.20 carried the version in the launcher title; V2.22+ in app/version.py.
VERSION_RE = re.compile(r"root\.title\(\s*['\"]Proof Library\s*\|\s*V(\d+\.\d+)", re.I)
VERSION_PY_RE = re.compile(r"^VERSION\s*=\s*['\"](\d+\.\d+\.\d+)['\"]\s*$", re.M)

class UpdateError(Exception):
    pass

def digest_file(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def safe_relative(s: str) -> Path:
    pos = PurePosixPath(s)
    if (not s or '\\' in s or s.startswith('/') or '\x00' in s or ':' in s
        or any(x in ('', '.', '..') for x in pos.parts)
        or pos.parts[0] not in ('app','docs','templates','Launch_Proof_Library.bat') and pos.suffix.lower()!='.txt'):
        raise UpdateError('Unapproved or unsafe update path: '+repr(s))
    if pos.parts[0]=='app':
        if len(pos.parts)<2 or (pos.suffix.lower() not in ('.py','.txt','.png','.ico','.vbs','.bat')
             and not (len(pos.parts)>2 and pos.parts[1]=='_vendor' and pos.name.endswith('_LICENSE'))
             # V2.23: the bundled Label Spec Builder page and its integration script
             and not (len(pos.parts)==3 and pos.parts[1]=='assets' and pos.suffix.lower() in ('.html','.js'))
             # V3.0: the browser app (app/web): pages, scripts, styles and images only
             # V3.2: bundled label fonts (app/web/fonts/*.otf)
             and not (len(pos.parts)>2 and pos.parts[1]=='web' and pos.suffix.lower() in ('.html','.js','.css','.svg','.png','.ico','.otf'))):
            raise UpdateError('The updater will not modify app data: '+s)
    elif pos.parts[0]=='docs':
        if len(pos.parts)!=2 or pos.suffix.lower()!='.md':raise UpdateError('Only documentation may be added under docs: '+s)
    elif pos.parts[0]=='templates':
        if len(pos.parts)!=2 or pos.suffix.lower()!='.pdf':raise UpdateError('Only proof templates may be added under templates: '+s)
    elif len(pos.parts)>1 or (pos.name!='Launch_Proof_Library.bat' and pos.suffix.lower()!='.txt'):
        raise UpdateError('Only reviewed root documentation may be updated: '+s)
    if pos.name.casefold() in DATA_NAMES or 'customer_control.json' in pos.name.casefold():
        raise UpdateError('Protected data path: '+s)
    return Path(*pos.parts)

def valid_under_root(root: Path, rel: Path) -> Path:
    out = root.joinpath(rel)
    # Resolve parent without writing; refuse symlink paths which may point outside the install.
    cur=root
    for p in rel.parts:
        cur=cur/p
        if cur.is_symlink(): raise UpdateError('Updater refuses symbolic-link target: '+str(cur))
    if not out.resolve().is_relative_to(root.resolve()):
        raise UpdateError('Unsafe installation path')
    return out

def validate_manifest(manifest: dict) -> None:
    if manifest.get('product')!='Proof Library' or manifest.get('schema')!=1:
        raise UpdateError('Unrecognized updater manifest')
    if not isinstance(manifest.get('source_versions'),list) or not isinstance(manifest.get('files'),list):
        raise UpdateError('Incomplete updater manifest')
    seen=set()
    for row in manifest['files']:
        if not isinstance(row,dict):raise UpdateError('Invalid update file entry')
        rel=safe_relative(row.get('path',''))
        if str(rel).lower() in seen: raise UpdateError('Duplicate update path')
        seen.add(str(rel).lower())
        if not re.fullmatch(r'[0-9a-f]{64}',row.get('sha256','')):raise UpdateError('Invalid payload SHA256: '+str(rel))
        if not isinstance(row.get('previous'),dict):raise UpdateError('Missing previous-version hashes')
        for v in manifest['source_versions']:
            # V3.3: a version can list several verified builds (a list of hashes); 'missing' = file absent.
            priors=row['previous'].get(v,'missing')
            for prior in (priors if isinstance(priors,list) and priors else [priors]):
                if prior!='missing' and not re.fullmatch('[0-9a-f]{64}',str(prior)):
                    raise UpdateError('Invalid previous SHA256: '+str(rel))
            if v not in row['previous']:raise UpdateError('Incomplete version hash set: '+str(rel))

def read_manifest() -> dict:
    p=SCRIPT_DIR/MANIFEST_NAME
    manifest=json.loads(p.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    return manifest

def find_install() -> Path | None:
    # Work both when extracted beside the installed folder and when run from elsewhere.
    for p in (SCRIPT_DIR.parent,Path.cwd()):
        if (p/'Launch_Proof_Library.bat').is_file() and (p/'app'/'launcher.py').is_file():return p.resolve()
    return None

def choose_install() -> Path:
    p=find_install()
    if p:return p
    try:
        import tkinter as tk
        from tkinter import filedialog
        root=tk.Tk();root.withdraw()
        selected=filedialog.askdirectory(title='Select your EXISTING Proof Library application folder')
        root.destroy()
        if selected:return Path(selected).resolve()
    except Exception:
        pass
    raw=input('Enter the full path to the EXISTING Proof Library folder: ').strip().strip('"')
    if not raw:raise UpdateError('No installation folder selected')
    return Path(raw).resolve()

def installed_version(root: Path) -> str:
    if not (root/'Launch_Proof_Library.bat').is_file() or not (root/'app'/'launcher.py').is_file():
        raise UpdateError('This is not a recognized Proof Library installation (expected launcher and app\\launcher.py).')
    vfile=root/'app'/'version.py'
    if vfile.is_file():
        match=VERSION_PY_RE.search(vfile.read_text(encoding='utf-8-sig'))
        if not match: raise UpdateError('Installed version cannot be safely detected; no files changed.')
        return match.group(1)
    text=(root/'app'/'launcher.py').read_text(encoding='utf-8-sig')
    match=VERSION_RE.search(text)
    if not match: raise UpdateError('Installed version cannot be safely detected; no files changed.')
    return match.group(1)

def installed_program_running(root: Path) -> None:
    if os.name!='nt':return
    # Detect active Python scripts started from this exact folder. If CIM access is blocked,
    # we require explicit operator confirmation below, rather than terminating any process.
    prefix=str(root).lower().replace('\\','/').rstrip('/')
    ps = ("$ErrorActionPreference='Stop'; Get-CimInstance Win32_Process | "
          "Where-Object { $_.Name -match '^python(w)?\\.exe$|^py(w)?\\.exe$' } | "
          "Select-Object -ExpandProperty CommandLine")
    try:
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],
            capture_output=True,text=True,timeout=20)
        if result.returncode!=0:raise RuntimeError(result.stderr.strip())
        for command in result.stdout.splitlines():
            cmd=command.lower().replace('\\','/')
            if prefix in cmd and any(k in cmd for k in ('/app/launcher.py','/app/web_host.py',
                   '/app/proof_lookup.py','/app/customer_control.py','/app/new_proof_scanner.py')):
                raise UpdateError('Proof Library is still running on this PC. Close the launcher, desktop windows and hosted server before updating.')
    except UpdateError:raise
    except (OSError,subprocess.TimeoutExpired,RuntimeError):
        print('WARNING: Could not verify running processes using Windows management tools.')
        if input('Close every Proof Library window/server, then type CLOSED to proceed: ').strip()!='CLOSED':
            raise UpdateError('Stopped: unable to verify application is closed.')

def inspect_plan(root: Path, manifest: dict, version: str):
    plan=[]
    for entry in manifest['files']:
        rel=safe_relative(entry['path']);dst=valid_under_root(root,rel)
        expected=entry['previous'][version];expected=expected if isinstance(expected,list) else [expected]
        source=SCRIPT_DIR/'payload'/rel
        if not source.is_file() or digest_file(source)!=entry['sha256']:
            raise UpdateError('Payload missing or corrupted: '+entry['path'])
        actual=digest_file(dst) if dst.exists() else 'missing'
        if actual==entry['sha256']:
            continue   # Target content already installed; harmless no-op.
        if actual not in expected:
            raise UpdateError('Installed file does not match a verified '+version+' release: '+entry['path']+' (no changes made).')
        if dst.exists() and not dst.is_file():raise UpdateError('Expected a regular file: '+str(dst))
        plan.append((entry,rel,dst,source,actual))
    return plan

def protect_checksums(root: Path):
    # Never writes to these paths. Checksum them before/after for independent evidence.
    paths=[root/'Host_Configuration.json',root/'app'/'Proof_Registry_Optimized.xlsx']
    try:
        cfg=json.loads((root/'Host_Configuration.json').read_text(encoding='utf-8'))
        live_root=Path(cfg.get('proof_root') or r'Z:\Proofs')
        p=Path(cfg.get('workbook') or live_root/'_Proof_Registry'/'Proof_Registry.xlsx')
        if p.is_file() and p.suffix.lower()=='.xlsx':
            paths.extend([p,p.with_name(p.stem+'_Customer_Control.json')])
    except (OSError,ValueError,TypeError,KeyError):pass
    result={}
    for p in paths:
        try:
            if p.is_file():result[str(p)]=digest_file(p)
        except OSError:
            print('WARNING: Could not checksum '+str(p))
    return result

def put_atomic(source: Path, dest: Path, expected_hash: str) -> None:
    dest.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=dest.parent,prefix='.proof_update_',suffix='.tmp')
    try:
        with os.fdopen(fd,'wb') as f,source.open('rb') as src:
            shutil.copyfileobj(src,f)
            f.flush();os.fsync(f.fileno())
        staging=Path(name)
        if digest_file(staging)!=expected_hash:raise UpdateError('Staged file digest mismatch: '+str(dest))
        os.replace(staging,dest)
    finally:
        Path(name).unlink(missing_ok=True)

def save_json_atomic(data: dict,p: Path):
    fd,name=tempfile.mkstemp(dir=p.parent,prefix='.proof_update_',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(name,p)
    finally:Path(name).unlink(missing_ok=True)

def backup_files(root: Path, plan, version, target):
    # A unique directory and no overwrite, even when launched twice in one second.
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
    directory=root/HISTORY/(stamp+'_'+uuid.uuid4().hex[:8])
    directory.mkdir(parents=True)
    rows=[]
    for entry,rel,dst,source,actual in plan:
        record={'path':entry['path'],'original':actual,'updated':entry['sha256']}
        if dst.exists():
            backup=directory/'original'/rel
            backup.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(dst,backup)
            if digest_file(backup)!=actual:raise UpdateError('Backup verification failed: '+entry['path'])
        rows.append(record)
    state={'schema':1,'source_version':version,'target_version':target,'install_root':str(root),
           'created_at':datetime.now().isoformat(timespec='seconds'),'status':'backup_complete','files':rows}
    save_json_atomic(state,directory/'rollback.json')
    return directory,state

def do_restore(root: Path,directory:Path,state:dict,*,verify_current:bool):
    if state.get('install_root')!=str(root):raise UpdateError('Backup does not belong to this installation')
    for record in state['files']:
        rel=safe_relative(record['path']);dst=valid_under_root(root,rel)
        actual=digest_file(dst) if dst.is_file() else 'missing'
        if verify_current and actual not in (record['updated'],record['original']):
            raise UpdateError('A file has been modified since updating: '+str(dst)+'; refusing automatic rollback.')
    for record in reversed(state['files']):
        rel=safe_relative(record['path']);dst=valid_under_root(root,rel)
        if record['original']=='missing':
            dst.unlink(missing_ok=True)
        else:
            src=directory/'original'/rel
            if not src.is_file() or digest_file(src)!=record['original']:
                raise UpdateError('Backup file is missing or damaged: '+str(src))
            put_atomic(src,dst,record['original'])
    for record in state['files']:
        dst=valid_under_root(root,safe_relative(record['path']))
        if (digest_file(dst) if dst.is_file() else 'missing')!=record['original']:
            raise UpdateError('Rollback verification failed: '+record['path'])
    state['status']='rolled_back'
    save_json_atomic(state,directory/'rollback.json')
    print('Rollback verified; original application files restored.')

def install(root:Path,manifest:dict,*,dry_run:bool=False,yes:bool=False):
    root=root.resolve()
    version=installed_version(root);target=manifest['target_version']
    print(f'Existing Proof Library: V{version}  ->  Update: V{target}')
    print('Installation:',root)
    if version==target:
        print('Already at this version. No changes needed. Your proof registry and settings are untouched.')
        return
    if version not in manifest['source_versions']:
        raise UpdateError('This update supports V'+', V'.join(manifest['source_versions'])+
                          ' only. Update through a compatible baseline first. No files changed.')
    plan=inspect_plan(root,manifest,version)
    print('Verified software files to update:',len(plan))
    print('Protected: Host_Configuration.json, all proof registries, Customer_Control.json, customer PDFs, revision history')
    if dry_run:
        for x in plan:print('  '+x[0]['path'])
        print('DRY RUN: no files changed')
        return
    installed_program_running(root)
    if not yes:
        print('Close Proof Library and any browser host before continuing.')
        if input('Type UPDATE to back up and update the existing installation: ').strip()!='UPDATE':
            raise UpdateError('Update cancelled, no files changed.')
    before=protect_checksums(root)
    directory,state=backup_files(root,plan,version,target)
    print('Verified application backup:',directory)
    try:
        state['status']='applying';save_json_atomic(state,directory/'rollback.json')
        for i,(entry,rel,dst,source,actual) in enumerate(plan,1):
            put_atomic(source,dst,entry['sha256'])
            if os.environ.get('PROOF_UPDATER_FAIL_AFTER')==str(i):
                raise UpdateError('Simulated update failure (test only)')
        if installed_version(root)!=target:raise UpdateError('Target version check failed')
        after=protect_checksums(root)
        if before!=after:raise UpdateError('Data/configuration checksum changed; rollback required')
        state['status']='installed';state['completed_at']=datetime.now().isoformat(timespec='seconds')
        save_json_atomic(state,directory/'rollback.json')
        save_json_atomic({'backup':str(directory),'version':target},root/HISTORY/'last_update.json')
        print(f'UPDATED SUCCESSFULLY to V{target}.')
        print('Verified: host settings, bundled registry and accessible live customer data unchanged.')
        print('Rollback backup:',directory)
    except Exception as error:
        print('UPDATE FAILED:',error)
        print('Attempting to restore original application files...')
        try:do_restore(root,directory,state,verify_current=False)
        except Exception as failure:
            raise UpdateError('Automatic restore incomplete: '+str(failure)+'; backup at '+str(directory)) from error
        if protect_checksums(root)!=before:
            raise UpdateError('Original software restored, but data integrity verification needs manual investigation') from error
        raise UpdateError('Original application restored. Update not installed: '+str(error)) from error

def rollback(root: Path,yes=False):
    root=root.resolve();history=root/HISTORY
    latest=json.loads((history/'last_update.json').read_text(encoding='utf-8'))
    directory=Path(latest['backup']).resolve()
    if not directory.is_relative_to(history.resolve()):raise UpdateError('Unsafe backup location')
    state=json.loads((directory/'rollback.json').read_text(encoding='utf-8'))
    if state.get('status')!='installed':raise UpdateError('Last backup does not contain a successful update')
    print('Rollback from V'+state['target_version']+' to V'+state['source_version'])
    print('Application files only; customer data is never restored or rewritten.')
    installed_program_running(root)
    if not yes and input('Type ROLLBACK to restore prior software files: ').strip()!='ROLLBACK':
        raise UpdateError('Rollback cancelled')
    before=protect_checksums(root)
    do_restore(root,directory,state,verify_current=True)
    if protect_checksums(root)!=before:raise UpdateError('Data checksum changed during rollback. Investigate before using software.')
    print('Customer data and settings verified unchanged.')

def main():
    parser=argparse.ArgumentParser(description='Proof Library in-place updater; no customer data changes')
    parser.add_argument('--install-dir',help='Existing Proof Library folder, not the updater folder')
    parser.add_argument('--dry-run',action='store_true',help='Verify update and list files without changing anything')
    parser.add_argument('--yes',action='store_true',help='Skip final UPDATE prompt (for automated tests)')
    parser.add_argument('--rollback',action='store_true',help='Restore the last update using its verified backup')
    args=parser.parse_args()
    try:
        root=Path(args.install_dir).resolve() if args.install_dir else choose_install()
        if args.rollback:rollback(root,yes=args.yes)
        else:install(root,read_manifest(),dry_run=args.dry_run,yes=args.yes)
        return 0
    except (UpdateError,OSError,ValueError,KeyError,json.JSONDecodeError) as error:
        print('STOPPED:',error,file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
