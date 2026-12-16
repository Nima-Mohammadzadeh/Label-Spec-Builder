"""Disposable-install tests for the built updater (POSIX dev host).
Usage: python tools/test_updater.py <built updater folder> <extracted V2.20 full release folder> [VERSION=<release folder> ...]
(a bare folder after the V2.20 one is taken as 2.22.0)"""
import filecmp, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

UPD, BASE = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
EXTRA = [(x.split('=', 1) if '=' in x else ('2.22.0', x)) for x in sys.argv[3:]]
EXTRA = [(v, Path(f).resolve()) for v, f in EXTRA]  # V3.3: a version may appear more than once
REPO = Path(__file__).resolve().parents[1]
TARGET = re.search(r"^VERSION\s*=\s*'([\d.]+)'", (REPO / 'app' / 'version.py').read_text(), re.M).group(1)
SUPPORTED = json.loads((UPD / 'update_manifest.json').read_text())['source_versions']
NEW_TESTS = [m.group(0) for m in re.finditer(r"test_v22\d+_\w+|test_version|test_proof_builder", (REPO / 'app' / 'launcher.py').read_text())]
results = []


def tree(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file() and 'Update_Backups' not in p.parts and '__pycache__' not in p.parts}


def run(install, *args, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([sys.executable, '-S', str(UPD / 'updater.py'), '--install-dir', str(install), *args],
                          capture_output=True, text=True, env=e)


def fresh(t):
    inst = Path(t) / 'Proof Library'; shutil.copytree(BASE, inst)
    return inst


def check(name, ok, detail=''):
    results.append(('PASS' if ok else 'FAIL') + ': ' + name)
    print(results[-1], '' if ok else detail)


with tempfile.TemporaryDirectory() as t:
    inst = fresh(t); before = tree(inst)
    r = run(inst, '--dry-run'); check('Dry run on V2.20 lists files and changes nothing', r.returncode == 0 and 'DRY RUN' in r.stdout and tree(inst) == before, r.stdout + r.stderr)
    r = run(inst, '--yes')
    after = tree(inst)
    manifest = json.loads((UPD / 'update_manifest.json').read_text())
    shipped_ok = all(after.get(f['path']) == f['sha256'] for f in manifest['files'])
    protected = all(after[k] == before[k] for k in ('Host_Configuration.json', 'app/Proof_Registry_Optimized.xlsx'))
    vendor = all(after[k] == v for k, v in before.items() if k.startswith('app/_vendor/'))
    check(f'V2.20 -> V{TARGET} installs every manifest file; config, registry and bundled packages unchanged',
          r.returncode == 0 and f'UPDATED SUCCESSFULLY to V{TARGET}' in r.stdout and shipped_ok and protected and vendor, r.stdout + r.stderr)
    same = all(after[k] == hashlib.sha256((REPO / k).read_bytes()).hexdigest() for k in after
               if (REPO / k).is_file() and not k.startswith('app/_vendor/') and k not in ('Host_Configuration.json', 'README.md'))  # README.md is not shipped by the updater
    check('Updated install matches the release source file for file', same)
    t2 = subprocess.run([sys.executable, '-m', 'unittest', 'test_version', 'test_v221_cleanup', 'test_v222_proof_info', 'test_v2221_proof_form', 'test_proof_builder', 'test_v220_workflow'],
                        cwd=inst / 'app', capture_output=True, text=True, env=dict(os.environ, PYTHONPATH='_vendor'))
    check('New release tests pass inside the updated install', t2.returncode == 0, t2.stderr[-1500:])
    r = run(inst, '--yes'); check(f'Re-running on V{TARGET} is a no-op', r.returncode == 0 and 'Already at this version' in r.stdout and tree(inst) == after, r.stdout)
    r = run(inst, '--rollback', '--yes'); check('Rollback restores the exact V2.20 files', r.returncode == 0 and tree(inst) == before, r.stdout + r.stderr)

with tempfile.TemporaryDirectory() as t:  # V2.27: tidy-up after updating keeps the install updatable and rollback-able
    inst = fresh(t); before = tree(inst); r = run(inst, '--yes'); updated = tree(inst)
    env = dict(os.environ, LOCALAPPDATA=str(Path(t) / 'appdata'))
    c = subprocess.run([sys.executable, '-S', str(inst / 'app' / 'install_cleanup.py'), '--install-dir', str(inst), '--apply'], capture_output=True, text=True, env=env)
    spec = __import__('importlib.util').util.spec_from_file_location('install_cleanup', REPO / 'app' / 'install_cleanup.py')
    ic = __import__('importlib.util').util.module_from_spec(spec); sys.modules['install_cleanup'] = ic; spec.loader.exec_module(ic)
    cleaned = tree(inst); manifest = json.loads((UPD / 'update_manifest.json').read_text())
    gone = all(rel not in cleaned for rel in ic.RETIRED) and any(rel in before for rel in ic.RETIRED)
    kept = all(cleaned.get(f['path']) == f['sha256'] for f in manifest['files']) and all(cleaned[k] == before[k] for k in ('Host_Configuration.json', 'app/Proof_Registry_Optimized.xlsx'))
    check('Clean up old files after updating moves only retired files to _Archive', c.returncode == 0 and gone and kept and
          {k for k in updated if k not in cleaned} == {k for k in ic.RETIRED if k in updated}, c.stdout + c.stderr)
    r = run(inst, '--yes'); check('Updater still recognises the tidied install', r.returncode == 0 and 'Already at this version' in r.stdout, r.stdout + r.stderr)
    u = subprocess.run([sys.executable, '-S', str(inst / 'app' / 'install_cleanup.py'), '--install-dir', str(inst), '--undo-last'], capture_output=True, text=True, env=env)
    check('Undo last cleanup restores the install exactly', u.returncode == 0 and tree(inst) == updated, u.stdout + u.stderr)

with tempfile.TemporaryDirectory() as t:
    inst = fresh(t); p = inst / 'app' / 'web_ui.py'; p.write_text(p.read_text() + '\n# local edit\n'); before = tree(inst)
    r = run(inst, '--yes'); check('Hand-edited V2.20 install refused before any change', r.returncode == 1 and 'does not match a verified' in r.stderr and tree(inst) == before, r.stdout + r.stderr)

with tempfile.TemporaryDirectory() as t:
    inst = fresh(t); before = tree(inst)
    r = run(inst, '--yes', env={'PROOF_UPDATER_FAIL_AFTER': '5'})
    check('Simulated failure after 5 files restores original V2.20 software', r.returncode == 1 and 'Original application restored' in r.stderr and tree(inst) == before, r.stdout + r.stderr)

with tempfile.TemporaryDirectory() as t:
    copy = Path(t) / 'upd'; shutil.copytree(UPD, copy)
    p = copy / 'payload' / 'app' / 'version.py'; p.write_text(p.read_text() + '#'); inst = fresh(t); before = tree(inst)
    r = subprocess.run([sys.executable, '-S', str(copy / 'updater.py'), '--install-dir', str(inst), '--yes'], capture_output=True, text=True)
    check('Corrupted payload refused before any change', r.returncode == 1 and 'Payload missing or corrupted' in r.stderr and tree(inst) == before, r.stdout + r.stderr)

with tempfile.TemporaryDirectory() as t:
    inst = fresh(t); (inst / 'app' / 'launcher.py').write_text((inst / 'app' / 'launcher.py').read_text().replace("V2.20'", "V2.16'"))
    r = run(inst, '--dry-run'); check('Unsupported V2.16 refused', r.returncode == 1 and ('supports V' + ', V'.join(SUPPORTED) + ' only') in r.stderr, r.stderr)

for ver, folder in sorted(EXTRA):
    with tempfile.TemporaryDirectory() as t:
        inst = Path(t) / 'Proof Library'; shutil.copytree(folder, inst); before = tree(inst)
        r = run(inst, '--yes'); after = tree(inst)
        ok = all(after.get(f['path']) == f['sha256'] for f in json.loads((UPD / 'update_manifest.json').read_text())['files'])
        check(f'V{ver} -> V{TARGET} installs every manifest file', r.returncode == 0 and f'UPDATED SUCCESSFULLY to V{TARGET}' in r.stdout and ok, r.stdout + r.stderr)
        r = run(inst, '--rollback', '--yes'); check(f'Rollback restores the exact V{ver} files', r.returncode == 0 and tree(inst) == before, r.stdout + r.stderr)

m = json.loads((UPD / 'update_manifest.json').read_text())
old = {f['path']: f for f in json.loads((REPO / 'updater' / 'v2_20_manifest.json').read_text())['files']}
consistent = all(f['previous'][v] == (old[f['path']]['previous'][v] if f['path'] in old else f['previous']['2.20'])
                 for f in m['files'] for v in ('2.17', '2.18', '2.19'))
check('V2.17-V2.19 hashes carried over from the verified V2.20 updater manifest', consistent)
print('\n'.join(results)); sys.exit(0 if all(r.startswith('PASS') for r in results) else 1)
