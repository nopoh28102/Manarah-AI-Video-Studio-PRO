import React, { useEffect, useState } from 'react';
import CreativeWorkspace from './CreativeWorkspace';
import ConversationalStudio from './ConversationalStudio';
import OriginalMotionWorkspace from './OriginalMotionWorkspace';
import {
  Sparkles, Wand2, Play, Cpu, Sliders, ShieldCheck, Palette, Volume2,
  UserCircle2, Captions, Scissors, HardDrive, RefreshCw, CheckCircle2, AlertTriangle,
} from 'lucide-react';
import type { Asset, Clip, ColorGrade, Lang, Layer, ProjectV2, WorkspaceMode } from '../types/studio';
import { totalTimelineDuration } from '../core/nle.mjs';

interface WorkspacePanelsProps {
  lang: Lang;
  mode: WorkspaceMode;
  project: ProjectV2;
  assets: Record<string, Asset>;
  selectedClip: number;
  selectedLayer: number;
  busy: boolean;
  report: any;
  onPatchProject: (p: Partial<ProjectV2>) => void;
  onUpdateClip: (index: number, patch: Partial<Clip>) => void;
  onUpdateLayer: (index: number, patch: Partial<Layer>) => void;
  onDeleteLayer: (index: number) => void;
  onRunJob: <T = any>(op: string, data: any, onDone?: (r: T) => void) => Promise<T | undefined>;
  onIngestRendered: (r: any, label?: string) => void;
  onDirectorResult: (r: any) => void;
  onProductionRecover: (r:any)=>Promise<void>;
  onCreativeApply: (project: ProjectV2, asset?: Asset) => void;
  onCreativeSeek: (time: number) => void;
  onOriginalMotion: (r:any,start:number,replaceId?:string)=>void;
  onIngestAudio: (r: any) => void;
  onIngestVisuals: (r: any, fullFrame: boolean) => void;
  onSetMotionHtml: (html: string) => void;
  onLoadProject: (p: ProjectV2, name?: string) => void;
  onMessage: (s: string) => void;
  activeMotionFolder: string;
  onActiveMotionFolderChange: (f: string) => void;
}

