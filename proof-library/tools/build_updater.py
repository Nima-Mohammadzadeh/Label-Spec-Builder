"""Build the in-place updater package for the version in app/version.py.

Usage: python tools/build_updater.py --baseline <extracted V2.20 full release folder> --out <folder>
       [--also 2.22.0=<V2.22.0 release folder> ...]   (repeat a version for several builds of it)

Payload = every shipped file that differs from the V2.20 baseline, plus every
file the V2.20 updater touched (so V2.17-V2.19 installs reach the new version in
one step), plus every file that differs from an --also release (so that
release can update too). Previous-version hashes come from the V2.20 baseline and
updater/v2_20_manifest.json. Run the updater tests afterwards.
"""
import argparse, hashlib, json, re, shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKIP_DIRS = {'.git', 'updater', 'tools', '__pycache__', '_vendor', '.github'}
SKIP_NAMES = {'README.md', '.gitignore', 'Host_Configuration.json', 'Active_Items_Import_Template.csv'}
OLD = ['2.17', '2.18', '2.19']


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def shipped(root):
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if p.is_file() and not (set(rel.parts) & SKIP_DIRS) and p.name not in SKIP_NAMES and p.suffix.lower() not in ('.xlsx', '.pyc', '.csv'):
            yield rel.as_posix()


def main():
    a = argparse.ArgumentParser(); a.add_argument('--baseline', required=True); a.add_argument('--out', required=True)
    a.add_argument('--also', action='append', default=[], help='VERSION=FOLDER of another supported release'); a = a.parse_args()
    also = {}
    for v, f in (x.split('=', 1) for x in a.also):
        also.setdefault(v, []).append(Path(f))  # V3.3: a version may be given more than once (several builds)
    base = Path(a.baseline)
    version = re.search(r"^VERSION\s*=\s*'([\d.]+)'", (REPO / 'app' / 'version.py').read_text(), re.M).group(1)
    old = {f['path']: f for f in json.loads((REPO / 'updater' / 'v2_20_manifest.json').read_text())['files']}
    name = f'Proof_Library_V{version[:-2] if version.endswith(".0") else version}_Updater'.replace('.', '_')
    out = Path(a.out) / name
    if out.exists(): raise SystemExit(f'{out} exists; remove it first')
    files = []
    for rel in shipped(REPO):
        new = sha(REPO / rel)
        b = base / rel
        prev20 = sha(b) if b.is_file() else 'missing'
        builds = {v: sorted({sha(f / rel) if (f / rel).is_file() else 'missing' for f in fs}) for v, fs in also.items()}
        prev_also = {v: hs[0] if len(hs) == 1 else hs for v, hs in builds.items()}
        if new == prev20 and rel not in old and all(hs == [new] for hs in builds.values()):
            continue
        if rel in old and old[rel]['sha256'] != prev20:
            raise SystemExit(f'V2.20 manifest and baseline disagree: {rel}')
        prev = {v: (old[rel]['previous'][v] if rel in old else prev20) for v in OLD}
        prev['2.20'] = prev20
        prev.update(prev_also)
        files.append({'path': rel, 'sha256': new, 'size': (REPO / rel).stat().st_size, 'previous': prev})
        dst = out / 'payload' / rel; dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(REPO / rel, dst)
    # V2.27: old notes and test logs are no longer shipped; app/install_cleanup.py archives them on installs.
    from importlib.util import spec_from_file_location, module_from_spec
    spec = spec_from_file_location('install_cleanup', REPO / 'app' / 'install_cleanup.py'); ic = module_from_spec(spec)
    import sys; sys.modules['install_cleanup'] = ic; spec.loader.exec_module(ic)
    missing = sorted(set(old) - {f['path'] for f in files} - set(ic.RETIRED))
    if missing: raise SystemExit(f'Files from the V2.20 updater not in this release: {missing}')
    manifest = {'schema': 1, 'product': 'Proof Library', 'target_version': version, 'source_versions': OLD + ['2.20'] + sorted(also), 'files': files}
    (out / 'update_manifest.json').write_text(json.dumps(manifest, indent=2))
    for f in ('updater.py', 'Check_Update_Compatibility.bat', 'Run_Proof_Library_Updater.bat', 'Rollback_Last_Update.bat', 'READ_ME_FIRST.txt'):
        shutil.copy2(REPO / 'updater' / f, out / f)
    print(out, len(files), 'files')


if __name__ == '__main__':
    main()
