import React from 'react';
import {
  Plus, Film, ArrowUp, ArrowDown, Trash2, Layers, Cpu, FolderSearch, FileJson,
} from 'lucide-react';
import type { Asset, Clip, Lang, ProjectV2 } from '../types/studio';
import { STRINGS } from '../core/i18n';
import { effectiveClipDuration } from '../core/nle.mjs';

interface MediaBinProps {
  lang: Lang;
  project: ProjectV2;
  assets: Record<string, Asset>;
  selectedClip: number;
  onSelectClip: (i: number) => void;
  onImport: () => void;
  onMoveClip: (dir: -1 | 1) => void;
  onDeleteClip: () => void;
  onGenerateProxy: (clip: Clip) => void;
  onAnalyzeMedia: (clip: Clip) => void;
  onCheckMissing: () => void;
  onExportOtio: () => void;
  onImportOtio: () => void;
  busy: boolean;
}

export default function MediaBin(p: MediaBinProps) {
  const t = STRINGS[p.lang];
  const clip = p.project.clips[p.selectedClip];

  return (
    <div className="pro-panel media-bin">
      <div className="panel-head">
        <span>{t.mediaBin}</span>
        <span className="pill">{p.project.clips.length}</span>
      </div>

      <button className="action-primary wide" onClick={p.onImport} disabled={p.busy}>
        <Plus size={14} /> {t.importMedia}
      </button>

      <div className="bin-list">
        {p.project.clips.map((c, idx) => {
          const asset = p.assets[c.path];
          const thumb = asset?.thumbnails?.[0]?.dataUrl;
          return (
            <button
              key={c.id || idx}
              className={'bin-item ' + (p.selectedClip === idx ? 'selected' : '')}
              onClick={() => p.onSelectClip(idx)}
            >
              <div className="bin-thumb">
                {thumb ? <img src={thumb} alt="" /> : <Film size={15} />}
              </div>
              <div className="bin-info">
                <strong>{c.label || asset?.name || c.path.split(/[\\/]/).pop()}</strong>
                <small>
                  {effectiveClipDuration(c).toFixed(2)}s
                  {asset?.proxyUrl ? ' · Proxy' : ''}
                  {c.engineMetadata ? ` · ${c.engineMetadata.engine}` : ''}
                </small>
              </div>
            </button>
          );
        })}
        {!p.project.clips.length && (
          <div className="bin-empty">No clips yet. Import video or generate Motion/AI scenes.</div>
        )}
      </div>

      <div className="bin-actions-grid">
        <button onClick={() => p.onMoveClip(-1)} disabled={p.busy || !clip}><ArrowUp size={12} /> Up</button>
        <button onClick={() => p.onMoveClip(1)} disabled={p.busy || !clip}><ArrowDown size={12} /> Down</button>
        <button onClick={() => clip && p.onGenerateProxy(clip)} disabled={p.busy || !clip}><Layers size={12} /> Proxy</button>
        <button onClick={() => clip && p.onAnalyzeMedia(clip)} disabled={p.busy || !clip}><Cpu size={12} /> Wave/Thumb</button>
        <button onClick={p.onCheckMissing} disabled={p.busy || !p.project.clips.length}><FolderSearch size={12} /> Relink</button>
        <button className="danger" onClick={p.onDeleteClip} disabled={p.busy || !clip}><Trash2 size={12} /> Remove</button>
      </div>

      <div className="bin-otio-row">
        <button onClick={p.onExportOtio} disabled={p.busy || !p.project.clips.length}><FileJson size={12} /> Export OTIO</button>
        <button onClick={p.onImportOtio} disabled={p.busy}><FileJson size={12} /> Import OTIO</button>
      </div>
    </div>
  );
}
