export type Lang = 'ar' | 'en';

export type WorkspaceMode =
  | 'editing'
  | 'ai'
  | 'motion'
  | 'audio'
  | 'color'
  | 'vfx'
  | 'character'
  | 'captions'
  | 'shorts'
  | 'rendering'
  | 'engines';

export type TrackKind =
  | 'video'
  | 'audio'
  | 'text'
  | 'subtitle'
  | 'motion'
  | 'image'
  | 'character'
  | 'adjustment'
  | 'effects'
  | 'nested';

export interface Track {
  id: string;
  kind: TrackKind;
  name: string;
  order: number;
  muted: boolean;
  solo: boolean;
  locked: boolean;
  visible: boolean;
  volume: number;
  pan: number;
}

export interface Keyframe {
  id?: string;
  property: 'x' | 'y' | 'width' | 'opacity' | 'rotation' | 'scale';
  time: number;
  value: number;
  easing: 'linear' | 'ease-in' | 'ease-out' | 'ease-in-out' | 'cubic-bezier';
  bezier?: [number, number, number, number];
}

export interface TransitionSpec {
  type: 'none' | 'fade' | 'dissolve' | 'fadeblack' | 'wipeleft' | 'wiperight' | 'slideleft' | 'slideright' | 'smoothleft' | 'smoothright' | 'circleopen';
  duration: number;
}

export interface ColorGrade {
  enabled: boolean;
  brightness: number;
  contrast: number;
  saturation: number;
  gamma: number;
  temperature: number;
  tint: number;
  vignette: number;
  lutPath: string;
  lutIntensity: number;
}

export interface AudioMaster {
  platformPreset: 'youtube' | 'broadcast' | 'reels' | 'therapy' | 'cinema' | 'custom';
  targetLufs: number;
  truePeak: number;
  lra: number;
  eqLow: number;
  eqMid: number;
  eqHigh: number;
  deEsser: boolean;
  compressor: boolean;
  noiseReduction: boolean;
  echoReduction: boolean;
  limiter: boolean;
  ducking: boolean;
  duckingDepth: number;
}

export interface EngineMetadata {
  engine: 'hyperframes' | 'remotion' | 'blender' | 'comfyui' | 'character' | 'manarah-motion' | 'neural-vfx';
  projectPath?: string;
  templateId?: string;
  entry?: string;
  composition?: string;
  version?: number;
  editableProps?: Record<string, any>;
}

export interface Clip {
  id: string;
  trackId?: string;
  path: string;
  label?: string;
  start: number;
  end: number;
  speed?: number;
  reverse?: boolean;
  freezeFrame?: number;
  volume?: number;
  fadeIn?: number;
  fadeOut?: number;
  transitionIn?: TransitionSpec;
  crop?: { left: number; right: number; top: number; bottom: number };
  cameraTrack?: { sourceStart: number; sourceEnd: number; preset: string; points: {time:number;x:number;y:number}[] };
  colorGrade?: Partial<ColorGrade>;
  mask?: { enabled: boolean; shape: 'rect' | 'circle'; x: number; y: number; width: number; height: number };
  keyframes?: Keyframe[];
  engineMetadata?: EngineMetadata;
  proxyPath?: string;
}

export interface Layer {
  id: string;
  trackId?: string;
  kind: 'overlay' | 'audio' | 'text' | 'motion' | 'image' | 'character' | 'adjustment' | 'effect';
  path?: string;
  label?: string;
  start: number;
  duration: number;
  x?: number;
  y?: number;
  width?: number;
  end_x?: number;
  end_y?: number;
  opacity?: number;
  rotation?: number;
  volume?: number;
  fadeIn?: number;
  fadeOut?: number;
  text?: string;
  fontFamily?: string;
  fontSize?: number;
  color?: string;
  bgColor?: string;
  rtl?: boolean;
  animation?: 'fade' | 'slide-up' | 'pop';
  provenance?: { id: number; title: string; artist: string; license: string; licenseUrl: string; sourceUrl: string; credit?: string };
  chromaKey?: { enabled: boolean; color: string; similarity: number; blend: number };
  keyframes?: Keyframe[];
  engineMetadata?: EngineMetadata;
  visible?: boolean;
  locked?: boolean;
  muted?: boolean;
}

export interface ProjectV2 {
  schemaVersion: 2;
  id: string;
  name?: string;
  fps: number;
  preset: string;
  fit: 'contain' | 'cover';
  focus: number;
  title: string;
  grade: boolean;
  clean_audio: boolean;
  music_volume: number;
  music?: string;
  subtitles?: string;
  proxyEnabled: boolean;
  renderCacheEnabled?: boolean;
  gpuCompositingEnabled?: boolean;
  proxyMap: Record<string, string>;
  tracks: Track[];
  clips: Clip[];
  layers: Layer[];
  colorGrade: ColorGrade;
  audioMaster: AudioMaster;
  brandKitId?: string;
  nestedCompositions?: Record<string, { id: string; name: string; clips: Clip[]; duration: number }>;
}

export interface Asset {
  path: string;
  name: string;
  url: string;
  duration?: number;
  waveform?: number[];
  thumbnails?: { time: number; dataUrl: string }[];
  proxyUrl?: string;
  proxyPath?: string;
}

export const DEFAULT_TRACKS: Track[] = [
  { id: 'trk-video-1', kind: 'video', name: 'Video 1', order: 0, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-motion-1', kind: 'motion', name: 'Motion / Overlay', order: 1, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-char-1', kind: 'character', name: 'Characters', order: 2, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-text-1', kind: 'text', name: 'Text & Titles', order: 3, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-sub-1', kind: 'subtitle', name: 'Subtitles', order: 4, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-adj-1', kind: 'adjustment', name: 'Adjustment / FX', order: 5, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
  { id: 'trk-audio-1', kind: 'audio', name: 'Audio / Narration', order: 6, muted: false, solo: false, locked: false, visible: true, volume: 1, pan: 0 },
];

export const DEFAULT_COLOR_GRADE: ColorGrade = {
  enabled: false,
  brightness: 0,
  contrast: 1,
  saturation: 1,
  gamma: 1,
  temperature: 0,
  tint: 0,
  vignette: 0,
  lutPath: '',
  lutIntensity: 1,
};

export const DEFAULT_AUDIO_MASTER: AudioMaster = {
  platformPreset: 'broadcast',
  targetLufs: -16,
  truePeak: -1.5,
  lra: 11,
  eqLow: 0,
  eqMid: 0,
  eqHigh: 0,
  deEsser: false,
  compressor: true,
  noiseReduction: true,
  echoReduction: false,
  limiter: true,
  ducking: false,
  duckingDepth: 0.45,
};

export function createInitialProject(): ProjectV2 {
  return {
    schemaVersion: 2,
    id: 'proj-' + Math.random().toString(36).slice(2, 10),
    fps: 30,
    preset: 'landscape',
    fit: 'contain',
    focus: 0.5,
    title: '',
    grade: false,
    clean_audio: true,
    music_volume: 0.12,
    proxyEnabled: false,
    proxyMap: {},
    tracks: DEFAULT_TRACKS.map((t) => ({ ...t })),
    clips: [],
    layers: [],
    colorGrade: { ...DEFAULT_COLOR_GRADE },
    audioMaster: { ...DEFAULT_AUDIO_MASTER },
    brandKitId: 'manarah-official',
    nestedCompositions: {},
  };
}
