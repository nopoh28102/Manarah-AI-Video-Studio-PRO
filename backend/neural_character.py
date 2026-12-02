"""Local neural character adapters and Blender turntable production.
Models and compatible runtimes are intentionally not bundled."""
import base64,json,os,re,shutil,struct,subprocess,tempfile,uuid,urllib.request
from pathlib import Path
from engine import tool,ff,probe,duration,run
from production import new_output,finalize
from character_studio import validate_image

def glb_validate(data):
    if len(data)<20 or len(data)>150_000_000:raise ValueError('Invalid GLB size')
    magic,version,length=struct.unpack_from('<4sII',data)
    if magic!=b'glTF' or version!=2 or length!=len(data):raise ValueError('Invalid GLB header')
    n,tag=struct.unpack_from('<I4s',data,12)
    if tag!=b'JSON' or n>len(data)-20:raise ValueError('Invalid GLB JSON chunk')
    doc=json.loads(data[20:20+n])
    if not isinstance(doc,dict) or not doc.get('meshes'):raise ValueError('GLB contains no mesh')
    # Do not permit external buffer/image references in imported generated assets.
    for item in doc.get('buffers',[])+doc.get('images',[]):
        if item.get('uri') and not item['uri'].startswith('data:'):raise ValueError('External resource references not allowed')
    return {'meshes':len(doc['meshes']),'animations':len(doc.get('animations',[]))}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def local_http(port,endpoint,payload=None,limit=150_000_000,timeout=120):
    if type(port) is not int or not 1<=port<=65535:raise ValueError('Invalid port')
    req=urllib.request.Request(f'http://127.0.0.1:{port}'+endpoint,data=json.dumps(payload).encode() if payload is not None else None,headers={'Content-Type':'application/json'})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=timeout) as response:
        data=response.read(limit+1)
        if len(data)>limit:raise ValueError('Response exceeds size limit')
        return data

def generate_mesh(reference,output,texture=False,port=8081,progress=lambda s:None):
    p,_=validate_image(reference);out=Path(output).resolve()
    if out.suffix.lower()!='.glb' or out.exists():raise ValueError('Choose a new GLB output')
    progress('Hunyuan3D: generating mesh on local API')
    data=local_http(port,'/generate',{'image':base64.b64encode(p.read_bytes()).decode(),'texture':bool(texture),'seed':42,'type':'glb'},timeout=1800)
    info=glb_validate(data);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as f:f.write(data)
    return {'output':str(out),**info,'note':'Generated mesh, not automatically rigged'}

def muse_lipsync(reference,audio,folder,executable,output,progress=lambda s:None):
    root=Path(folder).resolve(strict=True);python=Path(executable).resolve(strict=True)
    if not (root/'scripts'/'inference.py').is_file():raise ValueError('Select installed MuseTalk checkout')
    if not python.is_file():raise ValueError('Select Python from configured MuseTalk virtual environment')
    src=Path(reference).resolve(strict=True);sound=Path(audio).resolve(strict=True);out=new_output(output)
    if src.suffix.lower() not in ('.mp4','.mov','.webm','.png','.jpg','.jpeg'):raise ValueError('Unsupported face source')
    if not any(s['codec_type']=='audio' for s in probe(sound)['streams']):raise ValueError('Audio required')
    seconds=duration(probe(sound))
    if not .25<=seconds<=60:raise ValueError('Use a dialogue shot of 0.25–60 seconds')
    # Upstream inference uses shell interpolation internally. Only safe relative
    # staged filenames are sent to it, never raw user source filenames.
    ffmpeg_dir=Path(tool('ffmpeg')).parent
    with tempfile.TemporaryDirectory(prefix='manarah_job_',dir=root) as tmp:
        work=Path(tmp);rel=work.name;face=work/'face.mp4';wav=work/'audio.wav'
        if src.suffix.lower() in ('.png','.jpg','.jpeg'):
            ff(['-loop','1','-i',str(src),'-t',str(seconds),'-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=25','-c:v','libx264','-pix_fmt','yuv420p',str(face)])
        else:ff(['-i',str(src),'-t',str(seconds),'-an','-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2,fps=25','-c:v','libx264','-pix_fmt','yuv420p',str(face)])
        ff(['-i',str(sound),'-vn','-ac','1','-ar','16000',str(wav)])
        config=work/'task.json';config.write_text(json.dumps({'task':{'video_path':rel+'/face.mp4','audio_path':rel+'/audio.wav','result_name':'speech.mp4'}}),encoding='utf-8')
        progress('MuseTalk v1.5: neural lip synchronization')
        run([str(python),'-m','scripts.inference','--inference_config',rel+'/task.json','--result_dir',rel+'/results','--version','v15','--unet_model_path','models/musetalkV15/unet.pth','--unet_config','models/musetalkV15/musetalk.json','--ffmpeg_path',str(ffmpeg_dir)],cwd=root,timeout=3600)
        result=work/'results'/'v15'/'speech.mp4'
        if not result.is_file():raise RuntimeError('MuseTalk did not produce the expected video. Check model and GPU setup.')
        info=probe(result)
        if not any(s['codec_type']=='audio' for s in info['streams']) or abs(duration(info)-seconds)>.5:raise RuntimeError('Lip-sync output duration or audio validation failed')
        return {**finalize(result,out),'engine':'MuseTalk v1.5','note':'Neural output requires visual review; synchronization score not measured'}

