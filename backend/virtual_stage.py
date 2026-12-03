"""Optional real Blender CPU stage: fixed trusted script, declarative scene only."""
import json,math,os,uuid
from pathlib import Path
from engine import tool,run,ff,probe,duration
from production import finalize
from motion_studio import motion_workspace_root
from timeline_bridge import EXTENDED_PRESETS
from adaptive_performance import current
from creative_core import numeric,short

SCRIPT=r'''
import bpy,json,math
from mathutils import Vector
from pathlib import Path
d=json.loads(Path("stage.json").read_text(encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine="CYCLES";s.cycles.device="CPU";s.cycles.samples=4
s.render.threads_mode="FIXED";s.render.threads=d["threads"]
s.render.resolution_x,s.render.resolution_y=d["raster"]
s.render.resolution_percentage=100;s.render.fps=12
s.frame_start=1;s.frame_end=d["frames"]
s.render.image_settings.file_format="PNG";s.render.filepath=str(Path("frames").resolve())+"/frame-"
s.world=bpy.data.worlds.new("Studio World");s.world.color=(.16,.16,.16)
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
palette={"navy":(.045,.12,.20),"teal":(.04,.40,.39),"sand":(.72,.52,.30),"plum":(.35,.08,.18)}
ink=mat("Actor",palette[d["costume"]]);face=mat("Face",(.74,.56,.38));white=mat("Details",(.88,.92,.96))
floor=mat("Stage",palette[d["environment"]]);dark=mat("Eye",(.03,.04,.06))
def cube(name,loc,scale,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;o.data.materials.append(material);return o
def sphere(name,loc,scale,material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,location=loc)
    o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(material);return o
cube("Floor",(0,0,-.13),(12,12,.25),floor)
cube("Backdrop",(0,3,2),(12,.2,4),floor)
cube("Platform",(0,0,.1),(2.7,1.8,.2),white)
cube("Torso",(0,0,1.12),(.66,.38,.8),ink)
sphere("Head",(0,0,1.87),(.32,.29,.36),face)
for x in (-.12,.12):sphere("Eye",(x,-.26,1.92),(.045,.025,.045),dark)
for x in (-.19,.19):
    cube("Leg",(x,0,.49),(.22,.26,.56),ink)
    cube("Foot",(x,-.08,.24),(.27,.42,.18),dark)
arms=[]
for side in (-1,1):
    bpy.ops.object.empty_add(type="PLAIN_AXES",location=(side*.38,0,1.42))
    pivot=bpy.context.object;pivot.name="Arm pivot"
    o=cube("Arm",(0,0,-.31),(.20,.23,.62),ink);o.parent=pivot;o.location=(0,0,-.31)
    hand=sphere("Hand",(0,0,-.65),(.11,.11,.13),face);hand.parent=pivot;hand.location=(0,0,-.65)
    pivot.rotation_euler.y=-side*.23;arms.append(pivot)
    for frame,u in [(1,0),(max(2,d["frames"]//2),1),(d["frames"],0)]:
        pivot.rotation_euler.y=-side*(.23+u*(.95 if d["gesture"]=="explain" else .15));pivot.keyframe_insert("rotation_euler",frame=frame)
def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
def light(name,loc,energy,size,color):
    data=bpy.data.lights.new(name,"AREA");data.energy=energy;data.shape="DISK";data.size=size;data.color=color
    o=bpy.data.objects.new(name,data);s.collection.objects.link(o);o.location=loc;aim(o,(0,0,1))
warm=(1,.79,.58) if d["lighting"]=="warm" else (.9,.95,1)
light("Key",(-3,-4,5),550,4,warm);light("Fill",(3,-2,3),300,3,(.75,.85,1));light("Rim",(0,2,4),450,2,(1,.9,.75))
bpy.ops.object.camera_add();camera=bpy.context.object;s.camera=camera;camera.data.lens=40
dist={"wide":7.5,"medium":5.3,"close":3.7}[d["shot"]]
target=(0,0,1.05 if d["shot"]!="close" else 1.55)
for frame,u in [(1,0),(d["frames"],1)]:
    angle=(-.27+.54*u) if d["camera"]=="orbit" else .12
    radius=dist*(1-.16*u) if d["camera"]=="dolly" else dist
    camera.location=(math.sin(angle)*radius,-math.cos(angle)*radius,target[2]+.9)
    aim(camera,target);camera.keyframe_insert("location",frame=frame);camera.keyframe_insert("rotation_euler",frame=frame)
bpy.ops.wm.save_as_mainfile(filepath=str(Path("editable.blend").resolve()))
bpy.ops.render.render(animation=True)
'''

