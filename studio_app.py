"""Integrated local analysis → approved AI edit plan → render → technical review."""
import json, tkinter as tk
from pathlib import Path
from tkinter import ttk,filedialog as fd,simpledialog as sd,messagebox as mb
from full_studio import FullStudio
from intelligence import analyze, local_plan, collaborative_plan, reference_profile, render_review
from engine import apply_plan

class StudioApp(FullStudio):
    def __init__(self,root):
        super().__init__(root); root.title('Manarah AI Video Studio PRO | v0.5.0')
        menu=root.nametowidget(root['menu']); smart=tk.Menu(menu,tearoff=0); menu.add_cascade(label='Smart production',menu=smart)
        smart.add_command(label='Analyze footage locally',command=lambda:self.smart('analysis'))
        smart.add_command(label='Local silence editing plan',command=lambda:self.smart('local'))
        smart.add_command(label='Claude + Codex production plan',command=lambda:self.smart('both'))
        smart.add_command(label='Reference video technical profile',command=self.reference)
        smart.add_command(label='Render + technical review',command=self.export)
    def report(self,title,data):
        win=tk.Toplevel(self.root); win.title(title); win.geometry('860x580')
        t=tk.Text(win,wrap='word'); t.pack(fill='both',expand=True); t.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2)); t.configure(state='disabled')
        def save():
            path=fd.asksaveasfilename(defaultextension='.json')
            if path: Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        ttk.Button(win,text='Save JSON report',command=save).pack()
    def smart(self,mode):
        if not self.guard(): return
        if not self.project['clips']: mb.showinfo('Source','Import video first'); return
        model=''
        if mb.askyesno('Local vision','Use an installed local Ollama vision model? Two sampled images per clip are sent only to the selected local server. Verify that it is not a remote proxy.'):
            model=sd.askstring('Vision model','Installed local model name',initialvalue='qwen3-vl:8b')
            if not model: return
        brief=''
        if mode=='both':
            brief=sd.askstring('Creative brief','Describe your editing goals')
            if not brief or not mb.askyesno('Provider consent','Send the timing and optional local visual descriptions (not frame bytes) plus your brief to Claude and Codex? This uses your quotas.'): return
        p=self.settings()
        def progress(msg): self.events.put(('log',msg))
        def process():
            obs=analyze(p,model or '',progress=progress)
            if mode=='analysis': return {'observations':obs}
            plan=local_plan(p,obs) if mode=='local' else collaborative_plan(p,brief,obs,'both',progress)
            return {'observations':obs,'plan':plan}
        def done(result):
            self.report('Source analysis / proposed edit',result)
            plan=result.get('plan')
            if plan and mb.askyesno('Apply plan','Apply proposed source trims? Check the report first. Existing timed overlays and captions may need realignment.'):
                try:
                    updated=apply_plan(p,plan); self.snapshot(); self.project=updated; self.refresh()
                except Exception as e: mb.showerror('Plan invalid',str(e))
        self.work(process,done)
    def reference(self):
        if not self.guard(): return
        p=fd.askopenfilename(filetypes=[('Video','*.mp4 *.mov *.mkv *.webm')])
        if p: self.work(lambda:reference_profile(p),lambda result:self.report('Reference technical profile',result))
    def export(self):
        if not self.guard(): return
        path=self.output_path(); p=self.settings()
        if not path: return
        def done(result):
            self.output=result['output']; self.report('Render technical review',result)
        self.work(lambda:render_review(p,path,lambda m:self.events.put(('log',m))),done)
if __name__=='__main__':
    root=tk.Tk(); StudioApp(root); root.mainloop()
