"""A consistent editable visual language with deliberately bounded scene layouts."""
import copy
from motion_compiler import validate
STYLES={
 'editorial':{'background':'#F4F0E8','surface':'#E1DAD0','ink':'#202C3B','accent':'#8B2943'},
 'cinematic':{'background':'#13202C','surface':'#253748','ink':'#F4F5F6','accent':'#E6B86D'},
 'clinical':{'background':'#EAF3F2','surface':'#CEE2E0','ink':'#163C42','accent':'#146B72'}}
def style_for(name):
    if name not in STYLES:raise ValueError('Unknown art direction')
    return STYLES[name]
def apply_plan(plan,style):
    style_for(style)
    p=copy.deepcopy(plan)
    if p.get('mode') not in ('idea','raw'):raise ValueError('Invalid production plan')
    changed=0
    for s in p.get('scenes',[]):
        if not s.get('selected',True) or s.get('route','auto') not in ('auto','original-motion') or s.get('originalScene'):continue
        s.update(route='original-motion',artStyle=style)
        changed+=1
    return {**p,'artDirection':{'style':style,'palette':style_for(style),'scenes':changed,'note':'Existing custom, stock and external scenes remain unchanged.'}}

def styled_scene(title,items,preset,seconds,style,template):
    c=style_for(style)
    title=str(title)[:80];items=[str(x)[:80] for x in items[:3] if str(x).strip()]
    if not title.strip():raise ValueError('Scene title required')
    def frames(x,y,delay):
        return [{'t':delay,'x':x,'y':y+.035,'scale':.97,'opacity':0},
                {'t':delay+.35,'x':x,'y':y,'scale':1,'opacity':1},
                {'t':seconds,'x':x,'y':y,'scale':1,'opacity':1}]
    elements=[]
    def shape(kind,x,y,w,h,color,delay):
        elements.append({'kind':kind,'width':w,'height':h,'color':color,'keyframes':frames(x,y,delay)})
    def text(t,x,y,size,delay,max_width=.78):
        # Conservative width budget, particularly for tall portrait compositions.
        # Actual Arabic shaping is delegated to libass; this is not a text measurement engine.
        aspect={'portrait':.5625,'square':1}.get(preset,1.7778)
        size=max(.015,min(size,max_width*max(1,aspect)/(max(1,len(t))*.72)))
        elements.append({'kind':'text','text':t,'fontSize':size,'color':c['ink'],'keyframes':frames(x,y,delay)})
    shape('rect',.5,.12,.17,.012,c['accent'],0)
    if not items:
        shape('circle',.5,.68,.12,.12,c['accent'],.18)
        text(title,.5,.39,.10,.12)
        shape('rect',.5,.78,.32,.008,c['surface'],.25)
    else:
        text(title,.5,.25,.075,.10)
        process=template in ('scientific-diagram','infographic-steps','aba-visual-schedule')
        for i,item in enumerate(items):
            y=.45+i*.145;delay=.25+i*.17
            shape('rect',.5,y,.84,.11,c['surface'],delay)
            shape('circle' if process else 'rect',.115,y,.025,.025 if process else .06,c['accent'],delay)
            text(item,.53,y,.049,delay+.06,.70)
    return validate({'version':1,'name':title,'preset':preset,'duration':seconds,'background':c['background'],'elements':elements})

def recolor(design,style):
    c=style_for(style);s=validate(design);s['background']=c['background']
    for i,e in enumerate(s['elements']):
        e['color']=c['ink'] if e['kind']=='text' else (c['accent'] if e['kind'] in ('circle','line') or e['height']<=.025 else c['surface'])
    return validate(s)