export default function WorkspacePanels(p: WorkspacePanelsProps) {
  const api = (window as any).studio;
  const clip = p.project.clips[p.selectedClip];
  const layer = p.project.layers[p.selectedLayer];
  const total = totalTimelineDuration(p.project.clips);

  const [mattePython,setMattePython]=useState('');
  const [matteModel,setMatteModel]=useState('');
  const [matteColor,setMatteColor]=useState('#102235');
  const [matteResult,setMatteResult]=useState<any>(null);
  const [matteKey,setMatteKey]=useState('');
  const [trackRoi,setTrackRoi]=useState({x:.25,y:.25,width:.25,height:.25});
  const [trackResult,setTrackResult]=useState<any>(null);
  const [trackFingerprint,setTrackFingerprint]=useState('');
  const [directorMode,setDirectorMode] = useState('raw');
  const [directorBrief,setDirectorBrief] = useState('');
  const [performanceMode,setPerformanceMode]=useState('auto');
  const [performanceReport,setPerformanceReport]=useState<any>(null);
  const [stagePreview,setStagePreview]=useState<any>(null);
  const [directorEncoder,setDirectorEncoder]=useState('libx264');
  const [directorProvider,setDirectorProvider] = useState('local-deterministic');
  const [directorPlan,setDirectorPlan] = useState<any>(null);
  const [directorKey,setDirectorKey] = useState('');
  const [directorTrim,setDirectorTrim] = useState(false);
  const [directorSTT,setDirectorSTT] = useState(false);
  const [directorTherapy,setDirectorTherapy] = useState(true);
  const [soundMode,setSoundMode] = useState('local');
  const [soundReference,setSoundReference] = useState('');
  const [soundPrompt,setSoundPrompt] = useState('');
  const [soundBudget,setSoundBudget] = useState(6);
  const [soundMusicVolume,setSoundMusicVolume] = useState(.10);
  const [soundSfxVolume,setSoundSfxVolume] = useState(.16);
  const [soundApproved,setSoundApproved] = useState(false);
  const [directorMusic,setDirectorMusic] = useState(false);
  const [directorSfx,setDirectorSfx] = useState(false);
  const [directorFull,setDirectorFull] = useState(false);
  const [directorScience,setDirectorScience] = useState(false);
  const [directorVoice,setDirectorVoice] = useState('');
  const [artStyle,setArtStyle]=useState('editorial');
  const [autoDesign,setAutoDesign]=useState(false);
  const [designBudget,setDesignBudget]=useState(3);
  const [doctor,setDoctor]=useState<Record<string,any>>({});
  const [designCache,setDesignCache]=useState<any>(null);
  const [pipelineCheck,setPipelineCheck]=useState<any>(null);
  const [pipelineCheckKey,setPipelineCheckKey]=useState('');
  const [directorApproved,setDirectorApproved] = useState(false);
  const [approvedPipelineKey,setApprovedPipelineKey]=useState('');
  const [directorCamera,setDirectorCamera] = useState('');
  const [directorReference,setDirectorReference] = useState('');
  const [directorSearch,setDirectorSearch] = useState<Record<number,string>>({});
  const [directorCandidates,setDirectorCandidates] = useState<Record<number,any>>({});
  const [qualityMode,setQualityMode]=useState('off');
  const [qualityScenes,setQualityScenes]=useState(2);
  const [qualityCalls,setQualityCalls]=useState(8);
  const [directorCreative,setDirectorCreative] = useState('');
  const [directorCharacter,setDirectorCharacter] = useState<any>({});
  const [directorVision,setDirectorVision] = useState('');
  const [directorResult,setDirectorResult] = useState<any>(null);
  const [productionRuns,setProductionRuns] = useState<any[]>([]);
  const [stockProvider,setStockProvider] = useState('commons');
  const [stockKind,setStockKind] = useState('video');
  const [stockSearched,setStockSearched] = useState('');
  const [stockStatus,setStockStatus] = useState<any>(null);
  const [manimReady,setManimReady] = useState<any>(null);
  const [manimTemplate,setManimTemplate] = useState('process-2d');
  const [manimTitle,setManimTitle] = useState('');
  const [manimItems,setManimItems] = useState('');
  const [manimSeconds,setManimSeconds] = useState(5);
  const [scienceClaim,setScienceClaim] = useState('');
  const [scienceQuery,setScienceQuery] = useState('');
  const [scienceProvider,setScienceProvider] = useState('local-deterministic');
  const [batchReview,setBatchReview] = useState<any>(null);
  const [scienceResult,setScienceResult] = useState<any>(null);
  const [stockQuery,setStockQuery] = useState('');
  const [stockRows,setStockRows] = useState<any[]>([]);
  const [stockTime,setStockTime] = useState(0);
  const [stockChecked,setStockChecked] = useState(false);
  const [visualPlan, setVisualPlan] = useState<any[]>([]);
  const [visualSrt, setVisualSrt] = useState('');
  const [visualDensity, setVisualDensity] = useState(3);
  const [visualProvider, setVisualProvider] = useState('local-deterministic');
  const [visualFull, setVisualFull] = useState(false);
  const [visualProjectKey, setVisualProjectKey] = useState('');
  const projectKey = JSON.stringify([p.project.clips, p.project.preset]);
  const visualAr = p.lang === 'ar';
  const tr = (ar: string, en: string) => visualAr ? ar : en;

  // Local studio state
  const [templates, setTemplates] = useState<any[]>([]);
  const [selectedTpl, setSelectedTpl] = useState('educational-explainer');
  const [hfTitle, setHfTitle] = useState('تطوّر اللغة لدى الأطفال');
  const [hfSub, setHfSub] = useState('ثلاث خطوات عملية للأخصائيين وأولياء الأمور');
  const [hfItems, setHfItems] = useState('التواصل البصري\nالكلمات الأولى\nبناء الجمل اليومية');
  const [hfBadge, setHfBadge] = useState('منارة للتعليم');
  const [hfPrimary, setHfPrimary] = useState('#2EC4B6');
  const [hfAccent, setHfAccent] = useState('#F4A261');
  const [hfBg, setHfBg] = useState('#0E1B2A');
  const [hfDuration, setHfDuration] = useState(6);
  const [hfBrief, setHfBrief] = useState('');
  const [hfProjects, setHfProjects] = useState<any[]>([]);
  const [hfCode, setHfCode] = useState('');

  // Remotion state
  const [remotionInfo, setRemotionInfo] = useState<any>(null);
  const [remEntry, setRemEntry] = useState('src/index.tsx');
  const [remComp, setRemComp] = useState('Main');
  const [remProps, setRemProps] = useState('{}');

  // AI Orchestrator & 12 Agents & One-Prompt
  const [providerCaps, setProviderCaps] = useState<any>(null);
  const [aiProvider, setAiProvider] = useState('local-deterministic');
  const aiModel = '';
  const [localOnly, setLocalOnly] = useState(false);
  const [therapySafe, setTherapySafe] = useState(true);
  const [brief, setBrief] = useState('أنشئ فيديو تعليمياً احترافياً عن مهارات التواصل والنطق لدى الأطفال مع رسوم توضيحية وموشن جرافيك هادئ مناسب لمنصة منارة.');
  const [agentSession, setAgentSession] = useState<any>(null);
  const [blueprintJson, setBlueprintJson] = useState('');
  const [styleProfiles, setStyleProfiles] = useState<any[]>([]);
  const [brandKits, setBrandKits] = useState<any[]>([]);

  // Audio & Voice
  const [voiceQuery,setVoiceQuery] = useState('');
  const [voiceLibrary,setVoiceLibrary] = useState<any[]>([]);
  const [voiceDesc,setVoiceDesc] = useState('');
  const [voicePreviewText,setVoicePreviewText] = useState('');
  const [voiceDesign,setVoiceDesign] = useState<any>(null);
  const [voiceName,setVoiceName] = useState('');
  const [voiceId, setVoiceId] = useState('');
  const [voiceText, setVoiceText] = useState('');
  const [voiceSecret, setVoiceSecret] = useState('');
  const [keyStatus, setKeyStatus] = useState<any>(null);

  // Character Studio PRO
  const [charProfile, setCharProfile] = useState({
    name: 'نور — شخصية منارة',
    identity: 'مرشدة تعليمية عربية ودودة للأطفال',
    reference: '',
    expression: '',
    voiceProfile: '',
    clothing: 'سترة فيروزية هادئة',
    proportions: 'stylized-educational',
    description: '',
  });
  const [charAudio, setCharAudio] = useState('');
  const [charList, setCharList] = useState<any[]>([]);
  const [charPrompt, setCharPrompt] = useState('');
  const [meshAsset, setMeshAsset] = useState<Asset | null>(null);

  // Captions & Shorts & Viral Reels Pro
  const [captionRows, setCaptionRows] = useState<{ start: number; end: number; text: string }[]>([]);
  const [shortSrc, setShortSrc] = useState<Asset | null>(null);
  const [shortSrt, setShortSrt] = useState<Asset | null>(null);
  const [shortRows, setShortRows] = useState<any[]>([]);
  const [shortPreset, setShortPreset] = useState<'portrait' | 'square' | 'social_4_5'>('portrait');
  const [shortFocus, setShortFocus] = useState(0.5);
  const [viralTpl, setViralTpl] = useState('reels-hook-punch');
  const [viralTitle, setViralTitle] = useState('٣ أخطاء تؤخّر نطق طفلك دون أن تشعر');
  const [viralSub, setViralSub] = useState('شاهد النهاية لتعرف الحل العملي خلال ثوانٍ');
  const [viralBadge, setViralBadge] = useState('انتبه لهذه المعلومة!');
  const [viralMetric, setViralMetric] = useState('89%');
  const [viralCapStyle, setViralCapStyle] = useState<'hormozi-gold' | 'manarah-teal' | 'neon-cyber' | 'minimal-edu'>('hormozi-gold');
  const [viralMusicBed, setViralMusicBed] = useState<string>('99s_loop_hiphop');
  const [viralAutoSfx, setViralAutoSfx] = useState(true);
  const [viralGrain, setViralGrain] = useState(true);
  const [sfxList, setSfxList] = useState<any[]>([]);
  const [sfxBrowse, setSfxBrowse] = useState<any>(null);
  const [sfxQuery, setSfxQuery] = useState('');
  const [sfxCat, setSfxCat] = useState('all');
  const [sfxPack, setSfxPack] = useState('all');
  const [playingSfxUrl, setPlayingSfxUrl] = useState('');
  const [sfxPlayer] = useState<HTMLAudioElement>(() => new Audio());

  // Opus Motion Library (617 Motions · 148 Styles · 97 Transitions · 33 Recipes)
  const [opusData, setOpusData] = useState<any>(null);
  const [opusQuery, setOpusQuery] = useState('');
  const [opusCat, setOpusCat] = useState('all');
  const [opusSelected, setOpusSelected] = useState('stamp-slam');
  const [opusStyle, setOpusStyle] = useState('');
  const [opusFormat, setOpusFormat] = useState<'portrait' | 'landscape' | 'square'>('portrait');
  const [opusFrames, setOpusFrames] = useState(120);
  const [opusPropsJson, setOpusPropsJson] = useState('{"lines":["MANARAH PRO","STUDIO 2026"],"keyword":"REELS"}');
  const [opusRecipe, setOpusRecipe] = useState('hero-aurora-night');

  // Render & Engines
  const [encoder, setEncoder] = useState('libx264');
  const [qualityPlatform, setQualityPlatform] = useState<'youtube' | 'broadcast' | 'reels' | 'therapy'>('youtube');
  const [hwProfile, setHwProfile] = useState<any>(null);
  const [engineMgr, setEngineMgr] = useState<any>(null);
  const [mcpName, setMcpName] = useState('');
  const [mcpArgs, setMcpArgs] = useState('{}');

  // Auto-load lightweight catalog when entering Motion / Engines / AI
  useEffect(() => {
    if (p.mode === 'motion' && !templates.length && !p.busy) {
      void p.onRunJob('motion_templates', {}, (rows) => setTemplates(rows || []));
    }
    if (p.mode === 'ai' && !providerCaps && !p.busy) {
      void p.onRunJob('provider_caps', {}, (caps) => setProviderCaps(caps));
    }
    if (p.mode === 'engines' && !engineMgr && !p.busy) {
      void p.onRunJob('engine_manager', {}, (m) => setEngineMgr(m));
    }
  }, [p.mode]);

  // Load HyperFrames project when activeMotionFolder changes externally (e.g. "Edit" chip on timeline)
  useEffect(() => {
    if (!p.activeMotionFolder || p.busy) return;
    void p.onRunJob('hf_load', { folder: p.activeMotionFolder }, (loaded: any) => {
      if (!loaded?.meta) return;
      const pr = loaded.meta.props || {};
      setSelectedTpl(loaded.meta.templateId || 'educational-explainer');
      setHfTitle(pr.title || '');
      setHfSub(pr.subtitle || '');
      setHfBadge(pr.badge || '');
      setHfItems(Array.isArray(pr.items) ? pr.items.join('\n') : '');
      if (pr.primaryColor) setHfPrimary(pr.primaryColor);
      if (pr.accentColor) setHfAccent(pr.accentColor);
      if (pr.bgColor) setHfBg(pr.bgColor);
      if (loaded.meta.duration) setHfDuration(loaded.meta.duration);
      setHfCode(loaded.html || '');
      p.onSetMotionHtml(loaded.html || '');
    });
  }, [p.activeMotionFolder]);

  async function pickOne(kind: string): Promise<Asset | undefined> {
    const res = await api.pick(kind);
    return res?.[0];
  }

  function applyColorPreset(preset: 'clean' | 'warm' | 'cinema' | 'clinical' | 'reset') {
    const presets: Record<string, ColorGrade> = {
      clean: { ...p.project.colorGrade, enabled: true, brightness: 0.02, contrast: 1.06, saturation: 1.06, gamma: 1.0, temperature: 0.02, tint: 0, vignette: 0.08 },
      warm: { ...p.project.colorGrade, enabled: true, brightness: 0.02, contrast: 1.05, saturation: 1.1, gamma: 1.02, temperature: 0.14, tint: -0.02, vignette: 0.12 },
      cinema: { ...p.project.colorGrade, enabled: true, brightness: -0.02, contrast: 1.16, saturation: 1.12, gamma: 0.96, temperature: 0.08, tint: 0.03, vignette: 0.28 },
      clinical: { ...p.project.colorGrade, enabled: true, brightness: 0.03, contrast: 1.03, saturation: 0.96, gamma: 1.02, temperature: -0.04, tint: 0, vignette: 0 },
      reset: { ...p.project.colorGrade, enabled: false, brightness: 0, contrast: 1, saturation: 1, gamma: 1, temperature: 0, tint: 0, vignette: 0, lutPath: '' },
    };
    p.onPatchProject({ colorGrade: presets[preset], grade: preset !== 'reset' });
  }

  function selectTemplate(id: string) {
    setSelectedTpl(id);
    const tpl = templates.find((x) => x.id === id);
    if (!tpl?.defaults) return;
    setHfTitle(tpl.defaults.title || '');
    setHfSub(tpl.defaults.subtitle || '');
    setHfBadge(tpl.defaults.badge || '');
    setHfItems((tpl.defaults.items || []).join('\n'));
    setHfBg(tpl.defaults.bgColor || '#0E1B2A');
    setHfPrimary(tpl.defaults.primaryColor || '#2EC4B6');
    setHfAccent(tpl.defaults.accentColor || '#F4A261');
    setHfDuration(tpl.duration || 6);
  }

  async function createOrUpdateHyperFrames() {
    const props = {
      title: hfTitle,
      subtitle: hfSub,
      badge: hfBadge,
      items: hfItems.split('\n').map((s) => s.trim()).filter(Boolean),
      bgColor: hfBg,
      primaryColor: hfPrimary,
      accentColor: hfAccent,
      textColor: '#F4F7FB',
      rtl: p.lang === 'ar',
    };
    if (p.activeMotionFolder) {
      await p.onRunJob('hf_update', { folder: p.activeMotionFolder, props, duration: hfDuration, preset: p.project.preset }, (r: any) => {
        setHfCode(r.html);
        p.onSetMotionHtml(r.html);
        p.onMessage(`Updated HyperFrames scene v${r.meta.version}`);
      });
    } else {
      await p.onRunJob('hf_create', { name: hfTitle || 'Manarah Motion', templateId: selectedTpl, props, duration: hfDuration, preset: p.project.preset }, (r: any) => {
        p.onActiveMotionFolderChange(r.folder);
        setHfCode(r.html);
        p.onSetMotionHtml(r.html);
        p.onMessage('Created HyperFrames project — live preview active');
      });
    }
  }

  async function renderHyperFramesToTimeline() {
    let folder = p.activeMotionFolder;
    if (!folder) {
      const props = {
        title: hfTitle,
        subtitle: hfSub,
        badge: hfBadge,
        items: hfItems.split('\n').map((s) => s.trim()).filter(Boolean),
        bgColor: hfBg,
        primaryColor: hfPrimary,
        accentColor: hfAccent,
        textColor: '#F4F7FB',
        rtl: p.lang === 'ar',
      };
      const created: any = await p.onRunJob('hf_create', { name: hfTitle || 'Motion', templateId: selectedTpl, props, duration: hfDuration, preset: p.project.preset });
      if (!created) return;
      folder = created.folder;
      p.onActiveMotionFolderChange(folder);
      p.onSetMotionHtml(created.html);
    }
    const output = await api.output('mp4');
    if (!output) return;
    await p.onRunJob('hf_render', { folder, output }, (r: any) => {
      p.onIngestRendered(r, hfTitle || 'HyperFrames Motion');
      p.onMessage(`Rendered HyperFrames MP4 (${r.renderer}) and linked to timeline`);
    });
  }

  return (
    <div className="pro-panel inspector-panel">
      <div className="panel-head">
        <span>{p.mode.toUpperCase()} STUDIO</span>
        <span className="pill">{p.project.preset}</span>
      </div>

      <div className="inspector-scroll">
        {(p.mode==='ai'||p.mode==='motion')&&<ConversationalStudio key={p.mode+':'+p.project.id} mode={p.mode} project={p.project} layer={layer} clip={clip} lang={p.lang} busy={p.busy} onRunJob={p.onRunJob} onDirectorResult={p.onDirectorResult} onApply={p.onCreativeApply} onInsert={p.onOriginalMotion}/>}
        <AdvancedInspector enabled={p.mode==='ai'||p.mode==='motion'} label={tr('الأدوات الاحترافية والإعدادات المتقدمة','Professional tools and advanced settings')}>
        {(p.mode==='ai'||p.mode==='motion') && <OriginalMotionWorkspace project={p.project} lang={p.lang} busy={p.busy} layer={layer} onRunJob={p.onRunJob} onInsert={p.onOriginalMotion}/>}
        {p.mode==='ai' && <CreativeWorkspace project={p.project} lang={p.lang} busy={p.busy} onRunJob={p.onRunJob} onApply={p.onCreativeApply} onSeek={p.onCreativeSeek}/> }
        {p.mode==='ai'&&clip&&<div className="card-section">
          <div className="sec-title">{tr('عزل عصبي اختياري خفيف','Optional lightweight neural foreground')}</div>
          <small>{tr('U²-Net صغير، CPU، حتى 5 ثوانٍ. اختر Python مثبتاً عليه onnxruntime وnumpy وpillow والنموذج الرسمي u2netp.onnx. لا تنزيل تلقائي.','Small U2NETP CPU model, up to 5 seconds. Choose Python with onnxruntime, numpy, pillow and official u2netp.onnx. No automatic download.')}</small>
          <button disabled={p.busy} onClick={async()=>{const a=await pickOne('exe');if(a){setMattePython(a.path);setMatteResult(null);}}}>{mattePython||'Select Python executable'}</button>
          <button disabled={p.busy} onClick={async()=>{const a=await pickOne('onnx');if(a){setMatteModel(a.path);setMatteResult(null);}}}>{matteModel||'Select U2NETP ONNX'}</button>
          <label>Background<input type="color" value={matteColor} onChange={e=>{setMatteColor(e.target.value);setMatteResult(null);}}/></label>
          <button disabled={p.busy||!mattePython||!matteModel||clip.end-clip.start>5||clip.end-clip.start<.5||!!clip.reverse||!!clip.freezeFrame||(clip.speed??1)!==1||p.project.clips.some(c=>c.transitionIn&&c.transitionIn.type!=='none')} onClick={()=>{setMatteResult(null);const key=JSON.stringify(p.project);void p.onRunJob('light_matte',{source:clip.path,start:clip.start,end:clip.end,executable:mattePython,modelPath:matteModel,background:matteColor},(r:any)=>{setMatteResult(r);setMatteKey(key+'|'+clip.id);});}}>{tr('عزل المقدمة','Isolate foreground')}</button>
          {matteResult?.media&&<><video controls preload="metadata" src={matteResult.media.url} style={{width:'100%'}}/>{matteResult.matteMedia&&<video controls preload="metadata" src={matteResult.matteMedia.url} style={{width:'100%'}}/>}<small>8 FPS neural samples; inspect edge quality and flicker.</small><button disabled={p.busy||matteKey!==JSON.stringify(p.project)+'|'+clip.id||p.project.tracks.some(t=>t.id==='trk-motion-1'&&t.locked)} onClick={()=>{const start=p.project.clips.slice(0,p.selectedClip).reduce((n,c)=>n+(c.end-c.start)/(c.speed??1)+(c.freezeFrame??0),0);p.onIngestVisuals({scenes:[{...matteResult,start,duration:Math.min(matteResult.duration,clip.end-clip.start),kind:'overlay',title:'Neural foreground'}]},true);setMatteResult(null);}}>{tr('إدراج العزل كطبقة','Insert foreground overlay')}</button></>}
        </div>}
        {p.mode==='ai'&&clip&&layer&&<div className="card-section">
          <div className="sec-title">{tr('تتبع عنصر خفيف — بدون نموذج ضخم','Lightweight object tracking — no model')}</div>
          <small>{tr('حدد مستطيلاً من أول إطار بإحداثيات نسبية 0–1. اختر فيديو بسيطاً مطابق الأبعاد وطبقة مرئية بنفس مدة اللقطة.','Select a first-frame normalized source rectangle (0–1). Use a simple matching-aspect clip and visual layer aligned with the clip.')}</small>
          {(['x','y','width','height'] as const).map(k=><label key={k}>{k}<input type="number" min={0} max={1} step={.01} value={trackRoi[k]} disabled={p.busy} onChange={e=>{setTrackRoi(v=>({...v,[k]:Number(e.target.value)}));setTrackResult(null);}}/></label>)}
          <button disabled={p.busy||!layer.path||!['image','overlay','motion','character'].includes(layer.kind)||!!clip.reverse||!!clip.freezeFrame||!!clip.cameraTrack||!!clip.crop||(clip.speed??1)!==1||p.project.clips.some(c=>c.transitionIn&&c.transitionIn.type!=='none')||!!layer.locked||p.project.tracks.some(t=>t.id===layer.trackId&&t.locked)||Math.abs(layer.duration-(clip.end-clip.start))>.05||Math.abs(layer.start-p.project.clips.slice(0,p.selectedClip).reduce((n,c)=>n+(c.end-c.start)/(c.speed??1)+(c.freezeFrame??0),0))>.05} onClick={()=>{const key=JSON.stringify([clip,layer,trackRoi,p.project.preset]);setTrackResult(null);void p.onRunJob('light_track',{source:clip.path,start:clip.start,end:clip.end,roi:trackRoi},(r:any)=>{setTrackResult(r);setTrackFingerprint(key);});}}>{tr('تحليل المسار','Track selected rectangle')}</button>
          {trackResult&&<><small>{trackResult.points.length} samples · {tr('راجع النتيجة بصرياً','Review visually')}</small><button disabled={p.busy||trackFingerprint!==JSON.stringify([clip,layer,trackRoi,p.project.preset])} onClick={()=>{if(confirm('Apply tracked x/y keyframes to selected overlay?')){p.onUpdateLayer(p.selectedLayer,{keyframes:[...(layer.keyframes||[]).filter(k=>k.property!=='x'&&k.property!=='y'),...trackResult.keyframes]});setTrackResult(null);}}}>{tr('تطبيق مفاتيح الحركة','Apply tracking keyframes')}</button></>}
        </div>}
        {p.mode==='ai' && <div className="card-section">
          <div className="sec-title"><Sparkles size={15}/> {tr('المخرج التنفيذي الذكي','AI Executive Director')}</div>
          <p>{tr('خطة واحدة قابلة للمراجعة ثم تنفيذ ورندر المشروع.','One reviewable plan, then execute and render the editable project.')}</p>
          <select value={directorMode} disabled={p.busy} onChange={e=>{setDirectorMode(e.target.value);if(e.target.value==='raw'&&directorProvider==='collaborative-specialists')setDirectorProvider('collaborative');setDirectorPlan(null);setDirectorApproved(false);}}><option value="raw">{tr('مونتاج الفيديو الحالي','Edit current video')}</option><option value="idea">{tr('إنتاج من السيناريو أو الفكرة','Produce from script or idea')}</option></select>
          <textarea value={directorBrief} maxLength={8000} placeholder={tr('الهدف الإخراجي أو السيناريو؛ في الوضع المحلي كل فقرة مشهد','Creative brief or script; offline mode uses one scene per paragraph')} disabled={p.busy} onChange={e=>{setDirectorBrief(e.target.value);setDirectorPlan(null);setDirectorApproved(false);}}/>
          <select value={directorProvider} disabled={p.busy} onChange={e=>{setDirectorProvider(e.target.value);setDirectorPlan(null);setDirectorApproved(false);}}><option value="local-deterministic">{tr('محلي — قواعد ونص المستخدم','Offline rules / supplied script')}</option><option value="codex">Codex CLI</option><option value="claude">Claude CLI</option><option value="antigravity">Antigravity CLI (agy)</option><option value="collaborative">Claude → Antigravity → Codex</option><option value="collaborative-parallel">Claude + Antigravity (parallel) → Codex</option>{directorMode==='idea'&&<option value="collaborative-specialists">12 independent specialist tasks (12 CLI calls)</option>}</select>
          {directorMode==='raw'&&<><label className="check-row"><input type="checkbox" checked={directorTrim} disabled={p.busy} onChange={e=>{setDirectorTrim(e.target.checked);setDirectorPlan(null);}}/>{tr('قص الصمت الطويل بحذر','Conservative long silence trimming')}</label><label className="check-row"><input type="checkbox" checked={directorTherapy} disabled={p.busy} onChange={e=>{setDirectorTherapy(e.target.checked);setDirectorPlan(null);}}/>{tr('حماية فترات الانتظار العلاجية','Protect therapeutic pauses')}</label><label className="check-row"><input type="checkbox" checked={directorSTT} disabled={p.busy} onChange={e=>{setDirectorSTT(e.target.checked);setDirectorPlan(null);}}/>{tr('تفريغ الصوت محلياً إذا لم توجد ترجمة','Local transcription if no captions')}</label><label className="check-row"><input type="checkbox" checked={!!directorVision&&!directorTherapy} disabled={p.busy||directorTherapy} onChange={e=>{setDirectorVision(e.target.checked&&confirm("Send sampled still frames to Codex using your signed-in account? No private or therapy footage.")?"codex-vision":"");setDirectorPlan(null);}}/>{tr("تحليل لقطات عبر Codex (سحابي اختياري)","Optional Codex cloud frame analysis")}</label></>}
          {directorMode==='raw'&&<div className="mini-card">
            <button disabled={p.busy||directorTherapy} onClick={async()=>{const a=await pickOne('exe');if(a){setDirectorCamera(a.path);setDirectorPlan(null);}}}>{directorCamera||tr('اختياري: Python مزود بـ OpenCV لتتبع الوجه','Optional: choose Python with OpenCV for face reframing')}</button>
            {directorCamera&&<button disabled={p.busy} onClick={()=>{setDirectorCamera('');setDirectorPlan(null);}}>{tr('إيقاف التتبع','Disable tracking')}</button>}
            <small>{tr('التتبع محلي، يتوقف مع تعدد الوجوه أو في الوضع العلاجي. المعاينة الدقيقة بعد الرندر.','Local tracking; disabled for multiple faces/therapy mode. Exact preview after render.')}</small>
            <button disabled={p.busy} onClick={async()=>{const a=await pickOne('video');if(a){setDirectorReference(a.path);setDirectorPlan(null);}}}>{directorReference||tr('اختيار فيديو مرجعي للألوان (اختياري)','Optional reference video for color style')}</button>
            {directorReference&&<button disabled={p.busy} onClick={()=>{setDirectorReference('');setDirectorPlan(null);}}>Clear reference</button>}
          </div>}
          {directorProvider!=='local-deterministic'&&<small>{tr('المحرك السحابي يستقبل النص؛ لا تستخدم بيانات شخصية أو علاجية حساسة.','Cloud planning sends text; never use sensitive patient data.')}</small>}
          <button disabled={p.busy||(directorMode==='raw'?total<2:!directorBrief.trim())} onClick={()=>{if(directorProvider!=='local-deterministic'&&!confirm('Send the public production brief or transcript excerpts to the selected signed-in CLI(s)? Uses your account quota.'))return;setDirectorPlan(null);setDirectorApproved(false);setDirectorResult(null);void p.onRunJob(directorMode==='raw'?'director_plan_raw':'director_plan_idea',{project:p.project,brief:directorBrief,provider:directorProvider,preset:p.project.preset,trim:directorTrim,transcribe:directorSTT,therapy:directorTherapy,vision:directorTherapy?'':directorVision,executable:directorCamera||undefined,reference:directorReference||undefined,density:3},(r:any)=>{setDirectorPlan(r);setDirectorCandidates({});setDirectorSearch({});setDirectorKey(JSON.stringify(p.project));});}}>{tr('تحليل وإعداد خطة إخراج','Analyze & build production plan')}</button>
          {directorPlan && <>
            <div className="mini-card"><strong>{tr('مسار الإنتاج الموحد','Unified production pipeline')}</strong><small>{tr('1. الخطة والمشاهد · 2. الصوت والمحركات · 3. فحص الجاهزية · 4. الرندر والمراجعة','1. Plan & scenes · 2. Audio & engines · 3. Preflight · 4. Render & review')}</small><small>{directorPlan.scenes.filter((s:any)=>s.selected).length} {tr('مشاهد مختارة','selected scenes')}</small></div>
            <small>{directorPlan.notes?.join(' · ')}</small>
            <label>{tr('هوية إخراجية موحدة للمشاهد الأصلية','Consistent art direction for original scenes')}<select value={artStyle} disabled={p.busy} onChange={e=>setArtStyle(e.target.value)}><option value="editorial">Editorial</option><option value="cinematic">Cinematic</option><option value="clinical">Clinical</option></select></label>
            <button disabled={p.busy||directorKey!==JSON.stringify(p.project)} onClick={()=>{setDirectorApproved(false);void p.onRunJob('director_art_direction',{plan:directorPlan,style:artStyle},setDirectorPlan);}}>{tr('تطبيق الهوية على المشاهد التلقائية والأصلية','Apply art direction to auto/original scenes')}</button>
            {directorPlan.artDirection&&<small>{directorPlan.artDirection.style} · {directorPlan.artDirection.scenes} {tr('مشاهد موجهة فنياً','styled scenes')}</small>}
            {directorPlan.analysis&&<small>{directorPlan.analysis.editingPlan?.protectedTherapeuticSpans?.length||0} protected spans · {directorPlan.project.clips.length} clips after planning</small>}
            {directorPlan.specialistTasks?.length>0&&<details><summary>Independent specialist jobs</summary>{directorPlan.specialistTasks.map((t:any)=><small style={{display:'block'}} key={t.role}>{t.role} · {t.provider} · {t.status}</small>)}</details>}
            {directorPlan.scenes.map((s:any,i:number)=><details className="mini-card" key={i} open={i===0}><summary>{i+1} · {s.title} · {s.route}</summary>
              <label className="check-row"><input type="checkbox" checked={s.selected} disabled={p.busy} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,selected:e.target.checked}:x)}));}}/>{i+1} · {s.start!=null?s.start.toFixed(1)+'s · ':''}{s.duration.toFixed(1)}s</label>
              {s.evidence&&<details><summary>{tr('الدليل الزمني والسياق البصري','Timing evidence & visual context')}</summary><small>{s.evidence.coverage} · {s.evidence.shotChanges?.length||0} shot changes</small>{s.excerpt&&<p>{s.excerpt}</p>}{s.evidence.sampledVisualObservations?.map((o:any,j:number)=><small style={{display:'block'}} key={j}>{o.time}s · {o.description}</small>)}</details>}
              {s.artStyle&&<small>Art direction: {s.artStyle}</small>}
              <input value={s.title} maxLength={80} disabled={p.busy} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,title:e.target.value,originalScene:undefined}:x)}));}}/>
              <select value={s.route} disabled={p.busy} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,route:e.target.value}:x)}));}}><option value="auto">Auto router</option><option value="motion">HyperFrames</option><option value="manim-2d">Manim 2D</option><option value="manim-network">Manim 3D network</option><option value="manim-orbit">Manim 3D orbit</option><option value="opus-title">Opus title</option><option value="local-media">Local B-roll</option><option value="original-motion">Original motion compiler</option><option value="virtual-stage">Virtual 3D stage (Blender CPU, 2–8 s)</option><option value="stock">Selected stock result</option><option value="remotion">Trusted Remotion project</option><option value="blender">Blender scene</option><option value="mesh-3d">GLB mesh turntable</option><option value="comfy">Trusted ComfyUI workflow</option>{directorMode==='idea'&&<><option value="character-2d">Consistent 2D character</option><option value="musetalk">MuseTalk lip sync</option></>}</select>
              <textarea value={(s.items||[]).join('\n')} disabled={p.busy} placeholder={tr('النقاط البصرية','Visual points')} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,items:e.target.value.split('\n').slice(0,3),originalScene:undefined}:x)}));}}/>
              {directorMode==='idea'&&<textarea value={s.narration||''} maxLength={600} disabled={p.busy} placeholder={tr('نص التعليق الصوتي','Narration')} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,narration:e.target.value}:x)}));}}/>}
              {soundMode==='compose'&&directorSfx&&<input value={s.sfxPrompt||''} maxLength={500} disabled={p.busy} placeholder={tr('وصف مؤثر صوتي خاص بالمشهد (اختياري)','Optional custom sound effect for this scene')} onChange={e=>{setDirectorApproved(false);setSoundApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,sfxPrompt:e.target.value}:x)}));}}/>}
              {directorMode==='idea'&&<div className="mini-card"><small>{tr('الصوت مستقل عن الصورة: تسجيل محلي أو ElevenLabs','Independent narration: local recording or ElevenLabs')}</small><button disabled={p.busy} onClick={async()=>{const a=await pickOne('audio');if(a){setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,audio:a.path}:x)}));}}}>{s.audio||tr('اختيار تسجيل صوتي','Select recorded narration')}</button>{s.audio&&<button disabled={p.busy} onClick={()=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,audio:undefined}:x)}));}}>{tr('إزالة التسجيل','Remove recording')}</button>}</div>}
              {directorMode==='idea'&&<input value={s.voiceId||''} disabled={p.busy} placeholder="Optional scene Voice ID" onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,voiceId:e.target.value}:x)}));}}/>}
              {s.route==='virtual-stage'&&<div className="mini-card"><small>{tr('شخصية هندسية ثلاثية الأبعاد بإضاءة وكاميرا فعلية؛ يتطلب Blender مثبتاً، ولا يدعم مزامنة الشفاه. حركة 2–8 ثوانٍ، مع تثبيت آخر إطار إذا طال التعليق الصوتي (حتى 20 ثانية إجمالاً).','Real 3D stylized actor, camera and lights. Requires installed Blender. No lip sync. 2–8 seconds of animation; narration may hold last frame (up to 20s total).')}</small>{([{k:'shot',v:['wide','medium','close']},{k:'camera',v:['static','orbit','dolly']},{k:'lighting',v:['neutral','warm']},{k:'environment',v:['navy','teal','sand','plum']},{k:'costume',v:['teal','navy','sand','plum']},{k:'gesture',v:['explain','idle']}]).map(f=><label key={f.k}>{f.k}<select value={s.virtualStage?.[f.k]||f.v[0]} disabled={p.busy} onChange={e=>{setDirectorApproved(false);setStagePreview(null);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,virtualStage:{...x.virtualStage,[f.k]:e.target.value}}:x)}));}}>{f.v.map(x=><option key={x} value={x}>{x}</option>)}</select></label>)}<button disabled={p.busy||s.duration>8||s.duration<2} onClick={()=>{setStagePreview(null);void p.onRunJob('virtual_stage_preview',{scene:{...s.virtualStage,preset:p.project.preset,duration:s.duration,title:s.title},performanceMode},(r:any)=>setStagePreview({...r,index:i}));}}>Render 3D preview</button>{stagePreview?.index===i&&stagePreview.media&&<video controls src={stagePreview.media.url} style={{width:'100%',maxHeight:180}}/>}</div>}
              {s.route==='original-motion'&&<><button disabled={p.busy} onClick={()=>{if(!confirm('Ask Antigravity to create original editable keyframes for this public scene? Uses one CLI task.'))return;setDirectorApproved(false);void p.onRunJob('original_motion_plan',{brief:s.title+' — '+(s.items||[]).join('; '),preset:p.project.preset,duration:s.duration,provider:'antigravity'},(design:any)=>{setDirectorPlan((v:any)=>v?({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,originalScene:design}:x)}):v);});}}>Design original scene with Antigravity</button>{s.originalScene&&<small>{s.originalScene.elements?.length||0} editable elements; regenerate if scene text changes.</small>}</>}
              {s.route==='character-2d'&&<><button disabled={p.busy} onClick={()=>void p.onRunJob('character_pro_list',{},setCharList)}>{tr('تحميل مكتبة الممثلين','Load character cast library')}</button><select value={s.cast?.name||''} disabled={p.busy} onChange={e=>{const c=charList.find(x=>x.name===e.target.value);setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,cast:c?{name:c.name,reference:c.reference,expression:c.expression,voiceProfile:c.voiceProfile,version:c.version}:undefined}:x)}));}}><option value="">Shared default actor</option>{charList.filter(c=>c.reference&&c.expression).map(c=><option key={c.name} value={c.name}>{c.name} (v{c.version})</option>)}</select><select value={s.shot||'medium'} disabled={p.busy} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,shot:e.target.value}:x)}));}}><option value="wide">Wide shot</option><option value="medium">Medium shot</option><option value="close">Close-up composition</option></select><label>Stage color<input type="color" value={s.stageColor||'#122031'} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,stageColor:e.target.value}:x)}));}}/></label></>}
              {['remotion','blender','mesh-3d','comfy','character-2d','musetalk'].includes(s.route)&&<small>{tr('محرك خارجي؛ اختر ملفات موثوقة ومصرحاً باستخدامها.','External engine: select trusted, authorized assets/workflows.')}</small>}
              {s.route==='remotion'&&<><button disabled={p.busy} onClick={async()=>{const a=await pickOne('folder');if(a){setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,folder:a.path}:x)}));}}}>{s.folder||'Choose Remotion project'}</button>{['entry','composition'].map(k=><input key={k} value={s[k]||''} disabled={p.busy} placeholder={k} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,[k]:e.target.value}:x)}));}}/>)}</>}
              {['blender','mesh-3d','comfy'].includes(s.route)&&<button disabled={p.busy} onClick={async()=>{
                const k=s.route==='comfy'?'workflow':s.route==='character-2d'||s.route==='musetalk'?'audio':'source';
                const a=await pickOne(s.route==='comfy'?'json':s.route==='blender'?'blend':s.route==='mesh-3d'?'glb':'audio');
                if(a){setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,[k]:a.path}:x)}));}
              }}>{s.workflow||s.source||s.audio||tr('اختر الملف أو صوت الحوار','Choose file or dialogue audio')}</button>}
              {s.route==='local-media'&&<button disabled={p.busy} onClick={async()=>{const a=await pickOne('overlay');if(a){setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,path:a.path}:x)}));}}}>{s.path||tr('اختر ملفاً','Choose media')}</button>}
              {s.route==='stock'&&<div className="mini-card">
                <input value={directorSearch[i]??s.stockQuery??s.title} disabled={p.busy} onChange={e=>setDirectorSearch(v=>({...v,[i]:e.target.value}))} placeholder="Public stock search terms"/>
                <small>{tr('المصدر والنوع من إعدادات مكتبة المشاهد أدناه. البحث يرسل العبارة فقط.','Source/type from stock library settings below; only query is sent.')}</small>
                <button disabled={p.busy} onClick={()=>void p.onRunJob('director_stock_candidates',{provider:stockProvider,kind:stockKind,query:(directorSearch[i]??s.stockQuery??s.title).slice(0,100)},(r:any)=>setDirectorCandidates(v=>({...v,[i]:r})))}>{tr('البحث عن لقطات مناسبة لهذا المشهد','Find B-roll for this scene')}</button>
                {directorCandidates[i]?.items?.map((row:any)=><div key={row.id}><small>{row.title} · {row.license} · {row.metadataRank}</small><input readOnly value={row.sourceUrl}/><button disabled={p.busy} onClick={()=>{const res=directorCandidates[i];setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,stock:{id:row.id,provider:res.provider,kind:res.kind,query:res.query}}:x)}));}}>{tr('اختيار','Select')}</button></div>)}
                {s.stock&&<small>Selected: {s.stock.provider} / {s.stock.id}</small>}
              </div>}
              {s.route==='stock'&&<><small>{tr('ابحث في مكتبة المشاهد أسفل اللوحة ثم اختر نتيجة.','Search the stock library below, then select a result.')}</small><select value={s.stock?String(s.stock.id):''} disabled={p.busy} onChange={e=>{const row=stockRows.find(x=>String(x.id)===e.target.value);setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,stock:row?{id:row.id,provider:stockProvider,kind:stockKind,query:stockSearched}:undefined}:x)}));}}><option value="">Select licensed asset</option>{stockRows.map(x=><option key={x.id} value={x.id}>{x.title} · {x.license}</option>)}</select></>}
              {directorScience&&<input value={s.evidenceQuery||''} placeholder="Scientific search terms (English)" disabled={p.busy} onChange={e=>{setDirectorApproved(false);setDirectorPlan((v:any)=>({...v,scenes:v.scenes.map((x:any,j:number)=>i===j?{...x,evidenceQuery:e.target.value}:x)}));}}/>}
            </details>)}
            {directorPlan.scenes.some((s:any)=>s.selected&&['character-2d','musetalk'].includes(s.route))&&<div className="mini-card">
              <strong>{tr('هوية شخصية موحدة لجميع المشاهد','Shared character identity across scenes')}</strong>
              {[{key:'reference',kind:'face'},{key:'expression',kind:'image'},{key:'folder',kind:'folder'},{key:'executable',kind:'exe'}].map(x=><button key={x.key} disabled={p.busy} onClick={async()=>{const a=await pickOne(x.kind);if(a){setDirectorCharacter((v:any)=>({...v,[x.key]:a.path}));setDirectorApproved(false);}}}>{directorCharacter[x.key]||x.key}</button>)}
              <small>2D: aligned reference/expression images. MuseTalk: reference + installed checkout + Python executable.</small>
            </div>}
            <label className="check-row"><input type="checkbox" checked={!!directorCreative&&qualityMode==='off'&&!(directorMode==='raw'&&directorTherapy)} disabled={p.busy||qualityMode!=='off'||(directorMode==='raw'&&directorTherapy)} onChange={e=>{setDirectorCreative(e.target.checked&&confirm('Send sampled frames of rendered candidates to Codex? Uses account quota. No private or therapy recordings.')?'codex-vision':'');setDirectorApproved(false);}}/>{tr('مراجعة فنية ومقارنة بدائل عبر Codex (اختيارية)','Optional Codex visual review & alternatives')}</label>
            <div className="mini-card"><strong>{tr('المراجع الإبداعي وإصلاح المشاهد','Autonomous Creative Quality')}</strong>
            <select value={qualityMode} disabled={p.busy} onChange={e=>{const mode=e.target.value;if(mode==='cloud'&&(directorMode==='raw'&&directorTherapy||!confirm('Send two sampled frames per candidate and approved scene text to Codex and Antigravity? Uses your signed-in account quotas. No private footage.')))return;setQualityMode(mode);setDirectorCreative('');setDirectorApproved(false);}}><option value="off">{tr('إيقاف','Off')}</option><option value="local">{tr('فحص وإصلاح محلي خفيف','Local layout repair')}</option><option value="cloud" disabled={directorMode==='raw'&&directorTherapy}>{tr('مراجعة وإصلاح سحابي','Cloud review & repair')}</option></select>
            {qualityMode!=='off'&&<><label>{tr('حد المشاهد','Scene limit')}<input type="number" min={1} max={3} value={qualityScenes} disabled={p.busy} onChange={e=>{setQualityScenes(Math.max(1,Math.min(3,Math.round(+e.target.value)||1)));setDirectorApproved(false);}}/></label>
            {qualityMode==='cloud'&&<label>{tr('حد طلبات المراجعة الإضافية فقط','Additional quality calls only')}<select value={qualityCalls} disabled={p.busy} onChange={e=>{setQualityCalls(+e.target.value);setDirectorApproved(false);}}>{[4,8,12].map(n=><option key={n} value={n}>{n}</option>)}</select></label>}
            <small>{tr('الموشن الأصلي فقط؛ لا تغيير للنص أو التوقيت. يحتفظ بالأصل عند الشك. هذه الميزانية منفصلة عن التخطيط والصوت.','Original motion only; exact text and timing preserved. Keeps original if uncertain. Budget separate from planning and sound.')}</small></>}</div>
            {directorMode==='idea'&&<small>{tr('اختر Voice ID افتراضياً للراوي. يمكن تخصيص صوت مختلف لكل مشهد.','Choose a default narrator Voice ID; individual scenes can override it.')}</small>}
            {directorMode==='idea'&&<input value={directorVoice} disabled={p.busy} placeholder={tr('ElevenLabs Voice ID (اختياري؛ يستهلك الرصيد)','ElevenLabs voice ID (optional; consumes credits)')} onChange={e=>{setDirectorVoice(e.target.value);setDirectorApproved(false);}}/>}
            {[{label:tr('موسيقى هادئة','Quiet music bed'),v:directorMusic,set:setDirectorMusic},{label:tr('مؤثرات صوتية متزامنة','Timed SFX'),v:directorSfx,set:setDirectorSfx},{label:tr('شروحات ملء الشاشة','Full-frame inserts'),v:directorFull,set:setDirectorFull},{label:tr('مراجعة أدلة علمية (بحث خارجي)','Scientific evidence review (online)'),v:directorScience,set:setDirectorScience}].map(x=><label className="check-row" key={x.label}><input type="checkbox" checked={x.v} disabled={p.busy} onChange={e=>{x.set(e.target.checked);setDirectorApproved(false);}}/>{x.label}</label>)}
            <div className="mini-card">
              <strong>{tr('المخرج الصوتي الذكي','AI Sound Director — ElevenLabs')}</strong>
              <select value={soundMode} disabled={p.busy} onChange={e=>{setSoundMode(e.target.value);setSoundApproved(false);setDirectorApproved(false);}}>
                <option value="local">{tr('مكتبة محلية مجانية','Local library (free)')}</option>
                <option value="compose">{tr('توليد موسيقى ومؤثرات من وصف','Compose music & effects from prompts')}</option>
                <option value="video">{tr('موسيقى ومؤثرات متزامنة مع الفيديو','Video to Music + synced SFX')}</option>
              </select>
              {soundMode!=='local'&&<>
                <textarea maxLength={1000} value={soundPrompt} disabled={p.busy} placeholder={tr('صف الجو الموسيقي والإيقاع دون بيانات شخصية','Describe mood, instrumentation and pacing; no private data')} onChange={e=>{setSoundPrompt(e.target.value);setSoundApproved(false);}}/>
                <label>{tr('مستوى الموسيقى','Music gain')}<input type="range" min={0} max={.30} step={.01} value={soundMusicVolume} onChange={e=>{setSoundMusicVolume(+e.target.value);setSoundApproved(false);}}/></label>
                <label>{tr('مستوى المؤثرات','SFX gain')}<input type="range" min={0} max={.45} step={.01} value={soundSfxVolume} onChange={e=>{setSoundSfxVolume(+e.target.value);setSoundApproved(false);}}/></label>
                {soundMode==='compose'&&<label>{tr('حد أحداث المؤثرات (حتى 12)','SFX event budget (up to 12)')}<input type="number" min={0} max={12} value={soundBudget} onChange={e=>{setSoundBudget(Math.max(0,Math.min(12,Math.round(+e.target.value)||0)));setSoundApproved(false);}}/></label>}
                <small>{soundMode==='video'?tr('يتم رفع نسخة مرئية صامتة من الفيديو بعد المونتاج إلى ElevenLabs؛ لا تستخدم تسجيلات خاصة أو علاجية. الحد 10 دقائق.','Uploads the edited silent picture to ElevenLabs; no private or therapy footage. Up to 10 minutes.'):tr('يرسل الوصف فقط لتوليد الصوت. التوليد يستهلك رصيد ElevenLabs.','Sends sound prompts only. Generation consumes ElevenLabs credits.')}</small>
                {soundMode==='video'&&<div>
                  <button disabled={p.busy} onClick={async()=>{const a=await pickOne('audio');if(a){setSoundReference(a.path);setSoundApproved(false);}}}>{soundReference||tr('موسيقى مرجعية مرخصة (اختياري)','Optional rights-cleared reference music')}</button>
                  {soundReference&&<><button disabled={p.busy} onClick={()=>{setSoundReference('');setSoundApproved(false);}}>Clear</button><small>{tr('سيتم رفع الموسيقى المرجعية المختارة مع الصورة فقط، وليس حوار الفيديو الأصلي. استخدم ملفاً تملك حقوقه.','Selected reference audio is uploaded with the picture, never the original dialogue. Use audio you have rights to.')}</small></>}
                </div>}
                {soundMode==='video'&&directorMode==='raw'&&directorTherapy&&<small>{tr('وضع الحماية العلاجية يمنع رفع الفيديو. استخدم التوليد من وصف.','Therapy protection blocks video upload. Use prompt-based generation.')}</small>}
                <label className="check-row"><input type="checkbox" checked={soundApproved} disabled={p.busy} onChange={e=>setSoundApproved(e.target.checked)}/>{tr('أوافق على استهلاك الرصيد ورفع المحتوى المحدد إن لزم','Approve credit usage and selected content upload if applicable')}</label>
              </>}
            </div>
            <label className="check-row"><input type="checkbox" checked={autoDesign&&!(directorMode==='raw'&&directorTherapy)} disabled={p.busy||(directorMode==='raw'&&directorTherapy)} onChange={e=>{setAutoDesign(e.target.checked);setDirectorApproved(false);}}/>{tr('تنفيذ تصميم المشاهد الأصلية تلقائياً عبر Antigravity','Execute original-motion designs with Antigravity')}</label>
            {autoDesign&&<><label>{tr('حد الطلبات الإضافية','Additional CLI call budget')}<input type="number" min={1} max={12} value={designBudget} disabled={p.busy} onChange={e=>{setDesignBudget(Math.max(1,Math.min(12,Math.round(+e.target.value)||1)));setDirectorApproved(false);}}/></label><small>{tr('يرسل عناوين ونقاط المشاهد الأصلية فقط. يحفظ التصميمات محلياً لإعادة استخدامها. لا إعادة تلقائية عند الفشل.','Sends only approved original-motion titles and points. Validated designs cached locally. No automatic retries.')}</small></>}
            <label>{tr('إدارة أداء الجهاز','Device performance')}<select value={performanceMode} disabled={p.busy} onChange={e=>{setPerformanceMode(e.target.value);setDirectorApproved(false);setPerformanceReport(null);}}><option value="auto">Auto</option><option value="light">Light — 1–2 FFmpeg threads</option><option value="balanced">Balanced — up to 4 threads</option></select></label><button disabled={p.busy} onClick={()=>void p.onRunJob('performance_status',{mode:performanceMode},setPerformanceReport)}>{tr('فحص الموارد','Inspect resources')}</button>{performanceReport&&<small>{performanceReport.effective} · {performanceReport.cpuThreads} threads · RAM available {performanceReport.availableMemoryBytes==null?'unknown':(performanceReport.availableMemoryBytes/1073741824).toFixed(1)+' GiB'}</small>}
            <label>{tr('ترميز الفيديو النهائي','Final video encoder')}<select value={directorEncoder} disabled={p.busy} onChange={e=>{setDirectorEncoder(e.target.value);setDirectorApproved(false);}}><option value="libx264">CPU H.264</option><option value="auto">Auto (tested QSV / NVENC / AMF / CPU)</option></select></label>
            <small>{tr('التسريع للترميز النهائي فقط؛ التركيب والرندر الأساسي ما زالا على المعالج.','Hardware acceleration is for final encoding; composition remains CPU based.')}</small>
            <div className="mini-card"><strong>{tr('فحص الجاهزية قبل الإنتاج','Production preflight')}</strong><button disabled={p.busy||directorKey!==JSON.stringify(p.project)} onClick={()=>{setDirectorApproved(false);setPipelineCheck(null);const key=JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative]);void p.onRunJob('pipeline_preflight',{plan:directorPlan,voice:directorVoice,character:directorCharacter,autoDesign,qualityMode,qualityCalls,performanceMode},(r:any)=>{setPipelineCheck(r);setPipelineCheckKey(key);});}}>{tr('فحص المشاهد والصوت والمحركات','Check scenes, audio & engines')}</button>{pipelineCheck&&pipelineCheckKey===JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative])&&<><strong>{pipelineCheck.ready?tr('جاهز مبدئياً','Preflight passed'):tr('توجد متطلبات ناقصة','Requirements missing')}</strong><small>{pipelineCheck.estimatedSeconds}s · {pipelineCheck.voiceRequests} ElevenLabs voice requests · ≤{pipelineCheck.designRequestsUpperBound} design requests · {pipelineCheck.qualityCallsBudget} quality call budget</small>{pipelineCheck.issues.map((v:string)=><small key={v}>{v}</small>)}{pipelineCheck.scenes.map((r:any)=><details key={r.scene}><summary>{r.scene} · {r.route} · {r.errors.length?'Blocked':'Ready'}</summary>{[...r.errors,...r.warnings].map((x:string,j:number)=><small key={j} style={{display:'block'}}>{x}</small>)}</details>)}<small>{pipelineCheck.note}</small></>}</div>
            <label className="check-row"><input type="checkbox" checked={directorApproved&&approvedPipelineKey===JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative])} disabled={p.busy||!pipelineCheck?.ready||pipelineCheckKey!==JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative])} onChange={e=>{setDirectorApproved(e.target.checked);setApprovedPipelineKey(e.target.checked?JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative]):'');}}/>{tr('راجعت الخطة والمصادر والتراخيص وأوافق على المعالجة والخدمات المختارة','I reviewed the plan, sources, licenses and selected processing/services')}</label>
            <button disabled={p.busy||!pipelineCheck?.ready||pipelineCheckKey!==JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative])||!directorApproved||approvedPipelineKey!==JSON.stringify([directorPlan,directorVoice,directorCharacter,autoDesign,designBudget,qualityMode,qualityCalls,qualityScenes,performanceMode,soundMode,directorMusic,directorSfx,soundReference,soundPrompt,soundBudget,soundMusicVolume,soundSfxVolume,directorScience,directorProvider,directorFull,directorEncoder,directorCreative])||(soundMode!=='local'&&(directorMusic||directorSfx)&&(!soundApproved||(soundMode==='video'&&(!directorMusic||(directorMode==='raw'&&directorTherapy)))))||directorKey!==JSON.stringify(p.project)||directorPlan.scenes.some((s:any)=>s.selected&&((s.route==='stock'&&!s.stock)||(s.route==='virtual-stage'&&s.duration>8)||(s.route==='local-media'&&!s.path)||(s.route==='remotion'&&(!s.folder||!s.entry||!s.composition))||(['blender','mesh-3d'].includes(s.route)&&!s.source)||(s.route==='comfy'&&!s.workflow)||(['character-2d','musetalk'].includes(s.route)&&(!(s.cast||directorCharacter).reference||(s.route==='character-2d'&&!(s.cast||directorCharacter).expression)||(!directorVoice&&!s.voiceId&&!s.audio&&!s.cast?.voiceProfile)))))} onClick={async()=>{const output=await api.output('mp4');if(!output)return;await p.onRunJob('director_execute',{plan:directorPlan,output,performanceMode,voice:directorVoice,music:directorMusic,sfx:directorSfx,fullFrame:directorFull,science:directorScience,scienceProvider:directorProvider.startsWith('collaborative')?'claude':directorProvider,encoder:directorEncoder,creativeModel:qualityMode!=='off'||(directorMode==='raw'&&directorTherapy)?'':directorCreative,qualityOptions:qualityMode==='off'||(qualityMode==='cloud'&&directorMode==='raw'&&directorTherapy)?undefined:{mode:qualityMode,maxScenes:qualityScenes,maxCalls:qualityMode==='cloud'?qualityCalls:0,approved:directorApproved},character:directorCharacter,executionOptions:autoDesign&&!(directorMode==='raw'&&directorTherapy)?{provider:'antigravity',maxCalls:designBudget,approved:directorApproved}:undefined,soundOptions:{mode:soundMode,reference:soundMode==='video'?soundReference:'',prompt:soundPrompt,maxEffects:soundBudget,musicVolume:soundMusicVolume,sfxVolume:soundSfxVolume,approved:soundApproved}},(r:any)=>{setDirectorResult(r);p.onDirectorResult(r);setDirectorPlan(null);setDirectorApproved(false);setSoundApproved(false);});}}>{tr('تنفيذ الخطة ورندر المشروع','Execute plan & render project')}</button>
          </>}
          <details><summary>{tr('اختبار اتصال حسابات الذكاء الاصطناعي','AI Connection Doctor')}</summary>{['claude','antigravity','codex'].map(provider=><div key={provider}><button disabled={p.busy} onClick={()=>{if(confirm('Use one request from the signed-in '+provider+' account to verify connection?'))void p.onRunJob('ai_connection_doctor',{provider,approved:true},(r:any)=>setDoctor(v=>({...v,[provider]:r})));}}>Test {provider}</button>{doctor[provider]&&<small>{doctor[provider].status}</small>}</div>)}<button disabled={p.busy} onClick={()=>void p.onRunJob('design_cache_status',{},setDesignCache)}>Design cache status</button>{designCache&&<><small>{designCache.designs} saved designs</small><button disabled={p.busy} onClick={()=>{if(confirm('Clear reusable local motion designs?'))void p.onRunJob('design_cache_status',{clear:true},setDesignCache);}}>Clear design cache</button></>}</details>
          <button disabled={p.busy} onClick={()=>void p.onRunJob('production_runs',{},setProductionRuns)}>{tr('سجل مهام الإنتاج واسترجاع المشاهد المكتملة','Production tasks & recover completed work')}</button>
          {productionRuns.map(r=><details key={r.runId}><summary>{r.mode} · {r.status} · {new Date(r.updated*1000).toLocaleString()}</summary>
          {r.tasks.map((t:any)=><small key={t.id} style={{display:'block'}}>{t.id} · {t.status}{t.errorType?' · '+t.errorType:''}</small>)}
          {r.checkpoint&&r.status!=='completed'&&r.tasks?.slice(0,-1).every((t:any)=>['completed','review_required','skipped'].includes(t.status))&&<button disabled={p.busy} onClick={()=>{if(!confirm('Recover completed production and resume final local render only?'))return;void p.onRunJob('production_recover',{runId:r.runId},async(value:any)=>{await p.onProductionRecover(value);});}}>{tr('استرجاع جاهز للرندر النهائي','Recover ready-to-render project')}</button>}
          {r.checkpoint&&r.status!=='completed'&&r.tasks?.slice(0,-1).every((t:any)=>['completed','review_required','skipped'].includes(t.status))&&<button disabled={p.busy} onClick={async()=>{if(!confirm('Render the recovered unchanged checkpoint locally? No paid tasks will run.'))return;const output=await api.output('mp4');if(output)void p.onRunJob('production_finalize',{runId:r.runId,project:p.project,output},(v:any)=>{setDirectorResult(v);p.onDirectorResult(v);});}}>{tr('استئناف الرندر (بعد استرجاع المشروع)','Resume final render after recovery')}</button>}
          {r.checkpoint&&<button disabled={p.busy} onClick={()=>{if(confirm(tr('استرجاع آخر مشروع قابل للتحرير؟ لن تتكرر الطلبات المدفوعة.','Recover last editable checkpoint? No paid requests will be replayed.')))void p.onRunJob('production_recover',{runId:r.runId},(value:any)=>{void p.onProductionRecover(value);});}}>{tr('استرجاع المشروع','Recover checkpoint')}</button>}</details>)}
          {directorResult&&<><small>{tr('النتيجة تتطلب المراجعة الفنية','Final artistic review required')}</small>{directorResult.creativeQuality&&<details open><summary>{tr('تقرير الإصلاح الإبداعي','Creative quality report')} · {directorResult.creativeQuality.calls}/{directorResult.creativeQuality.maxCalls} calls</summary>{directorResult.creativeQuality.scenes.map((row:any)=><div key={row.scene} className="mini-card"><strong>Scene {row.scene+1} · {row.choice==='after'?tr('اختير البديل','Alternative selected'):tr('احتفظ بالأصل','Original retained')}</strong><small>{row.reason}</small>{row.beforeMedia&&<><small>Before</small><video controls preload="metadata" src={row.beforeMedia.url} style={{width:'100%',maxHeight:180}}/></>}{row.afterMedia&&<><small>After</small><video controls preload="metadata" src={row.afterMedia.url} style={{width:'100%',maxHeight:180}}/></>}<small>Layout warnings: {row.beforeIssues?.length??0} → {row.afterIssues?.length??'—'}</small></div>)}</details>}{directorResult.directorLog?.map((x:any,i:number)=><details key={i}><summary>{x.stage} {x.renderer||x.status||''}</summary><pre style={{whiteSpace:'pre-wrap'}}>{JSON.stringify(x,null,2)}</pre></details>)}</>}
        </div>}
        {(p.mode === 'motion' || p.mode === 'ai') && (
          <div className="card-section">
            <div className="sec-title">{tr('مكتبة المشاهد العلمية والواقعية','Visual Stock Library — project assets')}</div>
            <p>{tr('البحث يرسل كلمات البحث فقط إلى المزود المحدد. افحص المصدر والترخيص قبل الإدراج.','Search sends only your query to the selected provider. Review source and license before importing.')}</p>
            <label>{tr('المصدر','Source')}<select value={stockProvider} disabled={p.busy} onChange={e=>{setStockProvider(e.target.value);setStockRows([]);setStockChecked(false);}}>
              <option value="commons">Wikimedia Commons</option><option value="pexels">Pexels</option><option value="pixabay">Pixabay</option>
            </select></label>
            {stockProvider!=='commons' && <><label>{tr('النوع','Type')}<select value={stockKind} disabled={p.busy} onChange={e=>{setStockKind(e.target.value);setStockRows([]);setStockChecked(false);}}><option value="video">{tr('فيديو','Video')}</option><option value="image">{tr('صورة','Image')}</option></select></label>
              <button disabled={p.busy} onClick={()=>void p.onRunJob('commercial_stock_status',{},setStockStatus)}>{tr('فحص المفاتيح المحلية','Check local API keys')}</button>
              {stockStatus && <small>Pixabay: {stockStatus.pixabay?'configured':'missing'} · Pexels: {stockStatus.pexels?'configured':'missing'}</small>}
            </>}
            <input value={stockQuery} placeholder={tr('مثال: brain anatomy','e.g. brain anatomy')} onChange={e=>setStockQuery(e.target.value)}/>
            <button disabled={p.busy || stockQuery.trim().length<2} onClick={()=>{setStockRows([]);setStockChecked(false);setStockSearched(stockQuery);void p.onRunJob(stockProvider==='commons'?'visual_stock_search':'commercial_stock_search',{query:stockQuery,provider:stockProvider,kind:stockKind},(r:any)=>{setStockRows(r.items||[]);p.onMessage((r.items||[]).length+' source results');});}}>{tr('بحث','Search')}</button>
            <label>{tr('موضع الإدراج بالثواني','Insert time (seconds)')}<input type="number" min={0} max={Math.max(0,total-.3)} step={.1} value={stockTime} onChange={e=>setStockTime(Math.max(0,Math.min(total-.3,+e.target.value||0)))}/></label>
            {stockRows.length>0 && <label><input type="checkbox" checked={stockChecked} onChange={e=>setStockChecked(e.target.checked)}/>{tr('أتعهد بمراجعة الترخيص ونسب العمل لصاحبه في الفيديو النهائي','I will review license and provide attribution in the final video')}</label>}
            {stockRows.map(s=><div className="card-section" key={s.id}>
              <strong>{s.title}</strong><small>{s.mime} · {s.size? (s.size/1048576).toFixed(1)+' MB':'size unknown'} · {s.license}</small>
              <small>{s.artist}</small><input readOnly value={s.sourceUrl} aria-label="Source URL"/>
              <button disabled={p.busy||!stockChecked||total<=stockTime+.2} onClick={()=>void p.onRunJob(stockProvider==='commons'?'visual_stock_import':'commercial_stock_import',{pageId:s.id,start:stockTime,total,provider:stockProvider,kind:stockKind,query:stockSearched},(r:any)=>{p.onIngestVisuals(r,false);setStockChecked(false);})}>{tr('تحميل وإضافة إلى الفيديو','Download and insert')}</button>
            </div>)}
          </div>
        )}
        {(p.mode === 'motion' || p.mode === 'ai') && (
          <div className="card-section">
            <div className="sec-title"><Sparkles size={13} /> {tr('الشروحات البصرية الذكية','Auto Visual Explainer')}</div>
            <p>{tr('حوّل الكلام إلى مشاهد داعمة متزامنة. راجع الدقة العلمية قبل الإدراج.','Turn narration into timed visual inserts. Review factual accuracy before insertion.')}</p>
            <button disabled={p.busy} onClick={async () => {
              const picked = await api.pick('srt');
              if (picked?.[0]) { setVisualSrt(picked[0].path); setVisualPlan([]); }
            }}>{tr('استيراد SRT متزامن','Import timeline-aligned SRT')}</button>
            <small>{visualSrt || p.project.subtitles || tr('بدون SRT: تفريغ صوت المشروع محلياً','No SRT: transcribe project locally')}</small>
            {visualSrt && <button disabled={p.busy} onClick={() => {setVisualSrt('');setVisualPlan([]);}}>{tr('إزالة SRT','Clear SRT')}</button>}
            <label>{tr('المشاهد لكل دقيقة','Scenes per minute')}<input type="number" min={1} max={8} value={visualDensity} onChange={e=>setVisualDensity(Math.max(1,Math.min(8,Math.round(+e.target.value)||1)))}/></label>
            <label>{tr('محرك التخطيط','Planning engine')}
              <select value={visualProvider} onChange={e=>{setVisualProvider(e.target.value);setVisualPlan([]);}}>
                <option value="local-deterministic">{tr('محلي — قواعد مفاهيمية','Offline — concept rules')}</option>
                <option value="codex">Codex CLI</option><option value="claude">Claude CLI</option><option value="antigravity">Antigravity CLI (agy)</option>
              </select>
            </label>
            {visualProvider !== 'local-deterministic' && <p>{tr('اختيار التخطيط يرسل مقتطفات النص إلى المحرك المحدد. لا تستخدمه مع بيانات مرضى أو أطفال حساسة.','Planning sends transcript excerpts to the selected provider. Do not use with sensitive patient or child data.')}</p>}
            <button disabled={p.busy || total < 2} onClick={async()=>{
              setVisualPlan([]);
              await p.onRunJob('visual_plan',{project:p.project,subtitles:visualSrt||p.project.subtitles||undefined,density:visualDensity,provider:visualProvider},(r:any)=>{
                setBatchReview(null);setVisualPlan((r.scenes||[]).map((s:any)=>({...s,selected:true})));setVisualProjectKey(projectKey);
                p.onMessage(tr('تم إعداد المشاهد للمراجعة','Visual plan ready for review'));
              });
            }}>{tr('تحليل وتخطيط الشروحات','Analyze & plan visuals')}</button>
            {visualPlan.length > 0 && <>
              <p>{tr('مراجعة جماعية: حدد 1–6 مشاهد عامة، واضبط كلمات البحث لكل مشهد. لا ترسل معلومات شخصية.','Batch review: select 1–6 public scenes and set search terms for each. Never send personal data.')}</p>
              <label>{tr('محرك مراجعة الأدلة','Evidence review engine')}<select value={scienceProvider} onChange={e=>{setScienceProvider(e.target.value);setBatchReview(null);}}><option value="local-deterministic">{tr('الأدلة فقط','Evidence only')}</option><option value="codex">Codex CLI</option><option value="claude">Claude CLI</option><option value="antigravity">Antigravity CLI (agy)</option></select></label>
              <button disabled={p.busy||visualPlan.filter(s=>s.selected).length<1||visualPlan.filter(s=>s.selected).length>6} onClick={()=>{
                const jobs=visualPlan.filter(s=>s.selected).map(s=>({claim:[s.title,...s.items].join(' — '),query:s.evidenceQuery||s.title}));
                setBatchReview(null);void p.onRunJob('scientific_review_batch',{scenes:jobs,provider:scienceProvider},(r:any)=>setBatchReview(r));
              }}>{tr('مراجعة الشروحات المختارة بالأدلة','Review selected explainers against evidence')}</button>
              {batchReview && <div>{batchReview.reviews.map((r:any,i:number)=><div key={i}><strong>{r.claim}</strong><small>{r.status} · {r.notes}</small>{r.sources.map((s:any)=><div key={s.id}><small>{s.title} · PMID {s.id}</small><input readOnly value={s.url}/></div>)}</div>)}<small>{tr('كل النتائج تتطلب مراجعة بشرية','All results require human review')}</small></div>}
              {visualPlan.map((s,i)=><div className="card-section" key={i}>
                <label><input type="checkbox" checked={s.selected} disabled={p.busy} onChange={e=>setVisualPlan(v=>v.map((x,j)=>j===i?{...x,selected:e.target.checked}:x))}/>{s.start.toFixed(1)}s · {s.duration.toFixed(1)}s · {s.templateId}</label>
                <small>{s.excerpt}</small>
                <input aria-label="Evidence search terms" placeholder={tr('كلمات بحث علمية إنجليزية','English evidence search terms')} value={s.evidenceQuery||''} disabled={p.busy} onChange={e=>{setBatchReview(null);setVisualPlan(v=>v.map((x,j)=>j===i?{...x,evidenceQuery:e.target.value}:x));}}/>
                <button disabled={p.busy} onClick={()=>{setScienceClaim([s.title,...s.items].join(' — '));setScienceResult(null);}}>{tr('إرسال الادعاء للمراجعة العلمية','Review this claim')}</button>
                <input aria-label="Visual title" value={s.title} maxLength={80} disabled={p.busy} onChange={e=>{setBatchReview(null);setVisualPlan(v=>v.map((x,j)=>j===i?{...x,title:e.target.value}:x));}}/>
                <textarea aria-label="Visual items" value={s.items.join('\n')} disabled={p.busy} onChange={e=>{setBatchReview(null);setVisualPlan(v=>v.map((x,j)=>j===i?{...x,items:e.target.value.split('\n').slice(0,3)}:x));}}/>
              </div>)}
              <label><input type="checkbox" checked={visualFull} onChange={e=>setVisualFull(e.target.checked)}/>{tr('شروحات بملء الشاشة','Full-frame cutaways')}</label>
              <button disabled={p.busy || visualProjectKey!==projectKey || !visualPlan.some(s=>s.selected)} onClick={()=>void p.onRunJob('visual_render',{scenes:visualPlan.filter(s=>s.selected),total,preset:p.project.preset},(r:any)=>{
                p.onIngestVisuals(r,visualFull);setVisualPlan([]);
              })}>{tr('رندر وإدراج المشاهد المختارة','Render & insert selected visuals')}</button>
              {visualProjectKey!==projectKey && <small>{tr('تغير المشروع؛ أعد التحليل','Timeline changed; re-plan before insertion')}</small>}
            </>}
          </div>
        )}
        {(p.mode==='motion'||p.mode==='ai') && <>
          <div className="card-section">
            <div className="sec-title">{tr('Manim — الشروحات ثنائية وثلاثية الأبعاد','Manim — 2D & 3D explainers')}</div>
            <button disabled={p.busy} onClick={()=>void p.onRunJob('manim_status',{},setManimReady)}>{tr('فحص المحرك','Detect engine')}</button>
            {manimReady && <small>{manimReady.installed?tr('مثبت','Installed'):tr('غير مثبت؛ ثبّت Manim Community وأضفه إلى PATH','Missing: install Manim Community and add to PATH')}</small>}
            <label>{tr('القالب','Template')}<select value={manimTemplate} onChange={e=>setManimTemplate(e.target.value)}>
              <option value="process-2d">{tr('خطوات ثنائية الأبعاد','2D process')}</option><option value="orbit-3d">{tr('مدار ثلاثي الأبعاد','3D orbit')}</option><option value="network-3d">{tr('شبكة ثلاثية الأبعاد','3D network')}</option><option value="geometry-3d">{tr('مجسمات هندسية','3D geometry')}</option>
            </select></label>
            <input value={manimTitle} maxLength={80} placeholder={tr('عنوان المشهد','Scene title')} onChange={e=>setManimTitle(e.target.value)}/>
            {manimTemplate==='process-2d'&&<textarea value={manimItems} placeholder={tr('كل خطوة في سطر','One step per line')} onChange={e=>setManimItems(e.target.value)}/>}
            <label>{tr('المدة (ثوانٍ)','Duration (seconds)')}<input type="number" min={3} max={12} value={manimSeconds} onChange={e=>setManimSeconds(Math.max(3,Math.min(12,+e.target.value||3)))}/></label>
            <small>{tr('المجسمات مفاهيمية وليست نماذج تشريحية دقيقة. تستخدم موضع الإدراج أعلاه.','3D is conceptual, not anatomical. Uses insert time above.')}</small>
            <button disabled={p.busy||!manimTitle.trim()||stockTime+manimSeconds>total} onClick={()=>void p.onRunJob('manim_render',{template:manimTemplate,title:manimTitle,items:manimItems.split('\n').filter(Boolean).slice(0,4),start:stockTime,total,seconds:manimSeconds,preset:p.project.preset},(r:any)=>p.onIngestVisuals(r,visualFull))}>{tr('رندر وإدراج','Render & insert')}</button>
          </div>
          <div className="card-section">
            <div className="sec-title">{tr('مراجعة الأدلة العلمية','Scientific evidence review')}</div>
            <p>{tr('أدخل ادعاءً عاماً وكلمات بحث إنجليزية دون بيانات المرضى أو الأطفال. النتائج ليست اعتماداً علمياً نهائياً.','Enter a public claim and English search terms, without patient/child identifiers. Results are not scientific approval.')}</p>
            <textarea value={scienceClaim} maxLength={600} placeholder={tr('الادعاء المطلوب مراجعته','Claim to review')} onChange={e=>{setScienceClaim(e.target.value);setScienceResult(null);}}/>
            <input value={scienceQuery} maxLength={200} placeholder="e.g. ADHD working memory systematic review" onChange={e=>{setScienceQuery(e.target.value);setScienceResult(null);}}/>
            <select value={scienceProvider} onChange={e=>{setScienceProvider(e.target.value);setScienceResult(null);}}><option value="local-deterministic">{tr('استرجاع الأدلة فقط','Evidence retrieval only')}</option><option value="codex">Codex CLI</option><option value="claude">Claude CLI</option><option value="antigravity">Antigravity CLI (agy)</option></select>
            <small>{tr('المحرك الخارجي يستقبل الادعاء والملخصات عند اختياره.','A selected external CLI receives the claim and abstracts.')}</small>
            <button disabled={p.busy||!scienceClaim.trim()||scienceQuery.trim().length<3} onClick={()=>{setScienceResult(null);void p.onRunJob('scientific_review',{claim:scienceClaim,query:scienceQuery,provider:scienceProvider},setScienceResult);}}>{tr('ابحث وراجع الأدلة','Retrieve & review evidence')}</button>
            {scienceResult && <><strong>{scienceResult.status}</strong><p>{scienceResult.notes}</p><small>{tr('المراجعة البشرية مطلوبة دائماً','Human review always required')}</small>{scienceResult.sources.map((s:any)=><div key={s.id}><strong>{s.title}</strong><small>{s.year} · PMID {s.id} {scienceResult.citedIds?.includes(s.id)?' · AI cited':''}</small><input readOnly value={s.url}/><details><summary>{tr('الملخص','Abstract')}</summary><p>{s.abstract}</p></details></div>)}</>}
          </div>
        </>}
        {/* 1. EDITING WORKSPACE */}
        {p.mode === 'editing' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Sliders size={13} /> Project Format & Framing</div>
              <label>Output Format
                <select value={p.project.preset} onChange={(e) => p.onPatchProject({ preset: e.target.value })}>
                  <option value="landscape">16:9 — 1080p Full HD</option>
                  <option value="uhd">16:9 — 4K UHD (3840x2160)</option>
                  <option value="portrait">9:16 — Reels / Shorts</option>
                  <option value="square">1:1 — Square</option>
                  <option value="social_4_5">4:5 — Social Feed</option>
                  <option value="draft">Draft 360p Fast</option>
                </select>
              </label>
              <div className="row-2">
                <label>Framing
                  <select value={p.project.fit} onChange={(e) => p.onPatchProject({ fit: e.target.value as any })}>
                    <option value="contain">Fit (Contain)</option>
                    <option value="cover">Fill (Crop)</option>
                  </select>
                </label>
                <label>FPS
                  <select value={p.project.fps} onChange={(e) => p.onPatchProject({ fps: +e.target.value })}>
                    <option value={24}>24 fps</option>
                    <option value={25}>25 fps</option>
                    <option value={30}>30 fps</option>
                    <option value={60}>60 fps</option>
                  </select>
                </label>
              </div>
              <label>Opening Title (Arabic / English)
                <input value={p.project.title} onChange={(e) => p.onPatchProject({ title: e.target.value })} placeholder="منارة | عنوان الفيديو" />
              </label>
            </div>

            {clip && (
              <div className="card-section">
                <div className="sec-title">Selected Clip #{p.selectedClip + 1}</div>
                {clip.cameraTrack&&<button disabled={p.busy} onClick={()=>p.onUpdateClip(p.selectedClip,{cameraTrack:undefined})}>{tr('إلغاء التتبع الذكي لهذا المقطع','Remove smart camera track')}</button>}
                <div className="row-2">
                  <label>In (s)<input type="number" step="0.1" min="0" value={clip.start} onChange={(e) => p.onUpdateClip(p.selectedClip, { start: +e.target.value })} /></label>
                  <label>Out (s)<input type="number" step="0.1" min="0.15" value={clip.end} onChange={(e) => p.onUpdateClip(p.selectedClip, { end: +e.target.value })} /></label>
                </div>
                <div className="row-2">
                  <label>Speed ({clip.speed || 1}x)
                    <input type="range" min="0.25" max="4" step="0.25" value={clip.speed || 1} onChange={(e) => p.onUpdateClip(p.selectedClip, { speed: +e.target.value })} />
                  </label>
                  <label>Freeze Tail (s)
                    <input type="number" min="0" max="15" step="0.5" value={clip.freezeFrame || 0} onChange={(e) => p.onUpdateClip(p.selectedClip, { freezeFrame: +e.target.value })} />
                  </label>
                </div>
                <div className="row-2">
                  <label>Fade In (s)<input type="number" min="0" max="5" step="0.1" value={clip.fadeIn || 0} onChange={(e) => p.onUpdateClip(p.selectedClip, { fadeIn: +e.target.value })} /></label>
                  <label>Fade Out (s)<input type="number" min="0" max="5" step="0.1" value={clip.fadeOut || 0} onChange={(e) => p.onUpdateClip(p.selectedClip, { fadeOut: +e.target.value })} /></label>
                </div>
                <label className="check-row">
                  <input type="checkbox" checked={!!clip.reverse} onChange={(e) => p.onUpdateClip(p.selectedClip, { reverse: e.target.checked })} />
                  Reverse Clip Playback
                </label>
                <div className="row-2">
                  <label>Transition In
                    <select
                      value={clip.transitionIn?.type || 'none'}
                      onChange={(e) => p.onUpdateClip(p.selectedClip, { transitionIn: { type: e.target.value as any, duration: clip.transitionIn?.duration || 0.45 } })}
                    >
                      {['none', 'fade', 'dissolve', 'fadeblack', 'wipeleft', 'wiperight', 'slideleft', 'slideright', 'circleopen'].map((tr) => (
                        <option key={tr} value={tr}>{tr}</option>
                      ))}
                    </select>
                  </label>
                  <label>Trans. Dur (s)
                    <input
                      type="number"
                      min="0.1"
                      max="2.5"
                      step="0.05"
                      value={clip.transitionIn?.duration || 0.45}
                      onChange={(e) => p.onUpdateClip(p.selectedClip, { transitionIn: { type: clip.transitionIn?.type || 'dissolve', duration: +e.target.value } })}
                    />
                  </label>
                </div>
              </div>
            )}

            {layer && (
              <div className="card-section">
                <div className="sec-title">Selected Layer #{p.selectedLayer + 1} ({layer.kind})</div>
                <div className="row-2">
                  <label>Start (s)<input type="number" step="0.1" min="0" value={layer.start} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { start: +e.target.value })} /></label>
                  <label>Duration (s)<input type="number" step="0.1" min="0.1" value={layer.duration} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { duration: +e.target.value })} /></label>
                </div>
                {layer.kind === 'text' ? (
                  <>
                    <label>Arabic / English Text<textarea value={layer.text || ''} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { text: e.target.value })} /></label>
                    <div className="row-2">
                      <label>Color<input type="color" value={layer.color || '#ffffff'} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { color: e.target.value })} /></label>
                      <label>Size<input type="number" min="16" max="140" value={layer.fontSize || 42} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { fontSize: +e.target.value })} /></label>
                    </div>
                    <label>Animation
                      <select value={layer.animation || 'fade'} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { animation: e.target.value as any })}>
                        <option value="fade">Fade</option>
                        <option value="slide-up">Slide Up</option>
                        <option value="pop">Pop Scale</option>
                      </select>
                    </label>
                  </>
                ) : layer.kind === 'audio' ? (
                  <label>Volume ({Math.round((layer.volume ?? 0.8) * 100)}%)
                    <input type="range" min="0" max="2" step="0.05" value={layer.volume ?? 0.8} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { volume: +e.target.value })} />
                  </label>
                ) : (
                  <>
                    <div className="row-2">
                      <label>X ({layer.x ?? 0.05})<input type="range" min="0" max="0.95" step="0.02" value={layer.x ?? 0.05} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { x: +e.target.value })} /></label>
                      <label>Y ({layer.y ?? 0.05})<input type="range" min="0" max="0.95" step="0.02" value={layer.y ?? 0.05} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { y: +e.target.value })} /></label>
                    </div>
                    <div className="row-2">
                      <label>Width<input type="range" min="0.08" max="1" step="0.02" value={layer.width ?? 0.35} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { width: +e.target.value })} /></label>
                      <label>Opacity<input type="range" min="0.1" max="1" step="0.05" value={layer.opacity ?? 1} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { opacity: +e.target.value })} /></label>
                    </div>
                    <label>Rotation ({layer.rotation ?? 0}°)<input type="range" min="-180" max="180" step="1" value={layer.rotation ?? 0} onChange={(e) => p.onUpdateLayer(p.selectedLayer, { rotation: +e.target.value })} /></label>
                  </>
                )}
                <button className="danger wide" onClick={() => p.onDeleteLayer(p.selectedLayer)}>Delete Layer</button>
              </div>
            )}
          </>
        )}

        {/* 2. AI PRODUCTION & 12-AGENT STUDIO & ONE-PROMPT */}
        {p.mode === 'ai' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Wand2 size={13} /> AI Orchestrator & 12-Role Studio</div>
              {providerCaps && (
                <div className="status-chips">
                  {Object.entries(providerCaps.providers).map(([k, v]: [string, any]) => (
                    <span key={k} className={'chip ' + (v.installed ? 'ok' : 'miss')}>{k}: {v.installed ? 'OK' : 'N/A'}</span>
                  ))}
                </div>
              )}
              <div className="row-2">
                <label>AI Provider
                  <select value={aiProvider} onChange={(e) => setAiProvider(e.target.value)}>
                    <option value="local-deterministic">Local Offline (Zero Cost)</option>
                    <option value="codex">Codex CLI (Official Session)</option>
                    <option value="claude">Claude Code (Official Session)</option>
                    <option value="both">Claude + Codex Team</option>
                    <option value="antigravity">Antigravity CLI (agy)</option>
                    <option value="collaborative">Claude → Antigravity → Codex</option><option value="collaborative-parallel">Claude + Antigravity (parallel) → Codex</option>
                    <option value="collaborative-specialists">12 independent specialist tasks (12 CLI calls)</option>
                  </select>
                </label>
              </div>
              <label className="check-row">
                <input type="checkbox" checked={localOnly} onChange={(e) => setLocalOnly(e.target.checked)} />
                <ShieldCheck size={13} /> Local-Only Privacy Mode (Blocks cloud CLIs for sensitive child/therapy recordings)
              </label>
              <label>One-Prompt Video / Production Brief
                <textarea rows={4} value={brief} onChange={(e) => setBrief(e.target.value)} />
              </label>
              <button
                className="action-primary wide"
                disabled={p.busy || !brief.trim()}
                onClick={() => {
                  if (aiProvider !== 'local-deterministic' && !confirm(`Run 12-Role Production Studio with ${aiProvider} using your official signed-in session?`)) return;
                  void p.onRunJob('agents_12_run', { brief, provider: aiProvider, model: aiModel, localOnly }, (res: any) => {
                    setAgentSession(res);
                    setBlueprintJson(JSON.stringify(res.blueprint, null, 2));
                    p.onMessage(`12-Agent Studio completed (${res.decisions?.length || 12} roles)`);
                  });
                }}
              >
                <Sparkles size={13} /> Run 12-Role Production Studio
              </button>

              {agentSession?.decisions && (
                <div className="agent-log">
                  {agentSession.decisions.map((d: any, i: number) => (
                    <div key={i} className="agent-row">
                      <strong>{d.titleAr || d.role}</strong>
                      <small>{d.notes}</small>
                    </div>
                  ))}
                </div>
              )}

              {blueprintJson && (
                <>
                  <label>Editable Production Blueprint (JSON)
                    <textarea rows={7} dir="ltr" value={blueprintJson} onChange={(e) => setBlueprintJson(e.target.value)} />
                  </label>
                  <button
                    className="action-accent wide"
                    disabled={p.busy}
                    onClick={async () => {
                      let bp: any;
                      try { bp = JSON.parse(blueprintJson); } catch { p.onMessage('Invalid blueprint JSON'); return; }
                      const output = await api.output('mp4');
                      if (!output) return;
                      const plan = await p.onRunJob<any>('director_blueprint', { blueprint: bp, preset: p.project.preset });
                      if (!plan) return;
                      await p.onRunJob('director_execute', { plan, output, encoder:'libx264' }, (res: any) => {
                        p.onDirectorResult(res);
                        p.onMessage('One-Prompt Video rendered through Executive Director with editable timeline');
                      });
                    }}
                  >
                    <Play size={13} /> Produce Full Video & Assemble Timeline
                  </button>
                </>
              )}
            </div>

            <div className="card-section">
              <div className="sec-title">Semantic Video Intelligence & Reference Style</div>
              <label className="check-row">
                <input type="checkbox" checked={therapySafe} onChange={(e) => setTherapySafe(e.target.checked)} />
                Speech Therapy & Special-Ed Safety Guard (Protect intentional repetition & wait pauses)
              </label>
              <div className="btn-stack">
                <button disabled={p.busy || !total} onClick={() => void p.onRunJob('semantic_pro', { project: p.project, therapySafe })}>
                  Run Semantic Analysis + Editing Plan
                </button>
                <button
                  disabled={p.busy}
                  onClick={async () => {
                    const f = await pickOne('video');
                    if (!f) return;
                    await p.onRunJob('style_analyze', { path: f.path, name: f.name, save: true }, () => {
                      void p.onRunJob('style_list', {}, (rows) => setStyleProfiles(rows || []));
                    });
                  }}
                >
                  Analyze Reference Video & Save Style Profile
                </button>
                <button disabled={p.busy} onClick={() => void p.onRunJob('brand_kit_list', {}, (rows) => setBrandKits(rows || []))}>
                  Load Manarah Brand Kits ({brandKits.length || 1})
                </button>
              </div>
              {styleProfiles.map((sp) => (
                <div key={sp.id} className="mini-card">
                  <strong>{sp.name}</strong> · {sp.pacingClass} · ASL {sp.averageShotLengthSec}s
                  <button onClick={() => p.onPatchProject({ colorGrade: { ...p.project.colorGrade, ...sp.recommendedColorGrade } })}>Apply Style Grade</button>
                </div>
              ))}
            </div>
          </>
        )}

        {/* 3. MOTION GRAPHICS STUDIO (HYPERFRAMES + REMOTION + 17 TEMPLATES) */}
        {p.mode === 'motion' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Sparkles size={13} /> HyperFrames Primary Motion Studio (17 Templates)</div>
              <label>Template Gallery
                <select value={selectedTpl} onChange={(e) => selectTemplate(e.target.value)}>
                  {templates.map((tpl) => (
                    <option key={tpl.id} value={tpl.id}>
                      {p.lang === 'ar' ? `${tpl.nameAr} (${tpl.category})` : `${tpl.nameEn} — ${tpl.category}`}
                    </option>
                  ))}
                </select>
              </label>
              <label>Title (Arabic RTL + Tashkeel supported)<input value={hfTitle} onChange={(e) => setHfTitle(e.target.value)} /></label>
              <label>Subtitle<input value={hfSub} onChange={(e) => setHfSub(e.target.value)} /></label>
              <label>Badge / Label<input value={hfBadge} onChange={(e) => setHfBadge(e.target.value)} /></label>
              <label>Bullet Points / Stats (one per line)<textarea rows={3} value={hfItems} onChange={(e) => setHfItems(e.target.value)} /></label>
              <div className="row-3">
                <label>BG<input type="color" value={hfBg} onChange={(e) => setHfBg(e.target.value)} /></label>
                <label>Primary<input type="color" value={hfPrimary} onChange={(e) => setHfPrimary(e.target.value)} /></label>
                <label>Accent<input type="color" value={hfAccent} onChange={(e) => setHfAccent(e.target.value)} /></label>
              </div>
              <label>Duration (s)<input type="number" min="2" max="60" step="0.5" value={hfDuration} onChange={(e) => setHfDuration(+e.target.value)} /></label>
              <div className="row-2">
                <button className="action-primary" disabled={p.busy} onClick={createOrUpdateHyperFrames}>Live Preview Scene</button>
                <button className="action-accent" disabled={p.busy} onClick={renderHyperFramesToTimeline}>Render MP4 → Timeline</button>
              </div>
              <button
                className="wide"
                disabled={p.busy || !hfCode}
                onClick={async () => {
                  const output = await api.output('mp4');
                  if (!output) return;
                  const dims = p.project.preset === 'portrait' ? { width: 1080, height: 1920 } : p.project.preset === 'square' ? { width: 1080, height: 1080 } : { width: 1920, height: 1080 };
                  await p.onRunJob('render_viral_scene', { html: hfCode, output, ...dims, fps: 30, duration: hfDuration }, (r) => p.onIngestRendered(r, hfTitle || 'Chromium GSAP Scene'));
                }}
              >
                <Sparkles size={12} /> Render Exact HTML/GSAP via Chromium Offscreen (WYSIWYG MP4)
              </button>
              <div className="row-2">
                <button disabled={p.busy} onClick={() => { p.onActiveMotionFolderChange(''); p.onMessage('Ready for new HyperFrames scene'); }}>+ New Scene</button>
                <button disabled={p.busy} onClick={() => void p.onRunJob('hf_list', {}, (rows) => setHfProjects(rows || []))}>Saved Scenes ({hfProjects.length})</button>
              </div>
              {hfProjects.length > 0 && (
                <div className="mini-list">
                  {hfProjects.slice(0, 8).map((pr) => (
                    <button key={pr.folder} onClick={() => p.onActiveMotionFolderChange(pr.folder)}>
                      {pr.name} · v{pr.version} · {pr.duration}s
                    </button>
                  ))}
                </div>
              )}
              <label>AI HyperFrames Scene Prompt (Codex / Claude)
                <textarea rows={2} value={hfBrief} onChange={(e) => setHfBrief(e.target.value)} placeholder="مثال: موشن 15 ثانية يشرح مراحل تطور اللغة..." />
              </label>
              <button
                disabled={p.busy || !hfBrief.trim()}
                onClick={() => {
                  const prov = aiProvider === 'claude' ? 'claude' : 'codex';
                  if (!confirm(`Generate HyperFrames scene using ${prov}?`)) return;
                  void p.onRunJob('hf_ai_generate', { brief: hfBrief, provider: prov, preset: p.project.preset, duration: hfDuration }, (r: any) => {
                    p.onActiveMotionFolderChange(r.folder);
                    p.onSetMotionHtml(r.html);
                    p.onMessage('AI generated HyperFrames scene — previewing live');
                  });
                }}
              >
                Generate Motion Scene with AI
              </button>
            </div>

            <div className="card-section">
              <div className="sec-title"><Sparkles size={13} /> Opus Motion Library (617 Motions · 148 Styles · 97 Transitions · 33 Recipes)</div>
              <div className="row-2">
                <button
                  className="action-primary"
                  disabled={p.busy}
                  onClick={() => void p.onRunJob('opus_catalog', { query: opusQuery, category: opusCat, limit: 80 }, (d) => setOpusData(d))}
                >
                  {opusData ? `Refresh Opus (${opusData.totalCatalog || 617})` : 'Load Opus 617 Motions'}
                </button>
                <button
                  disabled={p.busy || !opusQuery.trim()}
                  onClick={() => void p.onRunJob('opus_suggest', { brief: opusQuery, limit: 15 }, (res: any) => {
                    if (res?.motions) setOpusData((prev: any) => ({ ...(prev || {}), motions: res.motions, totalMatches: res.motions.length }));
                  })}
                >
                  AI Match Brief
                </button>
              </div>
              <div className="row-2">
                <input
                  placeholder="Search 617 motions (title, chart, 3d, hud, glitch...)"
                  value={opusQuery}
                  onChange={(e) => setOpusQuery(e.target.value)}
                />
                <select
                  value={opusCat}
                  onChange={(e) => {
                    setOpusCat(e.target.value);
                    void p.onRunJob('opus_catalog', { query: opusQuery, category: e.target.value, limit: 80 }, (d) => setOpusData(d));
                  }}
                >
                  <option value="all">All 19 Families ({opusData?.totalCatalog || 617})</option>
                  {(opusData?.categories || []).map((c: any) => (
                    <option key={c.name} value={c.name}>{c.name} ({c.count})</option>
                  ))}
                </select>
              </div>
              {opusData?.motions?.length > 0 && (
                <div className="mini-list" style={{ maxHeight: 160, overflowY: 'auto' }}>
                  {opusData.motions.slice(0, 40).map((m: any) => (
                    <button
                      key={m.id}
                      className={opusSelected === m.id ? 'action-primary' : ''}
                      onClick={() => {
                        setOpusSelected(m.id);
                        setOpusFrames(m.durationInFrames || 120);
                        setOpusPropsJson(JSON.stringify(m.props || {}, null, 2));
                      }}
                    >
                      <strong>{m.id}</strong> · {m.category} · {m.durationInFrames || 120}f
                    </button>
                  ))}
                </div>
              )}
              <div className="row-3">
                <label>Motion ID<input dir="ltr" value={opusSelected} onChange={(e) => setOpusSelected(e.target.value)} /></label>
                <label>Format
                  <select value={opusFormat} onChange={(e) => setOpusFormat(e.target.value as any)}>
                    <option value="portrait">9:16 Reels</option>
                    <option value="landscape">16:9 HD</option>
                    <option value="square">1:1 Square</option>
                  </select>
                </label>
                <label>Frames<input type="number" min="30" max="900" step="15" value={opusFrames} onChange={(e) => setOpusFrames(+e.target.value)} /></label>
              </div>
              <label>One-Line Visual Style (148 Styles)
                <select value={opusStyle} onChange={(e) => setOpusStyle(e.target.value)}>
                  <option value="">Default Motion Palette</option>
                  {(opusData?.styles || []).map((st: any) => (
                    <option key={st.id} value={st.id}>{st.name} ({st.family})</option>
                  ))}
                </select>
              </label>
              <label>Motion Props JSON<textarea rows={3} dir="ltr" value={opusPropsJson} onChange={(e) => setOpusPropsJson(e.target.value)} /></label>
              <button
                className="action-accent wide"
                disabled={p.busy || !opusSelected.trim()}
                onClick={async () => {
                  let parsedProps = {};
                  try { parsedProps = JSON.parse(opusPropsJson || '{}'); } catch { p.onMessage('Invalid Opus props JSON'); return; }
                  const output = await api.output('mp4');
                  if (!output) return;
                  await p.onRunJob('opus_render', {
                    motionId: opusSelected,
                    props: parsedProps,
                    format: opusFormat,
                    frames: opusFrames,
                    fps: 30,
                    style: opusStyle,
                    output,
                  }, (r) => p.onIngestRendered(r, `Opus: ${opusSelected}`));
                }}
              >
                <Play size={12} /> Render Opus Motion → Timeline (MP4)
              </button>
              <div className="row-2" style={{ marginTop: 6 }}>
                <select value={opusRecipe} onChange={(e) => setOpusRecipe(e.target.value)}>
                  {(opusData?.recipes?.length ? opusData.recipes : [{ id: 'hero-aurora-night', title: 'hero-aurora-night' }, { id: 'product-launch', title: 'product-launch' }, { id: 'data-story-60s', title: 'data-story-60s' }]).map((rc: any) => (
                    <option key={rc.id} value={rc.id}>{rc.id} ({rc.sceneCount || 1} scenes)</option>
                  ))}
                </select>
                <button
                  disabled={p.busy}
                  onClick={async () => {
                    const output = await api.output('mp4');
                    if (!output) return;
                    await p.onRunJob('opus_recipe_render', { recipeId: opusRecipe, format: opusFormat, style: opusStyle, output }, (r) => p.onIngestRendered(r, `Recipe: ${opusRecipe}`));
                  }}
                >
                  Render Recipe → Timeline
                </button>
              </div>
            </div>

            <div className="card-section">
              <div className="sec-title">Remotion Composition Studio</div>
              <div className="row-2">
                <button
                  disabled={p.busy}
                  onClick={async () => {
                    const folder = await pickOne('folder');
                    if (!folder) return;
                    await p.onRunJob('remotion_inspect', { folder: folder.path }, (info) => setRemotionInfo(info));
                  }}
                >
                  Inspect Remotion Folder
                </button>
                <button
                  disabled={p.busy}
                  onClick={async () => {
                    try {
                      const folder = await pickOne('managed-remotion');
                      if (!folder) return;
                      await p.onRunJob('remotion_inspect', { folder: folder.path }, (info) => setRemotionInfo(info));
                    } catch (e: any) { p.onMessage(e.message); }
                  }}
                >
                  Managed Workspace
                </button>
              </div>
              {remotionInfo && (
                <div className="mini-card">
                  <small>{remotionInfo.licenseNotice}</small>
                  {(remotionInfo.compositions || []).map((c: any) => (
                    <button key={c.id} onClick={() => { setRemEntry(c.entry); setRemComp(c.id); }}>
                      {c.id} ({c.width}x{c.height} · {c.fps}fps)
                    </button>
                  ))}
                </div>
              )}
              <div className="row-2">
                <label>Entry<input value={remEntry} onChange={(e) => setRemEntry(e.target.value)} /></label>
                <label>Composition<input value={remComp} onChange={(e) => setRemComp(e.target.value)} /></label>
              </div>
              <label>Dynamic Props JSON<textarea rows={2} dir="ltr" value={remProps} onChange={(e) => setRemProps(e.target.value)} /></label>
              <button
                disabled={p.busy}
                onClick={async () => {
                  const folder = remotionInfo?.folder ? { path: remotionInfo.folder } : await pickOne('folder');
                  if (!folder) return;
                  let parsedProps = {};
                  try { parsedProps = JSON.parse(remProps || '{}'); } catch { p.onMessage('Invalid props JSON'); return; }
                  const output = await api.output('mp4');
                  if (!output) return;
                  await p.onRunJob('remotion_props_render', { folder: folder.path, entry: remEntry, composition: remComp, props: parsedProps, output }, (r) => p.onIngestRendered(r, remComp));
                }}
              >
                Render Remotion Composition
              </button>
            </div>
          </>
        )}

        {/* 4. AUDIO STUDIO */}
        {p.mode === 'audio' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Volume2 size={13} /> Loudness Target & DSP Chain</div>
              <label>Platform Loudness Preset
                <select
                  value={p.project.audioMaster.platformPreset}
                  onChange={(e) => {
                    const presets: Record<string, any> = {
                      youtube: { targetLufs: -14, truePeak: -1, lra: 11 },
                      broadcast: { targetLufs: -16, truePeak: -1.5, lra: 11 },
                      reels: { targetLufs: -14, truePeak: -1, lra: 9 },
                      therapy: { targetLufs: -18, truePeak: -1.5, lra: 7 },
                      cinema: { targetLufs: -23, truePeak: -2, lra: 15 },
                    };
                    const k = e.target.value as any;
                    p.onPatchProject({ audioMaster: { ...p.project.audioMaster, platformPreset: k, ...(presets[k] || {}) } });
                  }}
                >
                  <option value="youtube">YouTube / Web (-14 LUFS / -1 dBTP)</option>
                  <option value="broadcast">Broadcast / Podcast (-16 LUFS / -1.5 dBTP)</option>
                  <option value="reels">Reels / TikTok (-14 LUFS / -1 dBTP)</option>
                  <option value="therapy">Speech Therapy Clear (-18 LUFS / -1.5 dBTP)</option>
                  <option value="cinema">EBU R128 Cinema (-23 LUFS / -2 dBTP)</option>
                  <option value="custom">Custom Target</option>
                </select>
              </label>
              <div className="row-2">
                <label>Target LUFS<input type="number" step="0.5" min="-30" max="-6" value={p.project.audioMaster.targetLufs} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, platformPreset: 'custom', targetLufs: +e.target.value } })} /></label>
                <label>True Peak (dBTP)<input type="number" step="0.1" min="-6" max="-0.1" value={p.project.audioMaster.truePeak} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, platformPreset: 'custom', truePeak: +e.target.value } })} /></label>
              </div>
              <div className="row-3">
                <label>EQ Low ({p.project.audioMaster.eqLow}dB)<input type="range" min="-12" max="12" step="1" value={p.project.audioMaster.eqLow} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, eqLow: +e.target.value } })} /></label>
                <label>EQ Mid ({p.project.audioMaster.eqMid}dB)<input type="range" min="-12" max="12" step="1" value={p.project.audioMaster.eqMid} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, eqMid: +e.target.value } })} /></label>
                <label>EQ High ({p.project.audioMaster.eqHigh}dB)<input type="range" min="-12" max="12" step="1" value={p.project.audioMaster.eqHigh} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, eqHigh: +e.target.value } })} /></label>
              </div>
              <div className="check-grid">
                <label className="check-row"><input type="checkbox" checked={p.project.audioMaster.noiseReduction} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, noiseReduction: e.target.checked } })} /> Noise Reduction</label>
                <label className="check-row"><input type="checkbox" checked={p.project.audioMaster.echoReduction} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, echoReduction: e.target.checked } })} /> Echo Gate</label>
                <label className="check-row"><input type="checkbox" checked={p.project.audioMaster.deEsser} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, deEsser: e.target.checked } })} /> De-Esser</label>
                <label className="check-row"><input type="checkbox" checked={p.project.audioMaster.compressor} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, compressor: e.target.checked } })} /> Compressor</label>
                <label className="check-row"><input type="checkbox" checked={p.project.audioMaster.ducking} onChange={(e) => p.onPatchProject({ audioMaster: { ...p.project.audioMaster, ducking: e.target.checked } })} /> Music Ducking</label>
              </div>
              <label>Background Music Volume ({Math.round(p.project.music_volume * 100)}%)
                <input type="range" min="0" max="1" step="0.02" value={p.project.music_volume} onChange={(e) => p.onPatchProject({ music_volume: +e.target.value })} />
              </label>
              <button disabled={p.busy} onClick={async () => { const a = await pickOne('audio'); if (a) p.onPatchProject({ music: a.path }); }}>Attach Background Music</button>
            </div>

            <div className="card-section">
              <div className="sec-title">ElevenLabs Official Narration</div>
              <label>Voice ID<input value={voiceId} onChange={(e) => setVoiceId(e.target.value)} placeholder="Official ElevenLabs Voice ID" /></label>
              <input value={voiceQuery} onChange={e=>setVoiceQuery(e.target.value)} placeholder="Search your available ElevenLabs voices"/>
              <button disabled={p.busy} onClick={()=>void p.onRunJob('eleven_voice_library',{query:voiceQuery},(r:any)=>setVoiceLibrary(r.voices||[]))}>{tr('عرض أصوات الحساب','Browse account voices')}</button>
              {voiceLibrary.length>0&&<select value={voiceId} onChange={e=>{setVoiceId(e.target.value);setDirectorVoice(e.target.value);}}><option value="">Select narrator</option>{voiceLibrary.map(v=><option key={v.id} value={v.id}>{v.name} · {v.category}</option>)}</select>}
              <label>Narration Script<textarea rows={3} value={voiceText} onChange={(e) => setVoiceText(e.target.value)} /></label>
              <div className="row-2">
                <button disabled={p.busy} onClick={() => { if (confirm('Launch official ElevenLabs CLI login?')) void p.onRunJob('eleven_login', {}); }}>Official CLI Login</button>
                <button
                  className="action-primary"
                  disabled={p.busy || !voiceId.trim() || !voiceText.trim()}
                  onClick={async () => {
                    if (!confirm('Generate narration via ElevenLabs (consumes voice credits)?')) return;
                    const output = await api.output('mp3');
                    if (!output) return;
                    await p.onRunJob('voice', { voice: voiceId, text: voiceText, output }, (r: any) => {
                      if (r?.output) p.onIngestAudio(r);
                    });
                  }}
                >
                  Generate Voice MP3
                </button>
              </div>
              <details><summary>{tr('تصميم صوت شخصية جديد','Design an original character voice')}</summary>
                <textarea value={voiceDesc} maxLength={1000} onChange={e=>{setVoiceDesc(e.target.value);setVoiceDesign(null);}} placeholder="Original voice: age, accent, warmth, delivery (no impersonation)"/>
                <textarea value={voicePreviewText} maxLength={1000} onChange={e=>{setVoicePreviewText(e.target.value);setVoiceDesign(null);}} placeholder="Public sample script, 100–1000 characters"/>
                <button disabled={p.busy||voiceDesc.trim().length<20||voicePreviewText.trim().length<100} onClick={()=>{if(confirm('Generate original voice previews with ElevenLabs? Uses account credits.')){setVoiceDesign(null);void p.onRunJob('eleven_voice_design',{description:voiceDesc,previewText:voicePreviewText,approved:true},setVoiceDesign);}}}>Generate voice previews</button>
                {voiceDesign&&<><input value={voiceName} onChange={e=>setVoiceName(e.target.value)} placeholder="Name your new voice"/>
                  {voiceDesign.previews.map((v:any,i:number)=><div key={v.id}><small>Preview {i+1}</small><audio controls preload="none" src={v.media?.url}/><button disabled={p.busy||!voiceName.trim()} onClick={()=>{if(confirm('Save this selected preview as a voice in your ElevenLabs account?'))void p.onRunJob('eleven_voice_save',{folder:voiceDesign.folder,voiceId:v.id,name:voiceName,approved:true},(r:any)=>{setVoiceId(r.id);setDirectorVoice(r.id);setVoiceDesign(null);p.onMessage('Voice saved and selected as narrator.');});}}>Save & select voice</button></div>)}
                </>}
              </details>
              <label>Optional Encrypted API Key<input type="password" value={voiceSecret} onChange={(e) => setVoiceSecret(e.target.value)} /></label>
              <button onClick={async () => { await api.saveKey(voiceSecret); setVoiceSecret(''); setKeyStatus(await api.keyStatus()); }}>Save / Clear Encrypted Key</button>
              {keyStatus && <small>Configured: {String(keyStatus.configured)} · OS Encryption: {String(keyStatus.encrypted)}</small>}
            </div>

            <div className="card-section">
              <div className="sec-title"><Sparkles size={13} /> Studio SFX & 99Sounds Loops Library (28 Built-in + 614 Indexed WAVs)</div>
              <div className="row-2">
                <button
                  className="action-primary"
                  disabled={p.busy}
                  onClick={() => void p.onRunJob('sfx_browse', { query: sfxQuery, category: sfxCat, packId: sfxPack, limit: 120 }, (res) => { setSfxBrowse(res); setSfxList(res?.items || []); })}
                >
                  {sfxBrowse ? `Refresh (${sfxBrowse.totalMatches} sounds)` : 'Browse SFX & 99Sounds'}
                </button>
                <button
                  disabled={p.busy}
                  onClick={async () => {
                    const dir = await pickOne('folder');
                    if (!dir) return;
                    await p.onRunJob('sfx_pack_register', { folder: dir.path, name: dir.name }, () => {
                      void p.onRunJob('sfx_browse', { query: sfxQuery, category: 'all', packId: 'all', limit: 120 }, (res) => { setSfxBrowse(res); setSfxList(res?.items || []); });
                    });
                  }}
                >
                  + Mount SFX Pack Folder
                </button>
              </div>
              <div className="row-2">
                <input
                  placeholder="Search impact, riser, 120BPM, piano, vocal..."
                  value={sfxQuery}
                  onChange={(e) => setSfxQuery(e.target.value)}
                />
                <select
                  value={sfxCat}
                  onChange={(e) => {
                    setSfxCat(e.target.value);
                    void p.onRunJob('sfx_browse', { query: sfxQuery, category: e.target.value, packId: sfxPack, limit: 120 }, (res) => { setSfxBrowse(res); setSfxList(res?.items || []); });
                  }}
                >
                  <option value="all">All Categories</option>
                  {(sfxBrowse?.categories || []).map((c: any) => (
                    <option key={c.name} value={c.name}>{c.name} ({c.count})</option>
                  ))}
                </select>
              </div>
              <button
                className="action-accent wide"
                disabled={p.busy || !clip}
                onClick={async () => {
                  const out = await api.output('mp4');
                  if (!out || !clip) return;
                  await p.onRunJob('auto_sfx', {
                    source: clip.path,
                    output: out,
                    musicBed: viralMusicBed,
                    musicVolume: 0.16,
                    events: [
                      { sfx: '99s_impact_01', time: 0.05, volume: 0.65 },
                      { sfx: 'pop_bubble', time: 0.8, volume: 0.45 },
                      { sfx: '99s_riser_cinematic', time: Math.max(0.2, (clip.end - clip.start) * 0.45), volume: 0.5 },
                    ],
                  }, (r) => p.onIngestRendered(r, 'Auto-SFX 99Sounds Mix'));
                }}
              >
                Apply 99Sounds Auto-SFX + Music Loop to Selected Clip
              </button>
              {sfxList.length > 0 && (
                <div className="mini-list" style={{ maxHeight: 220, overflowY: 'auto' }}>
                  {sfxList.slice(0, 60).map((s: any) => (
                    <div key={`${s.id}-${s.path}`} className="mini-card">
                      <strong>{p.lang === 'ar' && s.nameAr ? s.nameAr : s.name}</strong>
                      <small>
                        {s.category}
                        {s.bpm ? ` · ${s.bpm} BPM` : ''}
                        {s.key ? ` · ${s.key}` : ''}
                        {s.pack ? ` · ${s.pack}` : ''}
                      </small>
                      <div className="eng-actions">
                        {s.url && (
                          <button
                            onClick={() => {
                              if (playingSfxUrl === s.url) {
                                sfxPlayer.pause();
                                setPlayingSfxUrl('');
                              } else {
                                sfxPlayer.src = s.url;
                                void sfxPlayer.play();
                                setPlayingSfxUrl(s.url);
                                sfxPlayer.onended = () => setPlayingSfxUrl('');
                              }
                            }}
                          >
                            {playingSfxUrl === s.url ? 'Stop' : 'Preview'}
                          </button>
                        )}
                        <button onClick={() => { p.onPatchProject({ music: s.path }); setViralMusicBed(s.path); p.onMessage(`Attached "${s.name}" as Music / SFX Bed`); }}>
                          Use as Music Bed
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}

        {/* 5. COLOR GRADING */}
        {p.mode === 'color' && (
          <div className="card-section">
            <div className="sec-title"><Palette size={13} /> Non-Destructive Color Grading & LUTs</div>
            <label className="check-row">
              <input type="checkbox" checked={p.project.colorGrade.enabled} onChange={(e) => p.onPatchProject({ colorGrade: { ...p.project.colorGrade, enabled: e.target.checked } })} />
              Enable Color Grading Pipeline
            </label>
            <div className="row-2">
              <button onClick={() => applyColorPreset('clean')}>Manarah Clean</button>
              <button onClick={() => applyColorPreset('warm')}>Warm Edu</button>
              <button onClick={() => applyColorPreset('cinema')}>Cinematic</button>
              <button onClick={() => applyColorPreset('clinical')}>Clinical</button>
            </div>
            {(
              [
                ['brightness', 'Brightness', -0.4, 0.4, 0.02],
                ['contrast', 'Contrast', 0.6, 1.8, 0.02],
                ['saturation', 'Saturation', 0, 2.2, 0.04],
                ['gamma', 'Gamma', 0.6, 1.8, 0.02],
                ['temperature', 'Temperature', -0.4, 0.4, 0.02],
                ['tint', 'Tint', -0.4, 0.4, 0.02],
                ['vignette', 'Vignette', 0, 1, 0.05],
              ] as const
            ).map(([k, lbl, lo, hi, st]) => (
              <label key={k}>
                {lbl} ({Number((p.project.colorGrade as any)[k]).toFixed(2)})
                <input
                  type="range"
                  min={lo}
                  max={hi}
                  step={st}
                  value={(p.project.colorGrade as any)[k]}
                  onChange={(e) => p.onPatchProject({ colorGrade: { ...p.project.colorGrade, enabled: true, [k]: +e.target.value } })}
                />
              </label>
            ))}
            <div className="row-2">
              <button disabled={p.busy} onClick={async () => { const f = await pickOne('lut'); if (f) p.onPatchProject({ colorGrade: { ...p.project.colorGrade, enabled: true, lutPath: f.path } }); }}>
                Load .CUBE 3D LUT
              </button>
              <button onClick={() => applyColorPreset('reset')}>Reset Grade</button>
            </div>
            {p.project.colorGrade.lutPath && <small>LUT: {p.project.colorGrade.lutPath.split(/[\\/]/).pop()}</small>}
          </div>
        )}

        {/* 6. VFX & ENHANCEMENT */}
        {p.mode === 'vfx' && (
          <div className="card-section">
            <div className="sec-title">VFX & Neural Enhancement</div>
            <div className="btn-stack">
              <button disabled={p.busy || !clip} onClick={async () => { const out = await api.output('mp4'); if (out && clip) await p.onRunJob('vfx_pro', { source: clip.path, output: out, operation: 'vidstab', params: { shakiness: 5, smoothing: 10 } }, (r) => p.onIngestRendered(r, 'Stabilized')); }}>
                Two-Pass VidStab Stabilization
              </button>
              <button disabled={p.busy || !clip} onClick={async () => { const out = await api.output('mp4'); if (out && clip) await p.onRunJob('vfx_pro', { source: clip.path, output: out, operation: 'chromakey', params: { color: '00FF00', bgColor: '0E1B2A' } }, (r) => p.onIngestRendered(r, 'ChromaKey')); }}>
                Green Screen Chroma Key
              </button>
              <button disabled={p.busy || !clip} onClick={async () => { const out = await api.output('mp4'); if (out && clip) await p.onRunJob('vfx_pro', { source: clip.path, output: out, operation: 'blur_bg_mask' }, (r) => p.onIngestRendered(r, 'Spotlight Mask')); }}>
                Focus Spotlight Blur Mask
              </button>
              <button disabled={p.busy || !clip} onClick={async () => { const out = await api.output('mp4'); if (out && clip) await p.onRunJob('effect', { source: clip.path, output: out, effect: 'denoise' }, (r) => p.onIngestRendered(r, 'Denoised')); }}>
                Video Noise Removal (hqdn3d)
              </button>
              <button disabled={p.busy || !clip} onClick={async () => { const out = await api.output('mp4'); if (out && clip) await p.onRunJob('effect', { source: clip.path, output: out, effect: 'smooth60' }, (r) => p.onIngestRendered(r, '60fps')); }}>
                60fps Frame Interpolation (Optical)
              </button>
              <hr className="sep" />
              <small>External Neural VFX Adapters (Trusted Installed Executables)</small>
              {(['esrgan', 'rife', 'deepfilter'] as const).map((k) => (
                <button
                  key={k}
                  disabled={p.busy || !clip}
                  onClick={async () => {
                    const exe = await pickOne('exe');
                    if (!exe || !clip || !confirm(`Run local ${k} binary?`)) return;
                    const out = await api.output('mp4');
                    if (out) await p.onRunJob('neural', { source: clip.path, executable: exe.path, output: out, kind: k }, (r) => p.onIngestRendered(r, k.toUpperCase()));
                  }}
                >
                  Run {k.toUpperCase()} Neural Engine
                </button>
              ))}
            </div>
          </div>
        )}

        {/* 7. CHARACTER STUDIO PRO */}
        {p.mode === 'character' && (
          <div className="card-section">
            <div className="sec-title"><UserCircle2 size={13} /> Character Animation Studio PRO</div>
            <label>Character Name<input value={charProfile.name} onChange={(e) => setCharProfile({ ...charProfile, name: e.target.value })} /></label>
            <label>Identity & Consistency<textarea rows={2} value={charProfile.identity} onChange={(e) => setCharProfile({ ...charProfile, identity: e.target.value })} /></label>
            <label>Clothing / Style<input value={charProfile.clothing} onChange={(e) => setCharProfile({ ...charProfile, clothing: e.target.value })} /></label>
            <div className="row-2">
              <button disabled={p.busy} onClick={async () => { const a = await pickOne('image'); if (a) setCharProfile({ ...charProfile, reference: a.path }); }}>Reference / Neutral</button>
              <button disabled={p.busy} onClick={async () => { const a = await pickOne('image'); if (a) setCharProfile({ ...charProfile, expression: a.path }); }}>Speaking Expression</button>
            </div>
            <div className="row-2">
              <button disabled={p.busy || !charProfile.reference} onClick={() => void p.onRunJob('character_pro_save', { profile: charProfile }, () => p.onMessage('Character saved to Library PRO'))}>Save Character</button>
              <button disabled={p.busy} onClick={() => void p.onRunJob('character_pro_list', {}, (rows) => setCharList(rows || []))}>Library ({charList.length})</button>
            </div>
            {charList.map((c) => (
              <button key={c.name} className="mini-card" onClick={() => setCharProfile(c)}>
                {c.name} (v{c.version})
              </button>
            ))}
            <button disabled={p.busy} onClick={async () => { const a = await pickOne('audio'); if (a) setCharAudio(a.path); }}>Select Dialogue Audio {charAudio ? '✓' : ''}</button>
            <button
              className="action-primary wide"
              disabled={p.busy || !charProfile.reference || !charProfile.expression || !charAudio}
              onClick={async () => {
                const out = await api.output('mp4');
                if (!out) return;
                await p.onRunJob('character_animate_pro', { reference: charProfile.reference, expression: charProfile.expression, audio: charAudio, output: out, preset: p.project.preset }, (r) => p.onIngestRendered(r, charProfile.name));
              }}
            >
              Render 2D Layered Breathing & Talking Shot
            </button>
            <hr className="sep" />
            <small>3D & Neural Character Engines (Hunyuan3D / Blender / MuseTalk / ComfyUI)</small>
            <div className="btn-stack">
              <button disabled={p.busy || !charProfile.reference} onClick={async () => { if (!confirm('Generate GLB mesh via local Hunyuan3D API (127.0.0.1:8081)?')) return; const out = await api.output('glb'); if (out) await p.onRunJob('mesh_generate', { reference: charProfile.reference, output: out, texture: true }, (r: any) => setMeshAsset(r.media || null)); }}>
                Hunyuan3D: Image → GLB Mesh
              </button>
              <button disabled={p.busy} onClick={async () => { const glb = meshAsset || await pickOne('glb'); if (!glb) return; const out = await api.output('mp4'); if (out) await p.onRunJob('mesh_render', { source: glb.path, output: out }, (r) => p.onIngestRendered(r, 'Blender 3D')); }}>
                Blender: Render GLB 3D Turntable
              </button>
              <button disabled={p.busy || !charAudio} onClick={async () => { const face = await pickOne('face'); const dir = await pickOne('folder'); const exe = await pickOne('exe'); if (!face || !dir || !exe || !confirm('Run local MuseTalk v1.5 neural lip-sync?')) return; const out = await api.output('mp4'); if (out) await p.onRunJob('muse_lipsync', { reference: face.path, audio: charAudio, folder: dir.path, executable: exe.path, output: out }, (r) => p.onIngestRendered(r, 'MuseTalk')); }}>
                MuseTalk v1.5 Neural Lip-Sync
              </button>
              <label>ComfyUI Action Prompt<input value={charPrompt} onChange={(e) => setCharPrompt(e.target.value)} /></label>
              <button disabled={p.busy || !charProfile.reference || !charPrompt} onClick={async () => { const wf = await pickOne('json'); if (!wf || !confirm('Run ComfyUI reference workflow?')) return; const out = await api.output('mp4'); if (out) await p.onRunJob('character_generate', { reference: charProfile.reference, workflow: wf.path, prompt: charPrompt, output: out }, (r) => p.onIngestRendered(r, 'ComfyUI Char')); }}>
                ComfyUI Character Video
              </button>
            </div>
          </div>
        )}

        {/* 8. CAPTIONS */}
        {p.mode === 'captions' && (
          <div className="card-section">
            <div className="sec-title"><Captions size={13} /> Arabic RTL Captions & ASR</div>
            <div className="btn-stack">
              <button disabled={p.busy} onClick={async () => { const path = p.project.subtitles || (await pickOne('srt'))?.path; if (path) await p.onRunJob('captions_read', { path }, (rows) => setCaptionRows(rows || [])); }}>Load / Edit SRT</button>
              <button disabled={p.busy || !total} onClick={async () => { if (!confirm('Transcribe edited timeline locally with Faster-Whisper?')) return; const out = await api.output('srt'); if (out) await p.onRunJob('captions_project', { project: p.project, output: out }, () => p.onPatchProject({ subtitles: out })); }}>Transcribe Timeline (Arabic ASR)</button>
              <button disabled={p.busy || !clip} onClick={async () => { const srt = await pickOne('srt'); if (!srt) return; const out = await api.output('srt'); if (out) await p.onRunJob('captions_retime', { path: srt.path, ranges: p.project.clips.map((c) => [c.start, c.end]), output: out }, () => p.onPatchProject({ subtitles: out })); }}>Retime SRT to Timeline Cuts</button>
            </div>
            {captionRows.slice(0, 80).map((row, idx) => (
              <div key={idx} className="mini-card">
                <div className="row-2">
                  <input type="number" step="0.1" value={row.start} onChange={(e) => setCaptionRows((r) => r.map((x, j) => (j === idx ? { ...x, start: +e.target.value } : x)))} />
                  <input type="number" step="0.1" value={row.end} onChange={(e) => setCaptionRows((r) => r.map((x, j) => (j === idx ? { ...x, end: +e.target.value } : x)))} />
                </div>
                <textarea rows={2} value={row.text} onChange={(e) => setCaptionRows((r) => r.map((x, j) => (j === idx ? { ...x, text: e.target.value } : x)))} />
              </div>
            ))}
            <div className="row-2">
              <button onClick={() => setCaptionRows((r) => [...r, { start: 0, end: 2, text: 'نص عربي جديد' }])}>+ Add Cue</button>
              <button className="action-primary" disabled={p.busy || !captionRows.length} onClick={async () => { const out = await api.output('srt'); if (out) await p.onRunJob('captions_save', { cues: captionRows, output: out }, () => p.onPatchProject({ subtitles: out })); }}>Save & Attach SRT</button>
            </div>
          </div>
        )}

        {/* 9. SHORTS & VIRAL REELS STUDIO PRO */}
        {p.mode === 'shorts' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Sparkles size={13} /> Viral Reels Pro Engine (GSAP + Cairo Fonts + Viral Transitions + Auto SFX)</div>
              <label>After-Effects-Grade Reels Template
                <select value={viralTpl} onChange={(e) => setViralTpl(e.target.value)}>
                  <option value="reels-hook-punch">🔥 هوك ريلز ناري (GSAP + جزيئات Bokeh)</option>
                  <option value="reels-big-stat">📊 عداد إحصائي سينمائي (دائرة SVG متحركة)</option>
                  <option value="reels-3-secrets">💎 بطاقات ٣ أسرار ثلاثية الأبعاد (Glass)</option>
                  <option value="reels-split-compare">⚡ مقارنة صح / خطأ العصرية (VS)</option>
                  <option value="reels-kinetic-arabic">✨ تايبوجرافي عربي حركي سريع (Kinetic)</option>
                  <option value="reels-speech-pro">🗣️ بطاقة نطق وتخاطب فاخرة بالتشكيل</option>
                </select>
              </label>
              <label>Badge<input value={viralBadge} onChange={(e) => setViralBadge(e.target.value)} /></label>
              <label>Main Arabic Hook / Title<input value={viralTitle} onChange={(e) => setViralTitle(e.target.value)} /></label>
              <label>Subtitle / CTA<input value={viralSub} onChange={(e) => setViralSub(e.target.value)} /></label>
              <div className="row-2">
                <label>Big Stat / Letter<input value={viralMetric} onChange={(e) => setViralMetric(e.target.value)} /></label>
                <label>Word-by-Word Captions
                  <select value={viralCapStyle} onChange={(e) => setViralCapStyle(e.target.value as any)}>
                    <option value="hormozi-gold">Hormozi Gold Pop</option>
                    <option value="manarah-teal">Manarah Modern Teal</option>
                    <option value="neon-cyber">Neon Cyber Glow</option>
                    <option value="minimal-edu">Minimal Educational</option>
                  </select>
                </label>
              </div>
              <label>Reels Music Bed (Manarah + 99Sounds Studio Pack)
                <select value={viralMusicBed} onChange={(e) => setViralMusicBed(e.target.value)}>
                  <option value="99s_loop_hiphop">99Sounds Hip-Hop Reels Beat (98 BPM)</option>
                  <option value="99s_loop_edm_100">99Sounds EDM Reels Beat (100 BPM)</option>
                  <option value="99s_loop_house_124">99Sounds Modern House Beat (124 BPM)</option>
                  <option value="99s_loop_piano">99Sounds Cinematic Piano Loop (120 BPM)</option>
                  <option value="99s_loop_guitar">99Sounds Bass Guitar Groove (120 BPM)</option>
                  <option value="99s_loop_vocal">99Sounds Soul Vocals Loop (140 BPM)</option>
                  <option value="ambient_reels_beat">Manarah Minimal Reels Beat (120 BPM)</option>
                  <option value="ambient_edu_pad">Manarah Warm Educational Pad</option>
                  <option value="none">No Music Bed</option>
                </select>
              </label>
              <div className="check-grid">
                <label className="check-row"><input type="checkbox" checked={viralAutoSfx} onChange={(e) => setViralAutoSfx(e.target.checked)} /> Auto SFX (Whoosh/Pop/Boom/Glitch)</label>
                <label className="check-row"><input type="checkbox" checked={viralGrain} onChange={(e) => setViralGrain(e.target.checked)} /> Cinema Film Grain</label>
              </div>
              <div className="row-2">
                <button
                  disabled={p.busy}
                  onClick={() =>
                    void p.onRunJob('viral_scene_html', {
                      templateId: viralTpl,
                      width: 1080,
                      height: 1920,
                      duration: 3.8,
                      props: { badge: viralBadge, title: viralTitle, subtitle: viralSub, metric: viralMetric },
                    }, (r: any) => { if (r?.html) p.onSetMotionHtml(r.html); })
                  }
                >
                  Live GSAP Preview
                </button>
                <button
                  className="action-primary"
                  disabled={p.busy}
                  onClick={async () => {
                    const output = await api.output('mp4');
                    if (!output) return;
                    await p.onRunJob('render_viral_scene', {
                      templateId: viralTpl,
                      width: 1080,
                      height: 1920,
                      fps: 30,
                      duration: 3.8,
                      output,
                      props: { badge: viralBadge, title: viralTitle, subtitle: viralSub, metric: viralMetric },
                    }, (r) => p.onIngestRendered(r, 'Viral GSAP Scene'));
                  }}
                >
                  Render 9:16 Scene
                </button>
              </div>
              <button
                className="action-accent wide"
                disabled={p.busy}
                onClick={async () => {
                  const output = await api.output('mp4');
                  if (!output) return;
                  await p.onRunJob('produce_viral_reel', {
                    output,
                    width: 1080,
                    height: 1920,
                    fps: 30,
                    captionStyle: viralCapStyle,
                    transitions: ['zoom_punch', 'whip_pan_left', 'rgb_glitch'],
                    musicBed: viralMusicBed,
                    musicVolume: 0.15,
                    autoSfx: viralAutoSfx,
                    filmGrain: viralGrain,
                    captions: [
                      { start: 0.25, end: 3.2, text: viralTitle },
                      { start: 3.5, end: 6.5, text: viralSub },
                      { start: 6.8, end: 9.8, text: 'طبّق هذه الخطوات اليوم مع منصة منارة' },
                    ],
                    scenes: [
                      { templateId: viralTpl, duration: 3.5, props: { badge: viralBadge, title: viralTitle, subtitle: viralSub, metric: viralMetric } },
                      { templateId: 'reels-split-compare', duration: 3.5, props: { badge: 'الفرق الذهبي', title: 'لا تسأل.. بل علّق!', subtitle: 'أقوى قاعدة في تنمية اللغة' } },
                      { templateId: 'reels-big-stat', duration: 3.5, props: { badge: 'نتيجة مثبتة', title: 'تقدّم ملحوظ خلال ١٢ أسبوعاً', metric: viralMetric } },
                    ],
                  }, (r) => p.onIngestRendered(r, 'Viral Pro Reel'));
                }}
              >
                <Play size={13} /> Produce Full 3-Scene Viral Reel (Transitions + SFX + Word Captions)
              </button>
            </div>

            <div className="card-section">
              <div className="sec-title"><Scissors size={13} /> Long Video → Vertical Shorts Clipper</div>
              <div className="row-2">
                <button disabled={p.busy} onClick={async () => { const a = await pickOne('video'); if (a) setShortSrc(a); }}>Long Video {shortSrc ? '✓' : ''}</button>
                <button disabled={p.busy} onClick={async () => { const a = await pickOne('srt'); if (a) setShortSrt(a); }}>Matching SRT {shortSrt ? '✓' : ''}</button>
              </div>
              <div className="row-2">
                <label>Aspect Ratio
                  <select value={shortPreset} onChange={(e) => setShortPreset(e.target.value as any)}>
                    <option value="portrait">9:16 Reels / Shorts</option>
                    <option value="square">1:1 Square</option>
                    <option value="social_4_5">4:5 Feed</option>
                  </select>
                </label>
                <label>Reframe Focus ({shortFocus})<input type="range" min="0" max="1" step="0.05" value={shortFocus} onChange={(e) => setShortFocus(+e.target.value)} /></label>
              </div>
              <button className="action-primary wide" disabled={p.busy || !shortSrc || !shortSrt} onClick={() => void p.onRunJob('shorts_candidates', { source: shortSrc!.path, subtitles: shortSrt!.path }, (r) => setShortRows(r || []))}>
                Extract Hook & Highlight Candidates
              </button>
              {shortRows.map((row, idx) => (
                <div key={idx} className="mini-card">
                  <strong>{row.start}s – {row.end}s (Score {row.score})</strong>
                  <small>{row.preview}</small>
                  <button
                    disabled={p.busy}
                    onClick={async () => {
                      const out = await api.output('mp4');
                      if (!out || !shortSrc) return;
                      await p.onRunJob('shorts_export_pro', { source: shortSrc.path, subtitles: shortSrt?.path, start: row.start, end: row.end, preset: shortPreset, focus: shortFocus, brandTitle: p.project.title || 'منارة', output: out }, (r) => p.onIngestRendered(r, `Short ${idx + 1}`));
                    }}
                  >
                    Export Animated Arabic Short
                  </button>
                </div>
              ))}
            </div>
          </>
        )}

        {/* 10. RENDERING & SELF-IMPROVING QUALITY ENGINE */}
        {p.mode === 'rendering' && (
          <div className="card-section">
            <div className="sec-title"><Play size={13} /> Render, Hardware Encode & Self-Improving Quality</div>
            <label>Hardware / Software Encoder
              <select value={encoder} onChange={(e) => setEncoder(e.target.value)}>
                <option value="libx264">CPU libx264 (Universal)</option>
                <option value="h264_qsv">Intel Quick Sync (h264_qsv)</option>
                <option value="h264_nvenc">NVIDIA NVENC (h264_nvenc)</option>
                <option value="h264_amf">AMD AMF (h264_amf)</option>
              </select>
            </label>
            <label>Quality Platform Target
              <select value={qualityPlatform} onChange={(e) => setQualityPlatform(e.target.value as any)}>
                <option value="youtube">YouTube (-14 LUFS)</option>
                <option value="broadcast">Broadcast (-16 LUFS)</option>
                <option value="reels">Reels / Shorts (-14 LUFS)</option>
                <option value="therapy">Speech Therapy (-18 LUFS)</option>
              </select>
            </label>
            <div className="btn-stack">
              <button
                className="action-primary"
                disabled={p.busy || !total}
                onClick={async () => {
                  const output = await api.output('mp4');
                  if (!output) return;
                  await p.onRunJob('render_v2', { project: p.project, output, encoder }, (r) => p.onIngestRendered(r, 'Final Export'));
                }}
              >
                Export Universal Timeline v2 (MP4)
              </button>
              <button
                className="action-accent"
                disabled={p.busy || !total}
                onClick={async () => {
                  const output = await api.output('mp4');
                  if (!output) return;
                  await p.onRunJob('self_improve_quality', { project: p.project, output, platformPreset: qualityPlatform, maxRepairs: 1, encoder }, (r) => p.onIngestRendered(r, 'QC Verified'));
                }}
              >
                Self-Improving Render → QC → Repair → VMAF Compare
              </button>
              <button disabled={p.busy || !total} onClick={async () => {
                const outputs: any[] = [];
                for (const pr of ['landscape', 'portrait', 'square']) {
                  const o = await api.output('mp4');
                  if (!o) return;
                  outputs.push({ preset: pr, output: o });
                }
                await p.onRunJob('batch', { project: p.project, outputs });
              }}>
                Batch Export (16:9 + 9:16 + 1:1)
              </button>
              <button disabled={p.busy} onClick={() => void p.onRunJob('encoders', {})}>Probe Real Hardware Encoders (NVENC / QSV / AMF)</button>
            </div>
          </div>
        )}

        {/* 11. SMART ENGINE MANAGER & HARDWARE PROFILER */}
        {p.mode === 'engines' && (
          <>
            <div className="card-section">
              <div className="sec-title"><Cpu size={13} /> Hardware Profiler & Model Advisor</div>
              <button className="action-primary wide" disabled={p.busy} onClick={() => void p.onRunJob('hardware_profile', { probeEncoders: true }, (h) => setHwProfile(h))}>
                <RefreshCw size={12} /> Scan CPU, RAM, GPU, Disk & Encoders
              </button>
              {hwProfile && (
                <div className="hw-grid">
                  <div><strong>CPU:</strong> {hwProfile.cpu} ({hwProfile.logicalCores} threads)</div>
                  <div><strong>RAM:</strong> {hwProfile.ramGb} GB · <strong>Free Disk:</strong> {hwProfile.freeDiskGb} GB</div>
                  <div><strong>GPU:</strong> {hwProfile.gpus?.[0]?.name || 'Integrated'} ({hwProfile.maxVramGb} GB)</div>
                  <div><strong>Best Encoder:</strong> {hwProfile.recommendations?.recommendedEncoder}</div>
                  <div><strong>Speech ASR:</strong> {hwProfile.recommendations?.speechModel}</div>
                  <div><strong>Gen Video:</strong> {hwProfile.recommendations?.generativeVideo}</div>
                </div>
              )}
            </div>

            <div className="card-section">
              <div className="sec-title"><HardDrive size={13} /> Smart Engine Manager {engineMgr ? `(${engineMgr.freeDiskGb} GB free)` : ''}</div>
              <div className="row-2">
                <button disabled={p.busy} onClick={() => void p.onRunJob('engine_manager', {}, (m) => setEngineMgr(m))}>Refresh Inventory</button>
                <button disabled={p.busy} onClick={() => { if (confirm('Install missing Core prerequisites via WinGet (existing tools skipped)?')) void p.onRunJob('engine_setup', { core: true }); }}>Install Missing Core</button>
              </div>
              <div className="row-2">
                <button disabled={p.busy} onClick={() => { if (confirm('Install missing AI & Motion CLIs (Codex/Claude/Antigravity/ElevenLabs/HyperFrames/Remotion)?')) void p.onRunJob('engine_setup', { core: true, tools: true }); }}>Install AI & Motion Tools</button>
                <button disabled={p.busy} onClick={() => { if (confirm('Install isolated Faster-Whisper Arabic speech runtime (~480 MB)?')) void p.onRunJob('speech_install', {}); }}>Install Speech ASR</button>
              </div>

              {engineMgr?.engines && (
                <div className="engine-list">
                  {engineMgr.engines.map((eng: any) => (
                    <div key={eng.id} className="engine-row">
                      <div className="eng-head">
                        <strong>{eng.name}</strong>
                        <span className={'eng-badge st-' + eng.status}>
                          {eng.status === 'ready' ? <CheckCircle2 size={11} /> : <AlertTriangle size={11} />} {eng.status}
                        </span>
                      </div>
                      <small>{eng.category}{eng.estimatedDownloadMB>0?' · ~'+eng.estimatedDownloadMB+' MB':''} · {eng.license}</small>
                      <small className="muted">{eng.note}</small>
                      <div className="eng-actions">
                        {eng.installKind === 'eleven_login' && eng.status === 'login_required' && (
                          <button className="action-primary" disabled={p.busy} onClick={() => { if (confirm('Open official ElevenLabs OAuth login in browser?')) void p.onRunJob('eleven_login', {}, () => void p.onRunJob('engine_manager', {}, (m) => setEngineMgr(m))); }}>
                            Sign In (OAuth)
                          </button>
                        )}
                        {eng.installKind === 'agy_login' && eng.status !== 'missing' && <>
                          <button className="action-primary" disabled={p.busy} onClick={() => { if (confirm('Open official Antigravity CLI terminal to sign in with Google?')) void p.onRunJob('agy_login', {}, () => p.onMessage('Antigravity opened — sign in, then Test Connection.')); }}>Sign In (Google)</button>
                          <button disabled={p.busy} onClick={() => { if (confirm('Run one small Antigravity task to verify your account? This uses your normal quota.')) void p.onRunJob('agy_test', {}, (r:any) => {
                            if (r?.ready) { setEngineMgr((m:any)=>m?{...m,engines:m.engines.map((e:any)=>e.id==='agy'?{...e,status:'ready',note:r.message}:e)}:m);p.onMessage(r.message); }
                          }); }}>Test Connection</button>
                        </>}
                        {eng.installKind === 'agy_login' && eng.status === 'missing' && <button disabled={p.busy} onClick={() => { if(confirm('Install missing official AI & Motion tools, including Antigravity CLI?')) void p.onRunJob('engine_setup',{core:true,tools:true}); }}>Install AI Tools</button>}
                        <button
                          disabled={p.busy}
                          onClick={async () => {
                            const f = await pickOne('exe');
                            if (!f) return;
                            await p.onRunJob('engine_custom_path', { engineId: eng.id, path: f.path }, () => void p.onRunJob('engine_manager', {}, (m) => setEngineMgr(m)));
                          }}
                        >
                          Custom Path
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <hr className="sep" />
              <div className="sec-title">OpenMontage & WeftCut MCP Bridge</div>
              <div className="row-2">
                <button disabled={p.busy} onClick={async () => { const d = await pickOne('folder'); if (d) await p.onRunJob('openmontage', { folder: d.path, agent: 'codex' }); }}>OpenMontage</button>
                <button disabled={p.busy} onClick={async () => { const e = await pickOne('exe'); if (e) await p.onRunJob('mcp_list', { executable: e.path }); }}>WeftCut MCP List</button>
              </div>
              <div className="row-2">
                <input placeholder="MCP Tool Name" value={mcpName} onChange={(e) => setMcpName(e.target.value)} />
                <input placeholder='{"arg":"val"}' value={mcpArgs} onChange={(e) => setMcpArgs(e.target.value)} />
              </div>
              <button disabled={p.busy || !mcpName} onClick={async () => { const e = await pickOne('exe'); if (!e) return; await p.onRunJob('mcp_call', { executable: e.path, name: mcpName, arguments: JSON.parse(mcpArgs || '{}') }); }}>Invoke MCP Tool</button>
            </div>
          </>
        )}

        {p.report && (
          <details className="report-box" open={p.mode === 'rendering'}>
            <summary>Last Structured Report / Telemetry</summary>
            <pre dir="ltr">{JSON.stringify(p.report, null, 2)}</pre>
          </details>
        )}
        </AdvancedInspector>
      </div>
    </div>
  );
}

function AdvancedInspector({enabled,label,children}:{enabled:boolean;label:string;children:React.ReactNode}){return enabled?<details className="card-section"><summary>{label}</summary>{children}</details>:<>{children}</>;}
