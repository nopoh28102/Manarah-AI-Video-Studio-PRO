"""Safe fixed Manim scene templates: no generated Python code, no shell."""
import json
import math
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from motion_studio import motion_workspace_root
from timeline_bridge import EXTENDED_PRESETS
from engine import probe,duration,ff

TEMPLATES=('process-2d','orbit-3d','network-3d','geometry-3d')
SCRIPT=r'''
from manim import *
import json
from pathlib import Path
from math import sin,cos,pi
data=json.loads(Path(__file__).with_name("scene.json").read_text(encoding="utf-8"))
class Explainer(Scene):
    def construct(self):
        self.camera.background_color="#102235"
        title=Text(data["title"],font_size=34).scale_to_fit_width(min(config.frame_width-1,7)).to_edge(UP)
        nodes=VGroup(*[VGroup(RoundedRectangle(width=2.4,height=.9,corner_radius=.15,color=TEAL),Text(t,font_size=23).scale_to_fit_width(1.9)) for t in data["items"]]).arrange(DOWN,buff=.5)
        nodes.scale_to_fit_height(min(config.frame_height-2.5,4))
        arrows=VGroup(*[Arrow(a.get_bottom(),b.get_top(),buff=.08,color=GOLD) for a,b in zip(nodes,nodes[1:])])
        self.play(FadeIn(title),run_time=.5)
        self.play(LaggedStart(*[FadeIn(n,shift=UP*.2) for n in nodes],lag_ratio=.3),run_time=1)
        if len(arrows): self.play(Create(arrows),run_time=.5)
        else: self.wait(.5)
        self.wait(data["seconds"]-2)
class Spatial(ThreeDScene):
    def construct(self):
        self.camera.background_color="#102235"
        self.set_camera_orientation(phi=65*DEGREES,theta=-45*DEGREES)
        title=Text(data["title"],font_size=30).scale_to_fit_width(min(config.frame_width-1,7)).to_edge(UP)
        label=Text("Conceptual illustration / not to scale",font_size=20).scale_to_fit_width(min(config.frame_width-1,6)).to_edge(DOWN)
        self.add_fixed_in_frame_mobjects(title,label)
        mode=data["template"]
        if mode=="orbit-3d":
            center=Sphere(radius=.65,resolution=(16,24)).set_color(TEAL)
            ring=Circle(radius=1.45,color=GOLD).rotate(PI/3,axis=RIGHT)
            point=Sphere(radius=.18,resolution=(8,12)).set_color(GOLD).move_to(ring.point_from_proportion(0))
            shape=VGroup(center,ring,point)
        elif mode=="network-3d":
            positions=[[-1.3,-.6,0],[1.2,-.6,.5],[0,1.2,0],[0,0,1.5],[0,0,-1]]
            balls=VGroup(*[Sphere(radius=.18,resolution=(8,12)).set_color(TEAL).move_to(p) for p in positions])
            edges=VGroup(*[Line3D(positions[a],positions[b],thickness=.025,color=GOLD) for a,b in [(0,1),(0,2),(1,3),(2,3),(0,4),(3,4)]])
            shape=VGroup(balls,edges)
        else:
            shape=VGroup(Cube(side_length=1.5,fill_opacity=.45,fill_color=TEAL,stroke_color=WHITE).shift(LEFT*.9),Sphere(radius=.65,resolution=(16,24)).set_color(GOLD).shift(RIGHT*.9))
        shape.scale(min(1,config.frame_width/5,config.frame_height/6))
        self.play(FadeIn(shape),run_time=.5)
        self.begin_ambient_camera_rotation(rate=.4)
        if mode=="orbit-3d": self.play(MoveAlongPath(point,ring),run_time=data["seconds"]-.5,rate_func=linear)
        else: self.wait(data["seconds"]-.5)
        self.stop_ambient_camera_rotation()
'''
def executable():
    return shutil.which('manim')

def status():
    return {'installed':bool(executable()),'templates':list(TEMPLATES)}

def render(template,title,items,start,total,seconds,preset,progress=lambda s:None):
    if template not in TEMPLATES or preset not in EXTENDED_PRESETS: raise ValueError('Unsupported Manim template or preset')
    if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in (start,total,seconds)) or not 0<=start or not 3<=seconds<=12 or start+seconds>total+.001: raise ValueError('Invalid scene timing')
    title=' '.join(str(title or '').split())[:80]
    if not title or not isinstance(items,list) or len(items)>4 or any(not isinstance(i,str) for i in items): raise ValueError('Invalid scene text')
    items=[' '.join(i.split())[:60] for i in items if i.strip()]
    if template=='process-2d' and not items: raise ValueError('Enter at least one process step')
    exe=executable()
    if not exe: raise RuntimeError('Manim not installed. Install Manim Community in a separate Python environment and add manim to PATH.')
    root=motion_workspace_root()/('manim-'+uuid.uuid4().hex)
    root.mkdir(parents=True)
    (root/'scene.py').write_text(SCRIPT,encoding='utf-8')
    (root/'scene.json').write_text(json.dumps({'template':template,'title':title,'items':items,'seconds':seconds},ensure_ascii=False),encoding='utf-8')
    w,h=EXTENDED_PRESETS[preset]; scale=min(1,1920/max(w,h)); w=max(2,int(w*scale)//2*2); h=max(2,int(h*scale)//2*2)
    progress('Rendering fixed Manim scene')
    env={k:v for k,v in os.environ.items() if k not in ('PIXABAY_API_KEY','PEXELS_API_KEY','ELEVENLABS_API_KEY')}
    proc=subprocess.run([exe,'render','--media_dir',str(root/'media'),'--resolution',f'{w},{h}','--frame_rate','30','--format','mp4','--disable_caching','-o','explainer',str(root/'scene.py'),'Explainer' if template=='process-2d' else 'Spatial'],cwd=root,env=env,capture_output=True,timeout=600)
    if proc.returncode: raise RuntimeError('Manim render failed: '+proc.stderr.decode('utf-8',errors='replace')[-700:])
    clips=list((root/'media').rglob('explainer.mp4'))
    if len(clips)!=1: raise RuntimeError('Manim did not produce exactly one MP4')
    out=root/'visual.mp4'
    ff(['-i',str(clips[0]),'-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(out)])
    actual=duration(probe(out))
    if actual<seconds-.3: raise RuntimeError('Manim output shorter than requested')
    return {'scenes':[{'output':str(out),'title':title,'start':start,'duration':min(seconds,actual),'kind':'motion','renderer':'manim'}]}