BLENDER_SCRIPT=r'''
import bpy,math,sys
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
source,folder=args
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
scene=bpy.context.scene
meshes=[o for o in scene.objects if o.type=="MESH"]
if not meshes:raise RuntimeError("No mesh imported")
pts=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2;radius=max((hi-lo).length/2,.01)
camera_data=bpy.data.cameras.new("Studio camera");camera=bpy.data.objects.new("Studio camera",camera_data);scene.collection.objects.link(camera);scene.camera=camera
camera_data.lens=48;camera_data.clip_end=max(1000,radius*20)
for frame in (1,25,49,73,96):
    angle=(frame-1)/96*math.tau
    camera.location=center+Vector((math.cos(angle)*radius*3.4,math.sin(angle)*radius*3.4,radius*1.0))
    camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.keyframe_insert(data_path="location",frame=frame);camera.keyframe_insert(data_path="rotation_euler",frame=frame)
for name,offset,power,size in [("Key",(3,-4,5),850,4),("Fill",(-4,-2,3),500,5),("Rim",(0,4,5),900,3)]:
    light=bpy.data.lights.new(name,"AREA");light.energy=power*radius*radius;light.shape="DISK";light.size=size*radius
    obj=bpy.data.objects.new(name,light);scene.collection.objects.link(obj);obj.location=center+Vector(offset)*radius;obj.rotation_euler=(center-obj.location).to_track_quat("-Z","Y").to_euler()
scene.world=bpy.data.worlds.new("Studio world");scene.world.color=(.12,.12,.12)
available_engines=[e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
for candidate in ("BLENDER_EEVEE","BLENDER_EEVEE_NEXT","BLENDER_WORKBENCH","CYCLES"):
    if candidate in available_engines:
        scene.render.engine=candidate
        break
if hasattr(scene,"eevee") and hasattr(scene.eevee,"taa_render_samples"):
    scene.eevee.taa_render_samples=16
scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100;scene.render.fps=24
scene.frame_start=1;scene.frame_end=96;scene.render.image_settings.file_format="PNG";scene.render.filepath=folder+"/frame_"
bpy.ops.render.render(animation=True)
'''

def render_mesh(source,output,progress=lambda s:None):
    p=Path(source).resolve(strict=True);glb_validate(p.read_bytes());out=new_output(output)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix='mesh-') as tmp:
        root=Path(tmp);script=root/'render.py';script.write_text(BLENDER_SCRIPT,encoding='utf-8')
        progress('Blender: rendering 3D mesh turntable')
        run([tool('blender'),'-b','-Y','--python-exit-code','1','--python',str(script),'--',str(p),str(root)],timeout=3600)
        if len(list(root.glob('frame_*.png')))!=96:raise RuntimeError('Blender did not produce 96 frames')
        temp=root/'turntable.mp4'
        ff(['-framerate','24','-start_number','1','-i',str(root/'frame_%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p',str(temp)])
        return {**finalize(temp,out),'engine':'Blender mesh turntable'}
