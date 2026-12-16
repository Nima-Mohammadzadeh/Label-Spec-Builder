"""Single entry point for Proof Library; explicit bundled-registry installation."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from branding import set_app_id, set_window_icon, header_mark, show_splash

APP = Path(__file__).resolve().parent
LIVE_ROOT = r'Z:\Proofs'
LIVE_BOOK = LIVE_ROOT + r'\_Proof_Registry\Proof_Registry.xlsx'
TASKS = {
    'qa': [('proof_lookup.py', '--qa-only')],
    'host': [('web_host.py', '--open-browser')],
    'admin': [('proof_lookup.py',)],
    'sample': [('proof_lookup.py', '--qa-only', '--no-monitor', '--workbook', str(APP / 'Proof_Registry_Optimized.xlsx'))],
    'verify': [('proof_lookup.py', '--check')],
    'pdfs': [('proof_lookup.py', '--check', '--verify-pdfs')],
    'coverage': [('coverage_audit.py',)],
    'control': [('customer_control.py',)],
    'proof': [('proof_builder_gui.py',)],
    'tests': [('-m', 'unittest', '-v', 'test_release', 'test_incremental', 'test_monitor', 'test_v26', 'test_web_host', 'test_registry_source', 'test_bundled_restore', 'test_publish_naming', 'test_revisions', 'test_lan_setup', 'test_hosted_management', 'test_optimization', 'test_proof_age', 'test_coverage', 'test_customer_control', 'test_v219_optimization', 'test_v220_workflow', 'test_v221_cleanup', 'test_v222_proof_info', 'test_v2221_proof_form', 'test_v223_label_specs', 'test_v224_handoff', 'test_v225_workspace', 'test_v227_start_cleanup', 'test_proof_builder', 'test_version'), ('integrated_gui_test.py',), ('integrated_gui_test.py', '--qa-only'), ('gui_smoke_test.py',), ('layout_smoke_test.py',), ('launcher_smoke_test.py',), ('auto_reload_gui_test.py',), ('publish_during_scan_test.py',), ('revision_gui_test.py',), ('lan_gui_test.py',), ('host_access_gui_test.py',), ('age_gui_test.py',), ('customer_control_gui_test.py',), ('customer_control_filter_gui_test.py',)],
}
APP_TASKS = {'qa', 'admin', 'sample', 'host', 'control', 'proof'}
LABELS = {'cleanup':'Clean up old files', 'proof':'Proof Builder', 'host':'Shared browser host', 'qa':'QA Proof Search', 'admin':'Proof Management', 'sample':'Offline sample', 'verify':'Live registry check', 'pdfs':'Full PDF link check', 'tests':'Full release checks','coverage':'Current proof coverage report','control':'Customer control center'}

def host_running(url, timeout=2.0):
    """V2.27: True when a Proof Library host already answers /health at url (local probe, no proxy)."""
    import json, ssl, urllib.request
    try:
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
        with opener.open(url.rstrip('/') + '/health', timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8')).get('status') == 'ok'
    except Exception:
        return False

def configured_url():
    import json
    try:
        from registry_source import CONFIG
        from lan_setup import browser_url
        return browser_url(json.loads(CONFIG.read_text(encoding='utf-8-sig')))
    except Exception:
        return 'http://127.0.0.1:8765/'

def command(args):
    return [sys.executable, "-S", *args]

def log_folder():
    folder = Path(os.environ.get('LOCALAPPDATA', tempfile.gettempdir())) / 'Proof_Library' / 'Launcher'
    folder.mkdir(parents=True, exist_ok=True)
    return folder

class Launcher:
    def __init__(self, root):
        self.root = root
        self.task = None
        self.process = None
        self.pending = []
        self.log = None
        self.logpath = None
        self.logoffset = 0
        self.buttons = []
        set_window_icon(root)
        from version import title as _title,record_start;root.title(_title());record_start('launcher')
        root.geometry('900x860')
        root.minsize(740,650)
        root.configure(bg='#f2f5f8')
        root.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('TButton', font=('Segoe UI',10), padding=(12,9))
        style.configure('Primary.TButton', background='#126b79', foreground='white', font=('Segoe UI',11,'bold'), padding=(15,12), borderwidth=0)
        style.map('Primary.TButton',background=[('active','#0e4d68'),('disabled','#96a7ad')],foreground=[('disabled','#eaeaea')])
        head=tk.Frame(root,bg='#123b50',padx=26,pady=22);head.pack(fill='x')
        header_mark(head,'#123b50')
        titlebox=tk.Frame(head,bg='#123b50');titlebox.pack(side='left')
        tk.Label(titlebox,text='PROOF LIBRARY',font=('Segoe UI',24,'bold'),fg='white',bg='#123b50').pack(anchor='w')
        import version as _v
        tk.Label(titlebox,text=f'Quality assurance  /  One workspace  /  {_v.LABEL}  ({_v.RELEASE_DATE})',font=('Segoe UI',10),fg='#c5dce7',bg='#123b50').pack(anchor='w')
        body=tk.Frame(root,bg='#f2f5f8',padx=24,pady=18);body.pack(fill='both',expand=True)
        startcard=tk.Frame(body,bg='white',highlightbackground='#1a5fb4',highlightthickness=2,padx=16,pady=12);startcard.pack(fill='x',pady=(0,12))
        tk.Label(startcard,text='Start Proof Library',font=('Segoe UI',13,'bold'),bg='white',fg='#153a4f').pack(anchor='w')
        tk.Label(startcard,text='One click: tidies up old files, starts the shared host if it is not running, and opens the workspace.',font=('Segoe UI',10),bg='white',fg='#536875',wraplength=700,justify='left').pack(anchor='w',pady=(4,8))
        self.start_button=ttk.Button(startcard,text='Start everything',style='Primary.TButton',command=self.start_everything);self.start_button.pack(fill='x');self.buttons.append(self.start_button)
        partsbar=tk.Frame(body,bg='#f2f5f8');partsbar.pack(fill='x')
        tk.Label(partsbar,text='Or open one part',font=('Segoe UI',12,'bold'),bg='#f2f5f8',fg='#183b4b').pack(side='left')
        self.host_summary=tk.StringVar(value='Browser hosting • configure for the encoding room')
        tk.Label(partsbar,textvariable=self.host_summary,font=('Segoe UI',9),bg='#f2f5f8',fg='#536875').pack(side='right')
        parts=tk.Frame(body,bg='#f2f5f8');parts.pack(fill='x',pady=(6,8));parts.columnconfigure((0,1),weight=1,uniform='parts')
        grid=lambda w,r,c:w.grid(row=r,column=c,sticky='ew',padx=(0,4) if c==0 else (4,0),pady=3)
        grid(self.button(parts,'QA Proof Search (read-only)','qa'),0,0)
        grid(self.button(parts,'Proof Management (publish)','admin'),0,1)
        grid(self.button(parts,'Start shared browser host only','host'),1,0)
        self.workspace_button=ttk.Button(parts,text='Open the workspace (host running)',command=self.open_workspace);grid(self.workspace_button,1,1);self.buttons.append(self.workspace_button)
        grid(self.button(parts,'Customer control center','control'),2,0)
        grid(self.button(parts,'Proof builder (two-page proof)','proof'),2,1)
        self.spec_button=ttk.Button(parts,text='Label Spec Builder (this PC only)',command=self.open_label_specs);self.spec_button.grid(row=3,column=0,columnspan=2,sticky='ew',pady=3);self.buttons.append(self.spec_button)
        setupbar=tk.Frame(body,bg='#f2f5f8');setupbar.pack(fill='x',pady=(4,5))
        tk.Label(setupbar,text='Setup & access',font=('Segoe UI',12,'bold'),bg='#f2f5f8',fg='#183b4b').pack(side='left')
        self.setup_toggle=ttk.Button(setupbar,text='Show settings',command=self.toggle_setup);self.setup_toggle.pack(side='right');self.buttons.append(self.setup_toggle)
        self.setup=tk.Frame(body,bg='#f2f5f8');self.setup.columnconfigure((0,1),weight=1)
        self.lan_button=ttk.Button(self.setup,text='Configure room network access',command=self.configure_lan);self.lan_button.grid(row=0,column=0,sticky='ew',padx=3,pady=3);self.buttons.append(self.lan_button)
        self.access_button=ttk.Button(self.setup,text='Configure hosted access (QA / Management)',command=self.configure_access);self.access_button.grid(row=0,column=1,sticky='ew',padx=3,pady=3);self.buttons.append(self.access_button)
        self.source_button=ttk.Button(self.setup,text='Check / change shared registry source',command=self.configure_source);self.source_button.grid(row=1,column=0,sticky='ew',padx=3,pady=3);self.buttons.append(self.source_button)
        self.restore_button=ttk.Button(self.setup,text='Restore bundled registry (replaces live copy)',command=self.restore_registry);self.restore_button.grid(row=1,column=1,sticky='ew',padx=3,pady=3);self.buttons.append(self.restore_button)
        tk.Label(self.setup,text='Restore is for first-time setup or deliberate recovery only. It replaces the live workbook, so keep your current registry when upgrading.',font=('Segoe UI',10),bg='#f2f5f8',fg='#536875',wraplength=700,justify='left').grid(row=2,column=0,columnspan=2,sticky='w',pady=(4,7))
        self.update_host_summary()
        maintenance=tk.Frame(body,bg='#f2f5f8');maintenance.pack(fill='x',pady=(16,5))
        tk.Label(maintenance,text='Verification & support',font=('Segoe UI',12,'bold'),bg='#f2f5f8',fg='#183b4b').pack(side='left')
        self.toggle=ttk.Button(maintenance,text='Show tools',command=self.toggle_tools);self.toggle.pack(side='right')
        self.tools=tk.Frame(body,bg='#f2f5f8');self.tools.columnconfigure((0,1,2),weight=1,uniform='tools')
        for i,key in enumerate(('verify','tests','pdfs','sample','coverage')):
            self.button(self.tools,LABELS[key],key).grid(row=i//3,column=i%3,sticky='ew',padx=4,pady=3)
        self.cleanup_button=ttk.Button(self.tools,text=LABELS['cleanup'],command=self.cleanup);self.cleanup_button.grid(row=1,column=2,sticky='ew',padx=4,pady=3);self.buttons.append(self.cleanup_button)
        self.undo_button=ttk.Button(self.tools,text='Undo last cleanup',command=self.undo_cleanup);self.undo_button.grid(row=2,column=0,sticky='ew',padx=4,pady=3);self.buttons.append(self.undo_button)
        ttk.Button(self.tools,text='Create desktop shortcut',command=self.shortcut).grid(row=2,column=1,sticky='ew',padx=4,pady=3)
        footer=tk.Frame(body,bg='#f2f5f8');footer.pack(side='bottom',fill='x',pady=(10,0))
        self.status=tk.StringVar(value='Ready • Bundled libraries verified')
        tk.Label(footer,textvariable=self.status,bg='#f2f5f8',fg='#536875',font=('Segoe UI',10),anchor='w',wraplength=650,justify='left').pack(side='left',fill='x',expand=True)
        ttk.Button(footer,text='Exit',command=self.close).pack(side='right')
        self.output=tk.Text(body,height=7,wrap='word',font=('Consolas',9),bg='white',fg='#23404f',state='disabled',relief='flat',padx=8,pady=8)
        self.output.pack(fill='both',expand=True,pady=(6,0));self.output.pack_forget()
    def tidy(self,ask=True,starting=False):
        """V2.27: move files this version no longer needs into _Archive (never deletes). Returns False if the user cancels."""
        import install_cleanup as ic
        try:items=ic.find()
        except Exception as exc:self.status.set('Cleanup check skipped: '+str(exc));return True
        if not items:return True
        if ask:
            choice=messagebox.askyesnocancel(LABELS['cleanup'],ic.summary(items)+'\n\nMove them to the _Archive folder? Nothing is deleted, and Undo last cleanup puts them back.\n\nYes: tidy up\nNo: leave them for now'+('\n\nCancel: do not start' if starting else ''),parent=self.root)
            if choice is None:return False
            if not choice:return True
        try:
            archive,n,total=ic.clean(items=items)
            self.status.set(f'Moved {n} unneeded item(s) to {archive}. Undo last cleanup puts them back.')
        except Exception as exc:messagebox.showerror(LABELS['cleanup'],'Cleanup stopped: '+str(exc),parent=self.root)
        return True
    def cleanup(self):
        if self.task:return
        import install_cleanup as ic
        if not ic.find():
            messagebox.showinfo(LABELS['cleanup'],ic.summary([]),parent=self.root);self.status.set('Nothing to clean up');return
        self.tidy()
    def undo_cleanup(self):
        if self.task:return
        import install_cleanup as ic
        found=ic.archives()
        if not found:messagebox.showinfo('Undo last cleanup','There is no cleanup to undo.',parent=self.root);return
        if not messagebox.askyesno('Undo last cleanup','Put back everything moved to\n'+str(found[-1])+' ?',parent=self.root):return
        n,skipped=ic.restore(found[-1])
        msg=f'Restored {n} item(s).'+(('\nNot restored (a file with that name exists):\n'+'\n'.join(skipped[:10])) if skipped else '')
        messagebox.showinfo('Undo last cleanup',msg,parent=self.root);self.status.set(f'Restored {n} item(s) from the last cleanup')
    def start_everything(self):
        """V2.27 one-click start: tidy up, start the host if it is not already answering, open the workspace."""
        import webbrowser
        if self.task:return
        if not self.tidy(starting=True):self.status.set('Start cancelled');return
        url=configured_url()
        if host_running(url):
            webbrowser.open(url);self.status.set('Host already running. Opened the workspace: '+url);return
        self.start('host',confirm=False)
    def open_label_specs(self):
        """Open the bundled builder in the default browser. It runs offline; the shared host also serves it at /label-spec."""
        import webbrowser
        from label_specs import BUILDER, builder_uri
        if not BUILDER.is_file():
            messagebox.showerror('Label Spec Builder','The Label Spec Builder file is missing from this install:\n'+str(BUILDER),parent=self.root);return
        try:
            if os.name=='nt':os.startfile(str(BUILDER))
            else:webbrowser.open(builder_uri())
            self.status.set('Label Spec Builder opened in your browser. On the shared host use /label-spec so specs are saved for the whole room.')
        except OSError as exc:messagebox.showerror('Label Spec Builder','Could not open the builder: '+str(exc),parent=self.root)
    def open_workspace(self):
        """V2.25: everything (find, build, holds, new PDFs, follow-ups, reports) is one page on the host."""
        import webbrowser,json
        try:
            from registry_source import CONFIG
            from lan_setup import browser_url
            url=browser_url(json.loads(CONFIG.read_text(encoding='utf-8-sig')))
        except Exception:url='http://127.0.0.1:8765/'
        webbrowser.open(url);self.status.set('Opened '+url+' - start the shared browser host first if the page does not load.')
    def toggle_setup(self):
        if self.setup.winfo_manager():self.setup.pack_forget();self.setup_toggle.configure(text='Show settings')
        else:
            if self.tools.winfo_manager():self.toggle_tools()  # V2.27: one section open at a time so the window fits
            self.setup.pack(fill='x',after=self.setup_toggle.master);self.setup_toggle.configure(text='Hide settings')
    def update_host_summary(self):
        try:
            import json
            from registry_source import CONFIG
            from lan_setup import browser_url
            cfg=json.loads(CONFIG.read_text(encoding='utf-8-sig'))
            mode='QA + protected management' if cfg.get('host_access')=='management' else 'Read-only QA'
            reach='This PC only' if cfg.get('bind','127.0.0.1').startswith('127.') else 'Room network (verify firewall)'
            self.host_summary.set(f'{mode}  •  {reach}  •  {browser_url(cfg)}')
        except Exception:self.host_summary.set('Host settings need attention. Open Setup & access.')
    def configure_access(self):
        if self.task:return
        from hosted_management import access_dialog
        from registry_source import CONFIG
        try:
            access_dialog(self.root,CONFIG);self.root.after(500,self.watch_settings_dialog)
        except Exception as exc:messagebox.showerror('Hosted access',str(exc),parent=self.root)
    def watch_settings_dialog(self):
        self.update_host_summary()
        if any(isinstance(w,tk.Toplevel) for w in self.root.winfo_children()):self.root.after(500,self.watch_settings_dialog)
    def configure_lan(self):
        if self.task:return
        from lan_setup import dialog
        from registry_source import CONFIG
        try:dialog(self.root,CONFIG);self.update_host_summary()
        except Exception as exc:messagebox.showerror('Room network setup',str(exc),parent=self.root)
    def restore_registry(self):
        if self.task:return
        from registry_source import source
        from restore_bundled import preview, restore
        try:
            root,book=source()
            if not root.is_dir():raise FileNotFoundError('Proof folder unavailable: '+str(root))
            plan=preview(book)
            if plan[2]==plan[3]:
                messagebox.showinfo('Bundled registry',plan[4],parent=self.root);return
            confirm=simpledialog.askstring('Replace shared registry',plan[4]+'\n\nClose Excel and all other management/host sessions first. Type REPLACE to authorize:',parent=self.root)
            if confirm!='REPLACE':self.status.set('Cancelled — registry unchanged');return
            target,backup=restore(plan,confirm)
            self.status.set('Shared registry installed • 808 reviewed proofs')
            messagebox.showinfo('Registry installed',f'Shared registry ready: 808 Reviewed.\n\nWorkbook: {target}\nBackup: {backup or "None (no previous workbook)"}\n\nStart the shared browser host or QA lookup. Future publishing updates the network copy.',parent=self.root)
        except Exception as exc:
            self.status.set('Registry installation failed — see message')
            messagebox.showerror('Bundled registry installation',str(exc),parent=self.root)
    def configure_source(self):
        if self.task:return
        from registry_source import source, inspect, report, save_source
        try:
            root,book=source()
            try: detail=report(inspect(root,book))
            except Exception as exc: detail=f"Configured workbook: {book}\nCannot read: {exc}"
            if not messagebox.askyesno('Shared registry source',detail+'\n\nChoose a different master workbook and proof folder?',parent=self.root):return
            chosen=filedialog.askopenfilename(parent=self.root,title='Select completed LIVE master workbook',filetypes=[('Excel workbook','*.xlsx')],initialdir=str(book.parent))
            if not chosen:return
            folder=filedialog.askdirectory(parent=self.root,title='Select proof library folder',initialdir=str(root))
            if not folder:return
            info=inspect(Path(folder),Path(chosen))
            if messagebox.askyesno('Confirm shared registry',report(info)+'\n\nUse this workbook for QA and management? Future publishing changes this file.',parent=self.root):
                save_source(folder,chosen);self.status.set('Shared source saved. Start or restart the host.')
        except Exception as exc:messagebox.showerror('Shared registry source',str(exc),parent=self.root)
    def shortcut(self):
        if os.name!='nt':messagebox.showinfo('Desktop shortcut','Available on Windows only.',parent=self.root);return
        try:
            subprocess.run(['cscript.exe','//Nologo',str(APP/'create_shortcut.vbs')],capture_output=True,text=True,check=True,timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            messagebox.showinfo('Desktop shortcut','Proof Library shortcut created on your desktop.',parent=self.root)
        except Exception as exc:messagebox.showerror('Desktop shortcut',str(exc),parent=self.root)
    def button(self,parent,label,key,primary=False):
        b=ttk.Button(parent,text=label,style='Primary.TButton' if primary else 'TButton',command=lambda:self.start(key));self.buttons.append(b);return b
    def toggle_tools(self):
        if self.tools.winfo_manager(): self.tools.pack_forget();self.toggle.config(text='Show tools')
        else:
            if self.setup.winfo_manager():self.toggle_setup()
            self.tools.pack(fill='x',after=self.toggle.master);self.toggle.config(text='Hide tools')
    def append(self,text):
        self.output.configure(state='normal');self.output.insert('end',text);self.output.see('end');self.output.configure(state='disabled')
    def start(self,key,confirm=True):
        if self.task: return
        if key=='host' and not confirm:
            try:
                from web_host import settings, CONFIG
                address,*_=settings(CONFIG)
                if address.is_loopback and not messagebox.askyesno('Start Proof Library','This PC is set up to host for itself only, so other PCs cannot reach it.\n\nStart it here anyway? (Choose No, then Setup & access > Configure room network access, to share it with the room.)',parent=self.root):
                    self.status.set('Start cancelled');return
            except Exception as exc:messagebox.showerror('Hosting settings',str(exc),parent=self.root);return
        elif key=='host':
            from web_host import settings, CONFIG
            from lan_setup import browser_url
            import json
            try:
                address,*_=settings(CONFIG)
                if address.is_loopback:
                    if messagebox.askyesno('Local-only hosting','The host is configured for this PC only. Configure room network access now? Choose No to run a local test.',parent=self.root):
                        self.configure_lan();return
                cfg=json.loads(CONFIG.read_text(encoding='utf-8-sig'))
                if not messagebox.askyesno('Shared host',('Start browser hosting in '+cfg.get('host_access','read-only')+' mode?\n\nBrowser address: ')+browser_url(cfg)+'\n\nLAN access requires approved client networks and firewall/routing. Closing management stops the host.',parent=self.root):return
            except Exception as exc:messagebox.showerror('Hosting settings',str(exc),parent=self.root);return
        if key in ('admin','control') and not messagebox.askyesno('Proof Management','Open administrator workspace? Publishing requires authorized network write permissions. Use only one management instance at a time.',parent=self.root):return
        if key=='pdfs' and not messagebox.askyesno('Full PDF link check','This read-only check may take several minutes over the network. Continue?',parent=self.root):return
        try:
            self.logpath=log_folder()/f'{key}_{time.strftime("%Y%m%d_%H%M%S")}_{os.getpid()}_{time.time_ns()}.log'
            self.log=self.logpath.open('wb')
            self.logoffset=0;self.task=key;self.pending=list(TASKS[key])
            if key=='coverage':
                selected=filedialog.askopenfilename(parent=self.root,title='Optional active item list (CSV) — Cancel to audit current registry only',filetypes=[('CSV item list','*.csv')])
                if selected:self.pending=[('coverage_audit.py','--expected',selected)]
            for b in self.buttons:b.configure(state='disabled')
            self.status.set('Running '+LABELS[key]+'…')
            if key in APP_TASKS:self.root.withdraw()
            else:
                self.output.configure(state='normal');self.output.delete('1.0','end');self.output.configure(state='disabled');self.output.pack(fill='both',expand=True,pady=(6,0))
            self.next_step()
        except Exception as exc:self.finish(1,str(exc))
    def next_step(self):
        if not self.pending:self.finish(0);return
        args=self.pending.pop(0)
        self.log.write(('\n>>> '+repr(args)+'\n').encode());self.log.flush()
        env=os.environ.copy();env.update(PYTHONUTF8='1',PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(APP/'_vendor'),PYTHONNOUSERSITE='1')
        self.process=subprocess.Popen(command(args),cwd=APP,env=env,stdin=subprocess.DEVNULL,stdout=self.log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.root.after(250,self.poll)
    def poll(self):
        try:
            if self.task not in APP_TASKS:
                with self.logpath.open('rb') as f:
                    f.seek(self.logoffset);chunk=f.read();self.logoffset=f.tell()
                if chunk:self.append(chunk.decode('utf-8',errors='replace'))
            result=self.process.poll()
            if result is None:self.root.after(250,self.poll)
            elif result:self.finish(result)
            else:self.next_step()
        except Exception as exc:self.finish(1,str(exc))
    def finish(self,result,detail=''):
        key=self.task or 'launcher';self.task=None;self.pending=[];self.process=None
        if self.log:
            self.log.close();self.log=None
        self.root.deiconify();self.update_host_summary()
        for b in self.buttons:b.configure(state='normal')
        name=LABELS.get(key,key)
        self.status.set((f'{name} closed' if key in APP_TASKS else f'{name}: PASS') if result==0 else f'{name}: FAILED ({result})')
        if result:
            messagebox.showerror('Proof Library',f'{name} failed.\n{detail}\nLog: {self.logpath}',parent=self.root)
        elif key not in APP_TASKS:
            self.append(f'\nPASS — log saved to {self.logpath}\n')
    def close(self):
        if self.task:
            messagebox.showinfo('Proof Library','Close the application or let verification finish before exiting.',parent=self.root);return
        self.root.destroy()

def main():
    p=argparse.ArgumentParser();p.add_argument('--qa-only',action='store_true',help='Direct QA launch for a workstation shortcut');p.add_argument('--host',action='store_true');p.add_argument('--host-only',action='store_true');p.add_argument('--start',action='store_true',help='Open the launcher and press Start everything');a=p.parse_args()
    from bundled_runtime import bootstrap
    root=None; splash=None
    if not (a.host or a.host_only or a.qa_only):
        set_app_id(); root=tk.Tk(); splash=show_splash(root)
    try:
        print('Bundled packages:', bootstrap(), flush=True)
    except Exception as exc:
        print(f'STARTUP FAILED: {exc}', file=sys.stderr)
        if root is not None:
            splash.destroy();messagebox.showerror('Proof Library startup',str(exc));root.destroy()
        return 1
    if a.host or a.host_only:
        return subprocess.call(command(['web_host.py']+(['--host-only'] if a.host_only else ['--open-browser'])),cwd=APP)
    if a.qa_only:
        return subprocess.call(command(TASKS['qa'][0]),cwd=APP)
    splash.destroy();ui=Launcher(root);root.deiconify()
    if a.start:root.after(300,ui.start_everything)
    else:ui.start_button.focus_set()
    root.mainloop();return 0

if __name__=='__main__':raise SystemExit(main())
