import copy, json, os, queue, subprocess, sys, threading, tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog as fd, messagebox as mb, simpledialog as sd
from engine import PRESETS, video_info, duration, render, save_project, silence, speech_ranges, apply_plan, tool
from providers import plan_with, eleven_voice, transcribe

class Studio:
    def __init__(self,root):
        self.root=root; self.project={'clips':[]}; self.history=[]; self.events=queue.Queue(); self.busy=False; self.output=None
        root.title('Manarah AI Video Studio PRO • Local Edition'); root.geometry('1080x720'); root.minsize(1000,640)
        style=ttk.Style(root); style.theme_use('clam'); style.configure('TFrame',background='#172333'); style.configure('TLabel',background='#172333',foreground='#e8edf5'); style.configure('TButton',padding=7); style.configure('Title.TLabel',font=('Arial',22,'bold'),foreground='#e8cda4'); root.configure(bg='#172333')
        bar=ttk.Frame(root,padding=15); bar.pack(fill='x'); ttk.Label(bar,text='MANARAH  /  AI VIDEO STUDIO',style='Title.TLabel').pack(side='left'); ttk.Button(bar,text='Check tools',command=self.check).pack(side='right')
        body=ttk.Frame(root,padding=12); body.pack(fill='both',expand=True)
        left=ttk.Frame(body); left.pack(side='left',fill='both',expand=True); right=ttk.Frame(body,padding=(12,0)); right.pack(side='right',fill='y')
        controls=ttk.Frame(left); controls.pack(fill='x')
        for name,fn in [('Add clips',self.add),('Trim',self.trim),('Up',lambda:self.move(-1)),('Down',lambda:self.move(1)),('Remove',self.remove),('Undo',self.undo)]: ttk.Button(controls,text=name,command=fn).pack(side='left',padx=2)
        self.tree=ttk.Treeview(left,columns=('file','start','end'),show='headings',height=11,selectmode='browse')
        for k,w in [('file',320),('start',80),('end',80)]: self.tree.heading(k,text=k.title()); self.tree.column(k,width=w,stretch=k=='file')
        self.tree.pack(fill='both',expand=True,pady=8)
        self.status=tk.StringVar(value='Add video clips to start. Originals are preserved.'); ttk.Label(left,textvariable=self.status,wraplength=600).pack(fill='x')
        self.log=tk.Text(left,height=8,bg='#0f1722',fg='#dbe9f6',insertbackground='white',wrap='word'); self.log.pack(fill='both',pady=8)
        self.title=tk.StringVar(); self.preset=tk.StringVar(value='landscape'); self.grade=tk.BooleanVar(value=True); self.clean=tk.BooleanVar(value=True); self.volume=tk.DoubleVar(value=.12)
        for label,var in [('Animated title / عنوان',self.title)]: ttk.Label(right,text=label).pack(anchor='w'); ttk.Entry(right,textvariable=var,width=32).pack(fill='x')
        ttk.Label(right,text='Output format').pack(anchor='w',pady=(8,0)); ttk.Combobox(right,values=list(PRESETS),textvariable=self.preset,state='readonly').pack(fill='x')
        ttk.Checkbutton(right,text='Color enhancement',variable=self.grade).pack(anchor='w'); ttk.Checkbutton(right,text='Clean dialogue',variable=self.clean).pack(anchor='w'); ttk.Label(right,text='Music volume').pack(anchor='w'); ttk.Scale(right,from_=0,to=1,variable=self.volume).pack(fill='x')
        actions=ttk.Frame(right); actions.pack(fill='x',pady=4)
        for i,(label,fn) in enumerate([('Music / narration',lambda:self.asset('music')),('Import SRT',lambda:self.asset('subtitles')),('Clear assets',self.clear_assets),('Remove silence',self.auto_silence),('Transcribe (local)',self.stt),('Claude plan',lambda:self.ai('claude')),('Codex plan',lambda:self.ai('codex')),('ElevenLabs voice',self.voice),('Save project',self.save),('Open project',self.load),('Create motion video',self.motion),('Render MP4',self.export),('Open last export',self.play)]):
            ttk.Button(actions,text=label,command=fn).grid(row=i//2,column=i%2,sticky='ew',padx=2,pady=2)
        actions.columnconfigure(0,weight=1); actions.columnconfigure(1,weight=1)
        root.after(100,self.poll); root.protocol('WM_DELETE_WINDOW',self.close)
    def close(self):
        if self.busy: mb.showinfo('Busy','Wait for active processing before closing.'); return
        self.root.destroy()
    def guard(self):
        if self.busy: mb.showinfo('Busy','An operation is active.'); return False
        return True
    def snapshot(self): self.history.append(copy.deepcopy(self.project)); self.history=self.history[-30:]
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i,c in enumerate(self.project['clips']): self.tree.insert('', 'end',iid=str(i),values=(Path(c['path']).name,f"{c['start']:.2f}",f"{c['end']:.2f}"))
        self.status.set(f"{len(self.project['clips'])} clips • {sum(c['end']-c['start'] for c in self.project['clips']):.2f} seconds")
    def selected(self):
        sel=self.tree.selection(); return int(sel[0]) if sel else None
    def settings(self): return {**copy.deepcopy(self.project),'title':self.title.get(),'preset':self.preset.get(),'grade':self.grade.get(),'clean_audio':self.clean.get(),'music_volume':self.volume.get()}
    def add(self):
        if not self.guard(): return
        paths=fd.askopenfilenames(filetypes=[('Video','*.mp4 *.mov *.mkv *.webm *.avi'),('All','*')]); self.snapshot()
        for p in paths:
            try: self.project['clips'].append({'path':p,'start':0,'end':duration(video_info(p))})
            except Exception as e: mb.showerror('Import failed',str(e))
        self.refresh()
    def trim(self):
        if not self.guard(): return
        i=self.selected()
        if i is None: return
        c=self.project['clips'][i]; a=sd.askfloat('Trim','Start seconds',initialvalue=c['start'],minvalue=0)
        if a is None: return
        b=sd.askfloat('Trim','End seconds',initialvalue=c['end'],minvalue=a+.15)
        if b is None: return
        if b>duration(video_info(c['path'])): mb.showerror('Trim','End exceeds duration'); return
        self.snapshot(); c.update(start=a,end=b); self.refresh()
    def move(self,d):
        if not self.guard(): return
        i=self.selected(); clips=self.project['clips']
        if i is not None and 0<=i+d<len(clips): self.snapshot(); clips[i],clips[i+d]=clips[i+d],clips[i]; self.refresh(); self.tree.selection_set(str(i+d))
    def remove(self):
        if not self.guard(): return
        i=self.selected()
        if i is not None: self.snapshot(); del self.project['clips'][i]; self.refresh()
    def undo(self):
        if self.guard() and self.history: self.project=self.history.pop(); self.refresh()
    def asset(self,key):
        if not self.guard(): return
        p=fd.askopenfilename(filetypes=[('SRT','*.srt')] if key=='subtitles' else [('Audio','*.mp3 *.wav *.m4a *.flac *.ogg')])
        if p: self.snapshot(); self.project[key]=p; self.log.insert('end',key+': '+Path(p).name+'\n')
    def clear_assets(self):
        if self.guard(): self.snapshot(); self.project.pop('music',None); self.project.pop('subtitles',None)
    def save(self):
        if not self.guard(): return
        p=fd.asksaveasfilename(defaultextension='.json',filetypes=[('Project','*.json')]);
        if p:
            try: save_project(p,self.settings())
            except Exception as e: mb.showerror('Save failed',str(e))
    def load(self):
        if not self.guard(): return
        p=fd.askopenfilename(filetypes=[('Project','*.json')]);
        if not p: return
        try:
            from engine import validate
            data=json.loads(Path(p).read_text(encoding='utf-8')); validate(data); self.snapshot(); self.project=data; self.title.set(data.get('title','')); self.preset.set(data.get('preset','landscape')); self.grade.set(data.get('grade',True)); self.clean.set(data.get('clean_audio',True)); self.volume.set(data.get('music_volume',.12)); self.refresh()
        except Exception as e: mb.showerror('Open failed',str(e))
    def work(self,fn,done):
        if not self.guard(): return
        self.busy=True; self.status.set('Processing…')
        def task():
            try: self.events.put(('done',done,fn()))
            except Exception as e: self.events.put(('error',str(e)))
        threading.Thread(target=task,daemon=True).start()
    def poll(self):
        try:
            while True:
                e=self.events.get_nowait()
                if e[0]=='log': self.log.insert('end',e[1]+'\n'); self.log.see('end')
                elif e[0]=='done': self.busy=False; self.refresh(); e[1](e[2])
                else: self.busy=False; self.refresh(); mb.showerror('Operation failed',e[1])
        except queue.Empty: pass
        finally: self.root.after(100,self.poll)
    def auto_silence(self):
        if not self.guard(): return
        i=self.selected()
        if i is None: return
        c=copy.deepcopy(self.project['clips'][i])
        def done(r):
            if r and mb.askyesno('Review cuts',f'Keep {len(r)} ranges? This may remove intentional pauses.'):
                self.snapshot(); self.project['clips'][i:i+1]=[{**c,'start':a,'end':b} for a,b in r]; self.refresh()
            elif not r: mb.showinfo('Review','No usable speech ranges; no changes.')
        self.work(lambda:speech_ranges(c['start'],c['end'],silence(c['path'])),done)
    def ai(self,agent):
        if not self.guard(): return
        brief=sd.askstring('Editing brief','Describe cuts and timing. Clip timing metadata and your brief are sent to the provider. No media is sent.')
        if not brief or not mb.askyesno('External AI','Use your authenticated CLI and its quota?'): return
        p=self.settings()
        def done(plan):
            try:
                updated=apply_plan(p,plan)
                if mb.askyesno('Review plan',json.dumps(plan,ensure_ascii=False,indent=2)[:3500]+'\nApply?'): self.snapshot(); self.project=updated; self.refresh()
            except Exception as e: mb.showerror('Invalid plan',str(e))
        self.work(lambda:plan_with(agent,p,brief),done)
    def stt(self):
        if not self.guard(): return
        i=self.selected()
        if i is None: return
        p=self.project['clips'][i]['path']; out=fd.asksaveasfilename(defaultextension='.srt')
        if out and mb.askyesno('Transcription','Transcribe full source (Arabic). Model may download on first use. SRT timing refers to original source.'): self.work(lambda:transcribe(p,out),lambda r:mb.showinfo('SRT saved',r+'\nAlign to final timeline before importing.'))
    def voice(self):
        if not self.guard(): return
        text=sd.askstring('ElevenLabs','Voiceover text (sent externally)'); voice=sd.askstring('ElevenLabs','Voice ID') if text else None
        if not voice: return
        p=fd.asksaveasfilename(defaultextension='.mp3')
        if p and mb.askyesno('Paid generation','This sends text to ElevenLabs and may consume paid credits. Generate?'): self.work(lambda:eleven_voice(text,voice,p),lambda r:mb.showinfo('Voice saved',r+'\nImport it as an audio bed if desired.'))
    def motion(self):
        if not self.guard(): return
        from motion import create_motion
        script=sd.askstring('Motion cards','Enter scenes separated by |. Arabic or English. Example: Welcome | Learn | Practice')
        if not script: return
        seconds=sd.askfloat('Motion cards','Seconds per scene',initialvalue=4,minvalue=2,maxvalue=12)
        if seconds is None: return
        p=fd.asksaveasfilename(defaultextension='.mp4',filetypes=[('MP4','*.mp4')]); preset=self.preset.get()
        if p:
            def done(result):
                self.snapshot(); self.project['clips'].append({'path':result['output'],'start':0,'end':result['duration']}); self.output=result['output']; self.refresh(); mb.showinfo('Motion created','Video added to your timeline.')
            self.work(lambda:create_motion(script.split('|'),p,preset,seconds),done)
    def export(self):
        if not self.guard(): return
        p=fd.asksaveasfilename(defaultextension='.mp4',filetypes=[('MP4','*.mp4')]); project=self.settings()
        if not p: return
        def done(info): self.output=info['output']; self.log.insert('end',json.dumps(info,ensure_ascii=False)+'\n'); mb.showinfo('Rendered','MP4 decoded successfully. Review visual quality before publishing.')
        self.work(lambda:render(project,p,lambda msg:self.events.put(('log',msg))),done)
    def play(self):
        if self.output:
            if os.name=='nt': os.startfile(self.output)
            else: subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',self.output])
    def check(self):
        status=[]
        for n in ('ffmpeg','ffprobe','codex','claude'):
            try: status.append(n+': '+tool(n))
            except RuntimeError: status.append(n+': not installed')
        mb.showinfo('Tool status','\n'.join(status))
if __name__=='__main__':
    root=tk.Tk(); Studio(root); root.mainloop()
