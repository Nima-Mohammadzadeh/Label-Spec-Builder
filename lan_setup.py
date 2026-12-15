"""Explicit, private-network hosting setup. Never changes firewall or proof data."""
from __future__ import annotations
import ipaddress, json, os, socket, subprocess, tempfile
from pathlib import Path

PRIVATE=tuple(ipaddress.IPv4Network(s) for s in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def private_address(ip):
    return any(ip in n for n in PRIVATE)

def local_adapters():
    """Return (IPv4 address, prefix, display name) from Windows; manual entry if unavailable."""
    if os.name!='nt': return []
    ps="Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop | Where-Object {$_.AddressState -eq 'Preferred'} | Select-Object IPAddress,PrefixLength,InterfaceAlias | ConvertTo-Json -Compress"
    try:
        p=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],capture_output=True,text=True,check=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        rows=json.loads(p.stdout); rows=rows if isinstance(rows,list) else [rows]
        return [(str(ip),int(r['PrefixLength']),str(r['InterfaceAlias'])) for r in rows if private_address(ip:=ipaddress.IPv4Address(r['IPAddress']))]
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError): return []

def validate_lan(address,port,clients):
    ip=ipaddress.IPv4Address(address.strip()); port=int(port)
    if not private_address(ip): raise ValueError('Enter a specific private IPv4 address assigned to this host (not localhost, 0.0.0.0 or a public address).')
    if not 1<=port<=65535: raise ValueError('Port must be 1–65535.')
    nets=[ipaddress.IPv4Network(x.strip(),strict=False) for x in clients.split(',') if x.strip()]
    if not nets or any(not any(n.subnet_of(p) for p in PRIVATE) for n in nets): raise ValueError('Enter IT-approved private client CIDR ranges, separated by commas. Public or unrestricted ranges are not allowed.')
    # The host's own address must be allowed for browser startup and self-check.
    if not any(ip in n for n in nets): nets.append(ipaddress.IPv4Network(str(ip)+'/32'))
    return str(ip),port,list(dict.fromkeys(map(str,nets)))

def verify_bind(address):
    # Confirm that this is a local address without starting or exposing a listener.
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.bind((address,0))

def update_config(config,address,port,clients,*,approved=False,check_bind=True):
    if not approved: raise PermissionError('Explicit LAN approval is required.')
    address,port,nets=validate_lan(address,port,clients)
    if check_bind: verify_bind(address)
    config=Path(config)
    cfg=json.loads(config.read_text(encoding='utf-8-sig'))
    cfg.update(bind=address,port=port,allowed_clients=nets,lan_approved=True)
    fd,name=tempfile.mkstemp(dir=config.parent,suffix='.tmp');os.close(fd)
    try:
        Path(name).write_text(json.dumps(cfg,indent=2)+'\n',encoding='utf-8');os.replace(name,config)
    finally: Path(name).unlink(missing_ok=True)
    return cfg

def browser_url(cfg):
    return f"{'https' if cfg.get('tls_certificate') else 'http'}://{cfg.get('bind','127.0.0.1')}:{cfg.get('port',8765)}/"

def firewall_command(cfg):
    ip,port,nets=validate_lan(str(cfg['bind']),cfg['port'],','.join(cfg['allowed_clients']))
    remote=','.join("'"+n+"'" for n in nets)
    return (f"New-NetFirewallRule -DisplayName 'Proof Library LAN {ip}:{port}' "
            f"-Direction Inbound -Action Allow -Protocol TCP -LocalAddress '{ip}' -LocalPort {port} "
            f"-RemoteAddress {remote} -Profile Domain,Private")

