"""V2.27: tidy up the installed Proof Library folder.

Finds files the install no longer needs and MOVES them (never deletes) into
<install>\\_Archive\\Cleanup_<date_time>\\, with cleanup_log.csv listing every
move, so restore() can put everything back.

What counts as unneeded:
- release notes, verification notes and test logs from V2.16 to V2.27 that
  are no longer shipped (their text lives on in docs\\RELEASE_HISTORY.md),
- Python caches (__pycache__, *.pyc) and leftover updater temp files,
- older updater backups in Update_Backups (the newest one, which
  Rollback_Last_Update.bat needs, is always kept),
- download duplicates such as "launcher (1).py" next to "launcher.py",
- updater packages extracted or saved inside the install folder,
- launcher logs older than 30 days in %LOCALAPPDATA%\\Proof_Library\\Launcher.

Never touched: the proof share, any registry workbook (.xlsx), any .json or
.csv data file (Host_Configuration.json, Customer_Control.json), the bundled
packages in app\\_vendor (except their caches), templates, docs and every
file the current release ships.
"""
from __future__ import annotations
import argparse, csv, json, os, re, shutil, tempfile, time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

INSTALL = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = '_Archive'
BACKUPS = 'Update_Backups'
LOG_NAME = 'cleanup_log.csv'
LOG_HEADERS = ['Original Path', 'Archived Path', 'Reason', 'Bytes', 'Moved At']
LOG_DAYS = 30

# Files earlier releases shipped that are no longer shipped (V2.27+).
RETIRED = (
    'CURRENT_CUSTOMER_WORKFLOW.txt', 'CUSTOMER_CONTROL_V2_18.txt', 'OPTIMIZATION_V2_19.txt',
    'PREVIOUS_WORKFLOW_REFERENCE.txt', 'PRIOR_V2_16_VERIFICATION.txt', 'PRIOR_V2_18_VERIFICATION.txt',
    'ROOM_HOST_SETUP.txt', 'VERIFICATION_RESULTS.txt',
    'WHAT_IS_NEW_V2_20.txt', 'WHAT_IS_NEW_V2_21.txt', 'WHAT_IS_NEW_V2_22.txt', 'WHAT_IS_NEW_V2_22_1.txt',
    'WHAT_IS_NEW_V2_23.txt', 'WHAT_IS_NEW_V2_24.txt', 'WHAT_IS_NEW_V2_24_1.txt', 'WHAT_IS_NEW_V2_25.txt',
    'WHAT_IS_NEW_V2_26.txt', 'WHAT_IS_NEW_V2_27.txt', 'WHAT_IS_NEW_V2_28.txt', 'WHAT_IS_NEW_V3_0.txt', 'WHAT_IS_NEW_V3_1.txt', 'WHAT_IS_NEW_V3_2.txt', 'WHAT_IS_NEW_V3_3.txt', 'WHAT_IS_NEW_V3_4_1.txt',
    'app/assets/label_spec_builder.html', 'app/assets/label_spec_bridge.js',  # moved to app/web/label-spec in V3.0
    'app/RELEASE_TEST_RESULTS.txt', 'app/V2_19_TEST_LOG.txt', 'app/V2_20_FULL_TEST_LOG.txt',
)
REASONS = {
    'retired': 'Old release notes and test logs',
    'cache': 'Python cache files',
    'temp': 'Leftover updater temp files',
    'backup': 'Older update backups',
    'duplicate': 'Duplicate downloaded copies',
    'package': 'Updater packages inside the install folder',
    'log': f'Launcher logs older than {LOG_DAYS} days',
}
DUPLICATE_RE = re.compile(r'^(?P<stem>.+?) \(\d+\)(?P<ext>\.[A-Za-z0-9]+)$')
DUPLICATE_TYPES = {'.py', '.txt', '.bat', '.vbs', '.md', '.png', '.ico', '.html', '.js', '.pdf'}
PROTECTED_TYPES = {'.xlsx', '.xlsm', '.xls', '.json', '.csv'}
SKIP_WALK = {ARCHIVE_DIR, BACKUPS, '.git'}


