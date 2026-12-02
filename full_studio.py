"""Production workspace with independent overlay/audio layers and MCP controls."""
import copy,json,tkinter as tk
from pathlib import Path
from tkinter import ttk,filedialog as fd,simpledialog as sd,messagebox as mb
from production_studio import ProductionStudio
from multitrack import layers, export_multitrack
from mcp_bridge import catalog,tool_call

class FullStudio(ProductionStudio):
    def __init__(self,root):
        super().__init__(root)
        root.title('Manarah AI Video Studio PRO | v0.4.0')
        menu=tk.Menu(root.nametowidget(root['menu']),tearoff=0); root.nametowidget(root['menu']).add_cascade(label='Tracks / Layers',menu=menu)
        menu.add_command(label='Add timed video or image overlay',command=lambda:self.add_layer('overlay'))
        menu.add_command(label='Add timed audio / voice track',command=lambda:self.add_layer('audio'))
        menu.add_command(label='Manage independent layers',command=self.manage_layers)
        bridge=tk.Menu(root.nametowidget(root['menu']),tearoff=0); root.nametowidget(root['menu']).add_cascade(label='WeftCut MCP',menu=bridge)
        bridge.add_command(label='Discover tools',command=lambda:self.mcp(False))
        bridge.add_command(label='Run MCP tool',command=lambda:self.mcp(True))
        self.timeline.configure(height=145)
    def add_layer(self,kind):
        if not self.guard(): return
        total=sum(c['end']-c['start'] for c in self.project['clips'])
        if total<.15: mb.showinfo('Timeline','Import at least one base clip'); return
        path=fd.askopenfilename(filetypes=[('Media','*.png *.jpg *.jpeg *.webp *.mp4 *.mov *.mkv *.webm')] if kind=='overlay' else [('Audio','*.wav *.mp3 *.m4a *.aac *.flac *.ogg')])
        if not path: return
        start=sd.askfloat('Layer','Timeline start seconds',initialvalue=0,minvalue=0,maxvalue=total-.1)
        if start is None: return
        length=sd.askfloat('Layer','Duration seconds',initialvalue=min(2,total-start),minvalue=.1,maxvalue=total-start)
        if length is None: return
        layer=dict(kind=kind,path=path,start=start,duration=length)
        if kind=='overlay':
            for key,default,low,high in [('x',.05,0,.95),('y',.05,0,.95),('width',.3,.05,1)]:
                v=sd.askfloat('Overlay',key+' as fraction of canvas',initialvalue=default,minvalue=low,maxvalue=high)
                if v is None: return
                layer[key]=v
        else:
            v=sd.askfloat('Audio','Volume (0–2)',initialvalue=.5,minvalue=0,maxvalue=2)
            if v is None: return
            layer['volume']=v
        updated=copy.deepcopy(self.project); updated.setdefault('layers',[]).append(layer)
        try: layers(updated,total); self.snapshot(); self.project=updated; self.refresh()
        except Exception as e: mb.showerror('Layer invalid',str(e))
    def manage_layers(self):
        if not self.guard(): return
        win=tk.Toplevel(self.root); win.title('Independent layers'); win.geometry('740x390')
        listing=tk.Listbox(win); listing.pack(fill='both',expand=True)
        def reload():
            listing.delete(0,'end')
            for l in self.project.get('layers',[]): listing.insert('end',f"{l['kind']} | {l['start']:.2f}s + {l['duration']:.2f}s | {Path(l['path']).name}")
        def remove():
            if not self.guard() or not listing.curselection(): return
            self.snapshot(); del self.project['layers'][listing.curselection()[0]]; self.refresh(); reload()
        ttk.Button(win,text='Remove selected layer',command=remove).pack(); reload()
    def draw_timeline(self):
        super().draw_timeline(); c=self.timeline
        total=sum(x['end']-x['start'] for x in self.project['clips'])
        if total<=0: return
        w=max(c.winfo_width()-100,1)
        c.create_text(8,119,anchor='w',text='OVERLAY',fill='#b0bbd0')
        c.create_text(8,139,anchor='w',text='VOICE',fill='#b0bbd0')
        for l in self.project.get('layers',[]):
            x=85+w*l['start']/total; end=x+w*l['duration']/total; y=111 if l['kind']=='overlay' else 131
            c.create_rectangle(x,y,end,y+15,fill='#8f5687' if l['kind']=='overlay' else '#ca9052',outline='')
    def export(self):
        if not self.guard(): return
        out=self.output_path(); p=self.settings()
        if not out: return
        def done(info):
            self.output=info['output']; self.log.insert('end',json.dumps(info,ensure_ascii=False)+'\n')
            mb.showinfo('Export complete','Decoded successfully. Review the final video and QC report.')
        self.work(lambda:export_multitrack(p,out,lambda x:self.events.put(('log',x))),done)
    def mcp(self,execute):
        if not self.guard(): return
        p=fd.askopenfilename(title='Choose the installed WeftCut MCP bridge binary',filetypes=[('Executable','*.exe'),('All','*')])
        if not p or not mb.askyesno('Trusted local bridge','Launch the selected executable as MCP server? Use the bridge path from WeftCut Connect Agent.'): return
        name=None; args={}
        if execute:
            name=sd.askstring('Tool','Tool name (discover catalog first)')
            if not name: return
            raw=sd.askstring('Arguments','JSON object',initialvalue='{}')
            if raw is None: return
            try: args=json.loads(raw)
            except Exception as e: mb.showerror('JSON',str(e)); return
            if not mb.askyesno('Confirm tool call',name+'\n'+json.dumps(args,ensure_ascii=False)[:1000]): return
        def done(result):
            win=tk.Toplevel(self.root); win.title('WeftCut MCP result'); win.geometry('850x580')
            t=tk.Text(win,wrap='word'); t.pack(fill='both',expand=True); t.insert('1.0',json.dumps(result,ensure_ascii=False,indent=2))
            t.configure(state='disabled')
        self.work(lambda:tool_call(p,name,args) if execute else catalog(p),done)
if __name__=='__main__':
    root=tk.Tk(); FullStudio(root); root.mainloop()
