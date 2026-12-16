"""Optional guarded installation of the optimized workbook. Does not scan proofs."""
import argparse, os, shutil, tempfile, uuid, zipfile
from datetime import datetime
from pathlib import Path
from proof_lookup import DEMO_BOOK, DEFAULT_BOOK, read_sheet, sha256, load_library


def check_compatible(source,target):
    # Refuse to replace a live workbook with different master or archived data.
    with zipfile.ZipFile(source) as a, zipfile.ZipFile(target) as b:
        for name,start in [('Proof Registry',5),('PDF Inventory',5),('Scan Issues',4)]:
            if [r for r in read_sheet(a,name) if r[0]>=start] != [r for r in read_sheet(b,name) if r[0]>=start]:
                raise ValueError(f'{name} differs from the supplied workbook. STOP: newer/different data may exist. Nothing replaced. Use the actual live workbook in QA Lookup or request an updated Search tab for it.')


def install(source,target,confirm=input):
    source,target=Path(source),Path(target)
    if source.resolve()==target.resolve(): raise ValueError('Source and destination are the same file.')
    if not source.is_file(): raise FileNotFoundError(source)
    if not target.parent.is_dir(): raise FileNotFoundError(f'Destination folder missing: {target.parent}. Create/verify the registry folder manually first.')
    if target.with_name('~$'+target.name).exists(): raise PermissionError('Excel workbook appears open. Close it before installing.')
    loaded=load_library(source)
    if loaded.warnings or len(loaded.records)!=808: raise ValueError('Bundled master failed the expected release checks.')
    original_hash=None
    if target.exists():
        original_hash=sha256(target); check_compatible(source,target)
    print('Source:',source,'\nDestination:',target,'\nRecords:',len(loaded.records))
    print('The existing registry will be backed up first. No proof PDFs or Word documents will be changed.')
    if confirm('Type YES to install the optimized Excel workbook: ').strip()!='YES': print('Cancelled. No changes.'); return None
    backup=None; tmp=None
    try:
        if target.with_name('~$'+target.name).exists(): raise PermissionError('Workbook opened during confirmation.')
        if original_hash is not None:
            if not target.exists() or sha256(target)!=original_hash: raise ValueError('Destination changed since preview; rerun after closing Excel.')
            backup=target.with_name(f'{target.stem}_Backup_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}.xlsx')
            shutil.copy2(target,backup)
            if sha256(backup)!=original_hash: raise OSError('Backup verification failed.')
        elif target.exists(): raise ValueError('Destination appeared since preview; rerun.')
        fd,tmpname=tempfile.mkstemp(prefix='.proof_registry_install_',suffix='.xlsx',dir=target.parent); os.close(fd); tmp=Path(tmpname)
        shutil.copy2(source,tmp)
        if sha256(tmp)!=sha256(source): raise OSError('Staged copy verification failed.')
        if target.with_name('~$'+target.name).exists(): raise PermissionError('Excel workbook opened during installation.')
        if original_hash is not None:
            if not target.exists() or sha256(target)!=original_hash: raise ValueError('Destination changed during installation.')
        elif target.exists(): raise ValueError('Destination appeared during installation.')
        os.replace(tmp,target); tmp=None
        print('SUCCESS: Optimized workbook installed.', '\nBackup: '+str(backup) if backup else '')
        return target
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--target',default=DEFAULT_BOOK); args=parser.parse_args()
    try: install(DEMO_BOOK,args.target)
    except Exception as exc: print('STOP:',exc); raise SystemExit(1)