@dataclass
class Item:
    path: Path
    reason: str
    size: int
    is_dir: bool = False


def _size(p: Path) -> int:
    try:
        if p.is_dir():
            return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
        return p.stat().st_size
    except OSError:
        return 0


def _walk(install: Path):
    """Every file and folder in the install, skipping the archive, backups and git."""
    stack = [install]
    while stack:
        folder = stack.pop()
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            continue
        for p in entries:
            if p.is_symlink():
                continue
            if p.is_dir():
                if folder == install and p.name in SKIP_WALK:
                    continue
                yield p
                if p.name != '__pycache__':
                    stack.append(p)
            elif p.is_file():
                yield p


def _is_updater_package(p: Path) -> bool:
    return p.is_dir() and (p / 'update_manifest.json').is_file() and (p / 'updater.py').is_file()


def _backups(install: Path) -> list[Item]:
    history = install / BACKUPS
    if not history.is_dir():
        return []
    keep = None
    try:
        keep = Path(json.loads((history / 'last_update.json').read_text(encoding='utf-8'))['backup']).resolve()
    except (OSError, ValueError, KeyError, TypeError):
        pass
    folders = sorted((p for p in history.iterdir() if p.is_dir() and not p.is_symlink()), key=lambda p: p.stat().st_mtime)
    if keep is None and folders:
        keep = folders[-1].resolve()
    return [Item(p, 'backup', _size(p), True) for p in folders if p.resolve() != keep]


def _old_logs(log_folder: Path | None, now: float) -> list[Item]:
    if not log_folder or not log_folder.is_dir():
        return []
    cutoff = now - LOG_DAYS * 86400
    out = []
    for p in sorted(log_folder.glob('*.log')):
        try:
            if p.is_file() and p.stat().st_mtime < cutoff:
                out.append(Item(p, 'log', p.stat().st_size))
        except OSError:
            pass
    return out


def launcher_logs() -> Path:
    return Path(os.environ.get('LOCALAPPDATA', tempfile.gettempdir())) / 'Proof_Library' / 'Launcher'


def find(install: Path = INSTALL, log_folder: Path | None = None, now: float | None = None) -> list[Item]:
    """List what a cleanup would move. Changes nothing."""
    install = Path(install).resolve()
    now = time.time() if now is None else now
    items: list[Item] = []
    for rel in RETIRED:
        p = install / rel
        if p.is_file() and not p.is_symlink():
            items.append(Item(p, 'retired', p.stat().st_size))
    for p in _walk(install):
        if p.is_dir():
            if p.name == '__pycache__':
                items.append(Item(p, 'cache', _size(p), True))
            elif p.parent == install and _is_updater_package(p):
                items.append(Item(p, 'package', _size(p), True))
            continue
        suffix = p.suffix.lower()
        if suffix in PROTECTED_TYPES:
            continue
        if suffix == '.pyc' and p.parent.name != '__pycache__':
            items.append(Item(p, 'cache', p.stat().st_size))
        elif p.name.startswith('.proof_update_') and suffix == '.tmp':
            items.append(Item(p, 'temp', p.stat().st_size))
        elif p.parent == install and suffix == '.zip' and p.name.lower().startswith('proof_library'):
            items.append(Item(p, 'package', p.stat().st_size))
        else:
            m = DUPLICATE_RE.match(p.name)
            if m and suffix in DUPLICATE_TYPES and (p.parent / (m['stem'] + m['ext'])).is_file():
                items.append(Item(p, 'duplicate', p.stat().st_size))
    items += _backups(install)
    items += _old_logs(log_folder if log_folder is not None else launcher_logs(), now)
    return items