def dialog(parent,config):
    import tkinter as tk
    from tkinter import ttk,messagebox
    from branding import set_window_icon
    cfg=json.loads(Path(config).read_text(encoding='utf-8-sig'))
    w=tk.Toplevel(parent);set_window_icon(w);w.title('Proof Library | Room network setup');w.geometry('830x615');w.minsize(710,560);w.transient(parent);w.grab_set()
    body=ttk.Frame(w,padding=20);body.pack(fill='both',expand=True);body.columnconfigure(0,weight=1)
    ttk.Label(body,text='Share Proof Library with the encoding room',font=('Segoe UI',15,'bold')).grid(row=0,column=0,sticky='w')
    ttk.Label(body,text='Choose this host PC’s private IPv4 address and the client networks approved by IT. Browser access is controlled by the hosted access settings. Do not use public internet access.',wraplength=740).grid(row=1,column=0,sticky='w',pady=(4,14))
    adapters=local_adapters();names=[f'{name} — {ip}/{prefix}' for ip,prefix,name in adapters]
    ipvar=tk.StringVar(value=cfg.get('bind','') if cfg.get('lan_approved') else '')
    portvar=tk.StringVar(value=str(cfg.get('port',8765)))
    clients=tk.StringVar(value=', '.join(cfg.get('allowed_clients',[])))
    adapter=ttk.Combobox(body,values=names,state='readonly');adapter.grid(row=2,column=0,sticky='ew',pady=(0,8))
    if not names: adapter.configure(state='disabled');adapter.set('No adapter list available — enter values from ipconfig or IT')
    elif not cfg.get('lan_approved') and len(names)==1: adapter.current(0);ip,prefix,_=adapters[0];ipvar.set(ip);clients.set(str(ipaddress.IPv4Network(f'{ip}/{prefix}',strict=False)))
    def choose(_=None):
        i=adapter.current()
        if i>=0:
            ip,prefix,_=adapters[i];ipvar.set(ip);clients.set(str(ipaddress.IPv4Network(f'{ip}/{prefix}',strict=False)))
    adapter.bind('<<ComboboxSelected>>',choose)
    fields=ttk.Frame(body);fields.grid(row=3,column=0,sticky='ew');fields.columnconfigure(1,weight=1)
    for i,(label,var) in enumerate((('Host IPv4 address',ipvar),('TCP port',portvar),('Allowed client CIDR ranges',clients))):
        ttk.Label(fields,text=label).grid(row=i,column=0,sticky='w',padx=(0,12),pady=4);ttk.Entry(fields,textvariable=var).grid(row=i,column=1,sticky='ew',pady=4)
    ttk.Label(body,text='Review the suggested subnet. For PCs on another VLAN, enter the additional approved CIDR ranges. IT may need to permit routing and inbound TCP.',wraplength=740).grid(row=4,column=0,sticky='w',pady=8)
    consent=tk.BooleanVar(value=False);ttk.Checkbutton(body,text='I have approval to share this service on the selected private networks.',variable=consent).grid(row=5,column=0,sticky='w')
    display=tk.Text(body,height=6,wrap='word',font=('Consolas',10));display.grid(row=7,column=0,sticky='nsew',pady=(6,0));body.rowconfigure(7,weight=1)
    status=tk.StringVar(value='Save the settings, then give the firewall command to IT.');ttk.Label(body,textvariable=status,wraplength=740).grid(row=8,column=0,sticky='w',pady=8)
    buttons=ttk.Frame(body);buttons.grid(row=6,column=0,sticky='ew',pady=(10,0));saved={}
    def show(c):
        saved.clear();saved.update(c);display.delete('1.0','end');display.insert('end','QA browser address: '+browser_url(c)+'\n\nIT / elevated PowerShell (not run automatically):\n'+firewall_command(c));status.set('Saved. Start the shared host; test the URL from a second PC. Firewall/routing are not verified.')
    def save():
        try:
            c=update_config(config,ipvar.get(),portvar.get(),clients.get(),approved=consent.get());show(c)
        except Exception as exc:messagebox.showerror('Network settings',str(exc),parent=w)
    def copy(kind):
        if not saved:messagebox.showinfo('Network setup','Save approved settings first.',parent=w);return
        w.clipboard_clear();w.clipboard_append(browser_url(saved) if kind=='url' else firewall_command(saved));status.set('Copied to clipboard.')
    ttk.Button(buttons,text='Save LAN settings',command=save).pack(side='left')
    ttk.Button(buttons,text='Copy QA address',command=lambda:copy('url')).pack(side='left',padx=6)
    ttk.Button(buttons,text='Copy firewall command',command=lambda:copy('rule')).pack(side='left')
    ttk.Button(buttons,text='Close',command=w.destroy).pack(side='right')
    parent.wait_window(w)
