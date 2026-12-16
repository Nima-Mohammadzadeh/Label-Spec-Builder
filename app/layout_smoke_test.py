import sys, tkinter as tk
from tkinter import ttk
from proof_lookup import launch_gui,DEMO_BOOK,DEFAULT_ROOT
Base=tk.Tk
class Window(Base):
 def mainloop(self,*a,**kw):
  def walk(w):
   yield w
   for c in w.winfo_children():yield from walk(c)
  def check():
   self.geometry('1000x680');self.update_idletasks()
   tree=next(w for w in walk(self) if isinstance(w,ttk.Treeview));tree.selection_set(tree.get_children()[0]);self.update()
   for label in ('Open PDF','Copy UPC / Item','More actions'):
    b=next(w for w in walk(self) if isinstance(w,ttk.Button) and w.cget('text')==label)
    assert b.winfo_ismapped() and b.winfo_height()>20,(label,b.winfo_height())
   tabs=next(w for w in walk(self) if isinstance(w,ttk.Notebook));tabs.select(1);self.update()
   b=next(w for w in walk(self) if isinstance(w,ttk.Button) and w.cget('text')=='Publish Selected Reviewed Proof'); assert b.winfo_ismapped() and b.winfo_height()>20
   fields=[w for w in walk(self.nametowidget(tabs.select())) if isinstance(w,ttk.Entry)]; assert len(fields)==5 and all(w.winfo_ismapped() and w.winfo_height()>15 for w in fields),[(w.winfo_ismapped(),w.winfo_height()) for w in fields]
   print('Minimum window layout: primary QA and publish controls visible.'); self.destroy()
  self.after(1800,check);super().mainloop(*a,**kw)
 def report_callback_exception(self,*exc):
  import traceback;traceback.print_exception(*exc);self.destroy();raise SystemExit(1)
tk.Tk=Window
launch_gui(DEMO_BOOK,DEFAULT_ROOT,automatic=False,allow_publish=True)