def summary(items: list[Item]) -> str:
    if not items:
        return 'Nothing to clean up. The install folder only holds what this version needs.'
    lines = []
    for key, label in REASONS.items():
        group = [i for i in items if i.reason == key]
        if group:
            lines.append(f'- {label}: {len(group)} ({_human(sum(i.size for i in group))})')
    total = sum(i.size for i in items)
    return f'{len(items)} unneeded item(s), {_human(total)}:\n' + '\n'.join(lines)


def _human(n: int) -> str:
    for unit in ('bytes', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return f'{n:.0f} {unit}' if unit == 'bytes' else f'{n:.1f} {unit}'
        n /= 1024
    return f'{n} bytes'


def _archive_target(install: Path, archive: Path, item: Item) -> Path:
    try:
        rel = item.path.resolve().relative_to(install)
    except ValueError:  # launcher logs live outside the install
        rel = Path('_launcher_logs') / item.path.name
    return archive / rel


def clean(install: Path = INSTALL, items: list[Item] | None = None, log_folder: Path | None = None) -> tuple[Path | None, int, int]:
    """Move the items into a new archive folder. Returns (archive, moved, bytes)."""
    install = Path(install).resolve()
    items = find(install, log_folder) if items is None else items
    if not items:
        return None, 0, 0
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    archive = install / ARCHIVE_DIR / f'Cleanup_{stamp}'
    n = 1
    while archive.exists():
        n += 1
        archive = install / ARCHIVE_DIR / f'Cleanup_{stamp}_{n}'
    archive.mkdir(parents=True)
    moved = total = 0
    with (archive / LOG_NAME).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(LOG_HEADERS)
        for item in items:
            if not item.path.exists():
                continue
            dst = _archive_target(install, archive, item)
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.move(str(item.path), str(dst))
            except OSError:
                continue  # locked (e.g. open log); leave it in place
            w.writerow([str(item.path), str(dst), REASONS[item.reason], item.size, datetime.now().isoformat(timespec='seconds')])
            moved += 1
            total += item.size
    return archive, moved, total


def archives(install: Path = INSTALL) -> list[Path]:
    base = Path(install) / ARCHIVE_DIR
    if not base.is_dir():
        return []
    return sorted((p for p in base.iterdir() if p.is_dir() and (p / LOG_NAME).is_file()), key=lambda p: p.name)


def restore(archive: Path) -> tuple[int, list[str]]:
    """Move everything in one cleanup archive back. Never overwrites; returns (restored, skipped)."""
    archive = Path(archive)
    with (archive / LOG_NAME).open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    restored, skipped = 0, []
    for row in rows:
        src, dst = Path(row['Archived Path']), Path(row['Original Path'])
        if not src.exists():
            continue
        if not src.resolve().is_relative_to(archive.resolve()):
            skipped.append(f'{dst} (archive entry outside this cleanup)')
            continue
        if dst.exists():
            skipped.append(f'{dst} (already exists)')
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        restored += 1
    if not skipped:
        shutil.rmtree(archive, ignore_errors=True)
    return restored, skipped


def main():
    p = argparse.ArgumentParser(description='Tidy up the Proof Library install folder (moves, never deletes).')
    p.add_argument('--install-dir', default=str(INSTALL))
    g = p.add_mutually_exclusive_group()
    g.add_argument('--apply', action='store_true', help='Move the unneeded files to _Archive')
    g.add_argument('--undo-last', action='store_true', help='Put the last cleanup back')
    a = p.parse_args()
    install = Path(a.install_dir)
    if a.undo_last:
        found = archives(install)
        if not found:
            print('No cleanup to undo.'); return 0
        n, skipped = restore(found[-1])
        print(f'Restored {n} item(s) from {found[-1]}')
        for s in skipped:
            print('Skipped:', s)
        return 1 if skipped else 0
    items = find(install)
    print(summary(items))
    for i in items:
        print(f'  {REASONS[i.reason]}: {i.path}')
    if a.apply and items:
        archive, n, total = clean(install, items)
        print(f'Moved {n} item(s) ({_human(total)}) to {archive}')
    elif items:
        print('Preview only. Run with --apply to move them to _Archive.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
