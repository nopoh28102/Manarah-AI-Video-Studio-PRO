"""Production workspace: actual installed engine actions and output ingestion."""
import json, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog as fd, simpledialog as sd, messagebox as mb
from pro_studio import ProStudio
from production import (inventory, process_clip, inspect_media, render_motion_project,
                        render_blender, comfy_generate, launch_openmontage, launch_weftcut)

class ProductionStudio(ProStudio):
    def __init__(self,root):
        super().__init__(root)
        root.title('Manarah AI Video Studio PRO | Production workspace')
        menu=tk.Menu(root); root.config(menu=menu)
        m=tk.Menu(menu,tearoff=0); menu.add_cascade(label='Production engines',menu=m)
        for label,fn in [('Engine status',self.engines),('Render HyperFrames project',lambda:self.node_render('hyperframes')),('Render Remotion project',lambda:self.node_render('remotion')),('Render Blender animation',self.blender),('Run local ComfyUI workflow',self.comfy),('Launch OpenMontage + Codex',lambda:self.openmontage('codex')),('Launch OpenMontage + Claude',lambda:self.openmontage('claude')),('Launch WeftCut editor',self.weftcut)]: m.add_command(label=label,command=fn)
        effects=tk.Menu(menu,tearoff=0); menu.add_cascade(label='Enhancement',menu=effects)
        for label,key in [('Stabilization','stabilize'),('Denoise','denoise'),('Sharpen','sharpen'),('Motion interpolation 60fps','smooth60'),('Proxy copy 360p','proxy'),('Warm grade','warm')]:
            effects.add_command(label=label,command=lambda key=key:self.effect(key))
        quality=tk.Menu(menu,tearoff=0); menu.add_cascade(label='Quality review',menu=quality)
        quality.add_command(label='Analyze selected video',command=lambda:self.review(False)); quality.add_command(label='Analyze last export',command=lambda:self.review(True))
    def engines(self):
        mb.showinfo('Local engine detection','\n'.join(k+': '+(v or 'not detected') for k,v in inventory().items())+'\nExternal engines need separate installation. CLI detection is not authentication.')
    def output_path(self):
        return fd.asksaveasfilename(defaultextension='.mp4',filetypes=[('MP4','*.mp4')])
    def ingest(self,result):
        self.snapshot(); self.project['clips'].append({'path':result['output'],'start':0,'end':result['duration']}); self.output=result['output']; self.refresh(); self.log.insert('end','Generated media: '+result['output']+'\n')
        mb.showinfo('Completed','Media added to timeline. Review before export.')
    def node_render(self,kind):
        if not self.guard(): return
        folder=fd.askdirectory(title='Select installed trusted '+kind+' project')
        if not folder or not mb.askyesno('Run project code','Run this trusted project and its installed dependencies?'): return
        entry=composition=''
        if kind=='remotion':
            entry=sd.askstring('Entry','Relative entry file, e.g. src/index.ts')
            composition=sd.askstring('Composition','Composition ID') if entry else None
            if not composition: return
        out=self.output_path()
        if out: self.work(lambda:render_motion_project(kind,folder,out,entry,composition),self.ingest)
    def blender(self):
        if not self.guard(): return
        src=fd.askopenfilename(filetypes=[('Blender','*.blend')])
        if not src: return
        fps=sd.askinteger('Frame rate','Match scene FPS',initialvalue=30,minvalue=1,maxvalue=120)
        if fps is None: return
        out=self.output_path()
        if out and mb.askyesno('Render','Render animation in background? This can be slow.'): self.work(lambda:render_blender(src,out,fps),self.ingest)
    def comfy(self):
        if not self.guard(): return
        src=fd.askopenfilename(filetypes=[('API workflow','*.json')])
        if not src: return
        port=sd.askinteger('ComfyUI','Local server port',initialvalue=8188,minvalue=1,maxvalue=65535)
        if port is None: return
        out=self.output_path()
        if out and mb.askyesno('Execute workflow','Use only a trusted API graph on your local server. Custom nodes may call external paid services. Run this graph?'):
            self.work(lambda:comfy_generate(src,out,port,progress=lambda x:self.events.put(('log',x))),self.ingest)
    def openmontage(self,agent):
        if not self.guard(): return
        folder=fd.askdirectory(title='Installed OpenMontage folder')
        if not folder: return
        if not mb.askyesno('Interactive agent','Launch agent in trusted project; review its own permissions and any provider costs. Import finished video with Add clips.'): return
        try: launch_openmontage(folder,agent)
        except Exception as e: mb.showerror('Launch failed',str(e))
    def weftcut(self):
        if not self.guard(): return
        path=fd.askopenfilename(title='Installed WeftCut app',filetypes=[('Executable','*.exe')])
        if path and mb.askyesno('External editor','Launch WeftCut? Connect your agents in its own MCP panel; export a video to import here.'):
            try: launch_weftcut(path)
            except Exception as e: mb.showerror('Launch failed',str(e))
    def effect(self,key):
        if not self.guard(): return
        i=self.selected()
        if i is None: return
        src=self.project['clips'][i]['path']; out=self.output_path()
        if out: self.work(lambda:process_clip(src,out,key),self.ingest)
    def review(self,export):
        if not self.guard(): return
        i=self.selected(); src=self.output if export else self.project['clips'][i]['path'] if i is not None else None
        if not src: return
        def done(report):
            win=tk.Toplevel(self.root); win.title('Technical quality report'); win.geometry('720x500')
            t=tk.Text(win,wrap='word'); t.pack(fill='both',expand=True); t.insert('1.0',json.dumps(report,ensure_ascii=False,indent=2)); t.configure(state='disabled')
            def save():
                p=fd.asksaveasfilename(defaultextension='.json')
                if p: Path(p).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            ttk.Button(win,text='Save report',command=save).pack()
        self.work(lambda:inspect_media(src),done)
if __name__=='__main__':
    root=tk.Tk(); ProductionStudio(root); root.mainloop()
