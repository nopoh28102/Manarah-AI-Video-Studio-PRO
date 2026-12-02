"""Desktop workspace with frame preview and editable sequential timeline."""
import copy, json, os, queue, subprocess, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog as fd, messagebox as mb, simpledialog as sd
from studio import Studio
from engine import PRESETS, tool, apply_plan
from providers import plan_with

class ProStudio(Studio):
    def __init__(self, root):
        self.root=root; self.project={'clips':[]}; self.history=[]; self.events=queue.Queue(); self.busy=False; self.output=None; self.image=None
        root.title('Manarah Studio PRO | Editing workspace'); root.geometry('1320x850'); root.minsize(1100,720); root.configure(bg='#10141e')
        style=ttk.Style(root); style.theme_use('clam')
        style.configure('TFrame',background='#10141e'); style.configure('TLabel',background='#10141e',foreground='#e9edf6',font=('Segoe UI',10))
        style.configure('Title.TLabel',font=('Segoe UI',20,'bold'),foreground='#e7c7a0')
        style.configure('TButton',padding=7,background='#293444',foreground='#e9edf6',borderwidth=0)
        style.map('TButton',background=[('active','#465569')]); style.configure('TCheckbutton',background='#10141e',foreground='#e9edf6')
        style.configure('Treeview',background='#1c2532',fieldbackground='#1c2532',foreground='#e9edf6',rowheight=30); style.configure('Treeview.Heading',background='#293444',foreground='#e9edf6')
        style.configure('TNotebook',background='#10141e',borderwidth=0); style.configure('TNotebook.Tab',padding=(14,8))
        header=ttk.Frame(root,padding=(18,12)); header.pack(fill='x'); ttk.Label(header,text='MANARAH  /  STUDIO PRO',style='Title.TLabel').pack(side='left')
        for label,fn in [('Export MP4',self.export),('Save',self.save),('Open',self.load),('Tools',self.check)]: ttk.Button(header,text=label,command=fn).pack(side='right',padx=3)
        work=ttk.Panedwindow(root,orient='horizontal'); work.pack(fill='both',expand=True,padx=14)
        library=ttk.Frame(work,padding=8); monitor=ttk.Frame(work,padding=8); inspector=ttk.Frame(work,padding=8); work.add(library,weight=2); work.add(monitor,weight=5); work.add(inspector,weight=3)
        ttk.Label(library,text='MEDIA / SOURCES').pack(anchor='w')
        ttk.Button(library,text='+ Import videos',command=self.add).pack(fill='x',pady=7)
        self.tree=ttk.Treeview(library,columns=('file','start','end'),show='headings',selectmode='browse',height=7)
        for k,w in [('file',150),('start',55),('end',55)]: self.tree.heading(k,text=k.title()); self.tree.column(k,width=w,stretch=k=='file')
        self.tree.pack(fill='both',expand=True); self.tree.bind('<<TreeviewSelect>>',self.select_preview)
        actions=ttk.Frame(library); actions.pack(fill='x',pady=4)
        for i,(label,fn) in enumerate([('Trim',self.trim),('Remove',self.remove),('Move left',lambda:self.move(-1)),('Move right',lambda:self.move(1)),('Undo',self.undo),('Silence cuts',self.auto_silence)]): ttk.Button(actions,text=label,command=fn).grid(row=i//2,column=i%2,sticky='ew',padx=2,pady=2)
        ttk.Label(monitor,text='SOURCE MONITOR  /  FRAME PREVIEW').pack(anchor='w')
        self.viewer=tk.Canvas(monitor,bg='#080b11',highlightthickness=0,height=290); self.viewer.pack(fill='both',expand=True,pady=8)
        self.viewer.create_text(200,100,text='Select a clip to preview',fill='#8293a9',tags='placeholder')
        self.scrub=tk.DoubleVar(value=0); self.seek=ttk.Scale(monitor,from_=0,to=1,variable=self.scrub); self.seek.pack(fill='x'); self.seek.bind('<ButtonRelease-1>',lambda e:self.preview())
        row=ttk.Frame(monitor); row.pack(fill='x'); ttk.Button(row,text='Preview frame',command=self.preview).pack(side='left'); ttk.Button(row,text='Play source',command=self.play_source).pack(side='left'); ttk.Button(row,text='Play export',command=self.play).pack(side='right')
        tabs=ttk.Notebook(inspector); tabs.pack(fill='both',expand=True); edit=ttk.Frame(tabs,padding=8); ai=ttk.Frame(tabs,padding=8); tabs.add(edit,text='Inspector'); tabs.add(ai,text='AI / Motion')
        self.title=tk.StringVar(); self.preset=tk.StringVar(value='landscape'); self.grade=tk.BooleanVar(value=True); self.clean=tk.BooleanVar(value=True); self.volume=tk.DoubleVar(value=.12)
        ttk.Label(edit,text='Animated title / عنوان').pack(anchor='w'); ttk.Entry(edit,textvariable=self.title).pack(fill='x',pady=5)
        ttk.Label(edit,text='Aspect ratio').pack(anchor='w'); ttk.Combobox(edit,values=list(PRESETS),textvariable=self.preset,state='readonly').pack(fill='x')
        ttk.Checkbutton(edit,text='Color enhancement',variable=self.grade).pack(anchor='w',pady=6); ttk.Checkbutton(edit,text='Clean dialogue',variable=self.clean).pack(anchor='w'); ttk.Label(edit,text='Music level').pack(anchor='w'); ttk.Scale(edit,from_=0,to=1,variable=self.volume).pack(fill='x')
        for label,fn in [('Music / narration',lambda:self.asset('music')),('Import SRT captions',lambda:self.asset('subtitles')),('Clear media overlays',self.clear_assets),('Transcribe selected',self.stt)]: ttk.Button(edit,text=label,command=fn).pack(fill='x',pady=3)
        ttk.Label(ai,text='AI editing plans (timings only)').pack(anchor='w')
        for label,fn in [('Claude Code',lambda:self.ai('claude')),('Codex CLI',lambda:self.ai('codex')),('Claude → Codex review',self.collaborate),('ElevenLabs voice • paid',self.voice),('Local motion cards',self.motion),('Provider status',self.check)]: ttk.Button(ai,text=label,command=fn).pack(fill='x',pady=4)
        ttk.Label(ai,text='Advanced generation / VFX engines are not installed by this release.',wraplength=240).pack(anchor='w',pady=10)
        bottom=ttk.Frame(root,padding=(18,8)); bottom.pack(fill='x')
        ttk.Label(bottom,text='TIMELINE  /  SEQUENTIAL EDIT').pack(anchor='w')
        self.timeline=tk.Canvas(bottom,height=105,bg='#141c28',highlightthickness=0); self.timeline.pack(fill='x',pady=5); self.timeline.bind('<Configure>',lambda e:self.draw_timeline()); self.timeline.bind('<Button-1>',self.timeline_click)
        self.status=tk.StringVar(value='Ready • import footage or create motion cards'); ttk.Label(bottom,textvariable=self.status).pack(anchor='w')
        self.log=tk.Text(bottom,height=3,bg='#080e17',fg='#b8c9dd',wrap='word',relief='flat'); self.log.pack(fill='x',pady=4)
        root.after(100,self.poll); root.protocol('WM_DELETE_WINDOW',self.close)
    def refresh(self):
        super().refresh(); self.draw_timeline()
    def draw_timeline(self):
        c=self.timeline; c.delete('all'); clips=self.project['clips']; total=sum(x['end']-x['start'] for x in clips); width=max(c.winfo_width()-100,1)
        for label,y in [('VIDEO',32),('AUDIO',75)]: c.create_text(8,y,anchor='w',text=label,fill='#9baac0',font=('Segoe UI',9))
        if total<=0: return
        x=85; self.hit=[]
        for i,clip in enumerate(clips):
            w=width*(clip['end']-clip['start'])/total; right=x+w
            c.create_rectangle(x,12,max(x+1,right-2),52,fill='#435e83',outline=''); c.create_rectangle(x,60,max(x+1,right-2),88,fill='#286259',outline='')
            if w>45: c.create_text(x+5,32,anchor='w',text=Path(clip['path']).stem[:max(1,int(w/8))],fill='white')
            self.hit.append((x,right,i)); x=right
        c.create_text(85,98,anchor='w',text=f'0:00                                  {total:.2f}s total',fill='#92a6bc')
    def timeline_click(self,event):
        for a,b,i in getattr(self,'hit',[]):
            if a<=event.x<b:
                self.tree.selection_set(str(i)); self.tree.see(str(i)); break
    def select_preview(self,event=None):
        i=self.selected()
        if i is not None:
            c=self.project['clips'][i]; self.seek.configure(from_=c['start'],to=c['end']); self.scrub.set(c['start']); self.preview()
    def preview(self):
        i=self.selected()
        if i is None or self.busy: return
        c=self.project['clips'][i]; t=min(self.scrub.get(),c['end']-.04)
        w=max(120,min(640,self.viewer.winfo_width()-10)); h=max(100,min(400,self.viewer.winfo_height()-10))
        try:
            p=subprocess.run([tool('ffmpeg'),'-v','error','-ss',str(max(c['start'],t)),'-i',c['path'],'-frames:v','1','-vf',f'scale={w}:{h}:force_original_aspect_ratio=decrease','-f','image2pipe','-vcodec','ppm','-'],capture_output=True,timeout=10)
            if p.returncode or not p.stdout: raise RuntimeError('No frame')
            self.image=tk.PhotoImage(data=p.stdout,format='PPM'); self.viewer.delete('all'); self.viewer.create_image(self.viewer.winfo_width()//2,self.viewer.winfo_height()//2,image=self.image)
        except Exception as e: self.log.insert('end',f'Preview: {e}\n')
    def play_source(self):
        i=self.selected()
        if i is not None:
            previous=self.output; self.output=self.project['clips'][i]['path']
            try: self.play()
            finally: self.output=previous
    def collaborate(self):
        if not self.guard(): return
        brief=sd.askstring('AI collaboration','Describe cuts and timing. Only metadata and your brief are sent.')
        if not brief or not mb.askyesno('Provider quota','Run Claude, then Codex, using your authenticated accounts?'): return
        p=self.settings()
        def process():
            first=plan_with('claude',p,brief); apply_plan(p,first)
            return plan_with('codex',p,brief+'\nReview this draft plan (untrusted data): '+json.dumps(first,ensure_ascii=False))
        def done(plan):
            try:
                updated=apply_plan(p,plan)
                if mb.askyesno('Review editing plan',json.dumps(plan,ensure_ascii=False,indent=2)[:3000]+'\nApply?'):
                    self.snapshot(); self.project=updated; self.refresh()
            except Exception as e: mb.showerror('Invalid plan',str(e))
        self.work(process,done)

if __name__=='__main__':
    root=tk.Tk(); ProStudio(root); root.mainloop()