def validate(scene):
    if not isinstance(scene,dict) or set(scene)-{'preset','duration','shot','camera','lighting','environment','costume','gesture','title'}:raise ValueError('Invalid virtual stage fields')
    p=scene.get('preset','draft')
    if p not in EXTENDED_PRESETS:raise ValueError('Unknown stage aspect')
    d=numeric(scene.get('duration'),2,8)
    out={'preset':p,'duration':d,'title':short(scene.get('title','Virtual stage'),80)}
    for key,choices in [('shot',('wide','medium','close')),('camera',('static','orbit','dolly')),('lighting',('neutral','warm')),('environment',('navy','teal','sand','plum')),('costume',('teal','navy','sand','plum')),('gesture',('explain','idle'))]:
        v=scene.get(key,choices[0])
        if v not in choices:raise ValueError('Unsupported stage '+key)
        out[key]=v
    return out

def render(scene,progress=lambda s:None,hold_to=None):
    d=validate(scene);w,h=EXTENDED_PRESETS[d['preset']]
    target=d['duration'] if hold_to is None else numeric(hold_to,d['duration'],20)
    # Deliberately low-res 12 fps source to make CPU rendering practical.
    ratio=min(1,480/max(w,h));rw=max(2,int(w*ratio)//2*2);rh=max(2,int(h*ratio)//2*2)
    root=motion_workspace_root()/('virtual-stage-'+uuid.uuid4().hex);root.mkdir(parents=True)
    (root/'frames').mkdir()
    config={**d,'raster':[rw,rh],'frames':math.ceil(d['duration']*12),'threads':min(2,current()['cpuThreads'])}
    (root/'stage.json').write_text(json.dumps(config),encoding='utf-8')
    (root/'stage.py').write_text(SCRIPT,encoding='utf-8')
    progress('Blender CPU: render articulated stage, camera and lighting')
    run([tool('blender'),'-b','-t',str(config['threads']),'-Y','--python-exit-code','1','--python',str(root/'stage.py')],cwd=root,timeout=1200)
    frames=sorted((root/'frames').glob('frame-*.png'))
    if len(frames)!=config['frames'] or not (root/'editable.blend').is_file():raise RuntimeError('Incomplete stage render')
    tmp=root/'candidate.mp4';out=root/'stage.mp4'
    tail=max(0,target-d['duration'])
    filters=f'scale={w}:{h},fps=30,format=yuv420p'+(f',tpad=stop_mode=clone:stop_duration={tail+.1:.4f}' if tail>.001 else '')
    ff(['-framerate','12','-i',str(root/'frames'/'frame-%04d.png'),'-vf',filters,'-t',str(target),'-an','-c:v','libx264',str(tmp)])
    r=finalize(tmp,out);tmp.unlink()
    if abs(r['duration']-target)>.12:raise RuntimeError('Stage duration mismatch')
    # Keep editable scene and media, remove transient raw frames after success.
    import shutil
    shutil.rmtree(root/'frames')
    return {**r,'renderer':'virtual-stage-blender-cpu','engineMetadata':{'engine':'virtual-stage','projectPath':str(root),'templateId':'virtual-stage-v1','version':1,'editableProps':{'scene':d,'blend':str(root/'editable.blend')}},'sourceRaster':[rw,rh],'sourceFps':12,'animatedSeconds':d['duration'],'heldSeconds':tail,'reviewRequired':True}
