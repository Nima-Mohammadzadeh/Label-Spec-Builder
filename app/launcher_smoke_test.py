"""Exercise launcher UI and child process orchestration without network I/O."""
import os, tempfile, time, tkinter as tk
from pathlib import Path
from unittest.mock import patch
import launcher

assert '--qa-only' in launcher.TASKS['qa'][0]
assert '--qa-only' not in launcher.TASKS['admin'][0]
assert '--no-monitor' in launcher.TASKS['sample'][0]
assert '--check' in launcher.TASKS['verify'][0]
assert '--verify-pdfs' in launcher.TASKS['pdfs'][0]
assert not any('install_registry.py' in step for steps in launcher.TASKS.values() for step in steps)
with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'LOCALAPPDATA':folder}), patch.object(launcher.messagebox,'showerror') as error:
    root=tk.Tk();ui=launcher.Launcher(root);root.update()
    menu=ui.build_menu();labels=[menu.entrycget(i,'label') for i in range(menu.index('end')+1) if menu.type(i)!='separator']
    assert labels[:5]==['Find a proof (QA search)','Build a proof','Proofs on hold and new PDFs (Proof Management)','Follow-ups (Customer control center)','Reports'],labels
    assert {'Shared host','Setup & access','Checks & support','Tidy up','Create desktop shortcut','Exit'}<=set(labels),labels
    assert ui.start_button.winfo_ismapped() and not ui.output.winfo_ismapped()
    def wait():
        end=time.monotonic()+10
        while ui.task and time.monotonic()<end:root.update();time.sleep(.02)
        assert not ui.task,'Launcher timed out'
        root.update()
    with patch.dict(launcher.TASKS, {'verify':[('-c','print("CHECK ONE")'),('-c','print("CHECK TWO")')]}):
        ui.start('verify');assert ui.task=='verify';wait()
        assert 'PASS' in ui.status.get()
        assert 'CHECK TWO' in ui.output.get('1.0','end')
        assert 'CHECK ONE' in ui.logpath.read_text()
    with patch.dict(launcher.TASKS, {'qa':[('-c','print("QA CHILD")')]}):
        ui.start('qa');assert root.state()=='withdrawn';wait()
        assert root.state()=='normal' and 'closed' in ui.status.get()
    with patch.dict(launcher.TASKS, {'tests':[('-c','raise SystemExit(7)'),('-c','print("SHOULD NOT RUN")')]}):
        ui.start('tests');wait();assert 'FAILED (7)' in ui.status.get();assert error.called
        assert 'SHOULD NOT RUN' not in ui.logpath.read_text()
    with patch.object(launcher.messagebox,'askyesno',return_value=False):
        ui.start('admin');assert ui.task is None
    root.destroy()
print('PASS: launcher routing, right-click menu, sequential commands, logs, QA return, failure stop and management cancellation.')
