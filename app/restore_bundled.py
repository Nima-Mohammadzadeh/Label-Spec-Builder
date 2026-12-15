"""One-time explicit replacement. Ordinary launches never overwrite the master."""
from pathlib import Path
from datetime import datetime
import os, shutil, tempfile, uuid, zipfile
from proof_lookup import DEMO_BOOK, load_library, sha256
from registry_source import approved

def preview(target, source=DEMO_BOOK):
    source=Path(source).resolve(); target=Path(target).resolve()
    if source==target or target.suffix.lower()!='.xlsx': raise ValueError('Select a separate network XLSX destination.')
    sh=sha256(source)
    with zipfile.ZipFile(source) as z:
        if z.testzip() is not None: raise ValueError('Bundled XLSX integrity check failed.')
    lib=load_library(source)
    if lib.warnings or len(lib.records)!=808 or sum(approved(p) for p in lib.records)!=808: raise ValueError('Bundled workbook failed the 808-reviewed-proof release check.')
    th=sha256(target) if target.exists() else None
    lines=[f'Source: {source}',f'Destination: {target}','Bundled registry: 808 records, all Reviewed.']
    if th is not None:
        try:
            live=load_library(target)
            baseline={p.id:tuple(v for k,v in vars(p).items() if k!='row') for p in lib.records}
            extra=sorted({p.id for p in live.records}-baseline.keys())
            changed={p.id for p in live.records if p.id in baseline and tuple(v for k,v in vars(p).items() if k!='row')!=baseline[p.id]}
            lines.extend([f'Network: {len(live.records)} records, {sum(approved(p) for p in live.records)} Reviewed.',f'Network-only IDs: {len(extra)}. Existing IDs with changed fields: {len(changed)}.'])
            if extra: lines.append('Network-only IDs: '+', '.join(extra[:10])+(' ...' if len(extra)>10 else ''))
        except Exception as exc: lines.append(f'Existing workbook could not be indexed: {exc}. It will still be backed up.')
        if sha256(target)!=th: raise ValueError('Destination changed during preview. Retry after closing Excel.')
    else: lines.append('No current network workbook.')
    if sha256(source)!=sh: raise ValueError('Bundled workbook changed during preview.')
    lines.append('Already identical; no replacement needed.' if sh==th else 'Exact replacement, NOT a merge. Network-only rows and newer edits will be absent from the new master, but preserved in the verified backup. No PDFs or Word documents are changed.')
    return source,target,sh,th,'\n'.join(lines)

def restore(plan, confirmation):
    if confirmation!='REPLACE':return None
    source,target,sh,th,_=plan
    if not target.parent.is_dir():raise FileNotFoundError(f'Registry folder unavailable: {target.parent}. Check the network drive.')
    def check():
        if sha256(source)!=sh:raise ValueError('Source changed after preview.')
        for p in (target.with_name('~$'+target.name),target.with_name('~$'+target.name[2:])):
            if p.exists():raise PermissionError('Close Excel on all workstations before replacing.')
        if (sha256(target) if target.exists() else None)!=th:raise ValueError('Destination changed since preview. Nothing replaced; repeat preview.')
    lock=target.with_name(target.name+'.publish.lock')
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise PermissionError('Publishing lock is active. Close other management sessions before retrying.')
    backup=tmp=None
    try:
        os.close(fd);check()
        if th==sh:return target,None
        if th is not None:
            backup=target.with_name(f'{target.stem}_Before_Bundled_Restore_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}.xlsx')
            shutil.copy2(target,backup)
            if sha256(backup)!=th:raise OSError('Backup verification failed.')
        fd,name=tempfile.mkstemp(prefix='.bundled_restore_',suffix='.xlsx',dir=target.parent);os.close(fd);tmp=Path(name)
        shutil.copy2(source,tmp)
        if sha256(tmp)!=sh:raise OSError('Staged copy verification failed.')
        check();os.replace(tmp,target);tmp=None
        if sha256(target)!=sh:raise OSError(f'Post-replacement verification failed; inspect backup: {backup}')
        return target,backup
    finally:
        if tmp is not None:tmp.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)
