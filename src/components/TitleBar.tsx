import React, { useEffect, useState } from 'react';
import { version } from '../../package.json';
import {
  FolderOpen, Save, Undo2, Redo2, Download, Maximize2, Minimize2, X, Square,
  Languages, LayoutGrid, Focus, Film,
} from 'lucide-react';
import type { Lang, WorkspaceMode } from '../types/studio';
import { WORKSPACE_MODES, STRINGS } from '../core/i18n';

interface TitleBarProps {
  lang: Lang;
  onLangChange: (l: Lang) => void;
  mode: WorkspaceMode;
  onModeChange: (m: WorkspaceMode) => void;
  projectName: string;
  onProjectNameChange: (n: string) => void;
  dirty: boolean;
  busy: boolean;
  canUndo: boolean;
  canRedo: boolean;
  canExport: boolean;
  focusMode: boolean;
  onToggleFocus: () => void;
  onResetLayout: () => void;
  onOpen: () => void;
  onSave: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onExport: () => void;
}

export default function TitleBar(p: TitleBarProps) {
  const api = (window as any).studio;
  const [maximized, setMaximized] = useState(false);
  const t = STRINGS[p.lang];

  useEffect(() => {
    api?.isMaximized?.().then((v: boolean) => setMaximized(!!v)).catch(() => {});
    return api?.onMaximized?.((v: boolean) => setMaximized(!!v));
  }, []);

  return (
    <header className="pro-titlebar">
      <div className="titlebar-top">
        <div className="titlebar-brand">
          <div className="brand-mark"><Film size={15} /></div>
          <div className="brand-copy">
            <strong>{t.brand}</strong>
            <span>v{version} · HYBRID AI NLE</span>
          </div>
        </div>

        <div className="titlebar-project">
          <input
            className="project-name-input"
            value={p.projectName}
            onChange={(e) => p.onProjectNameChange(e.target.value)}
            aria-label="Project name"
          />
          {p.dirty && <span className="dirty-dot" title="Unsaved changes">●</span>}
        </div>

        <div className="titlebar-actions">
          <button className="tb-btn" onClick={p.onOpen} disabled={p.busy} title={t.open}>
            <FolderOpen size={13} /><span>{t.open}</span>
          </button>
          <button className="tb-btn" onClick={p.onSave} disabled={p.busy} title={`${t.save} (Ctrl+S)`}>
            <Save size={13} /><span>{t.save}</span>
          </button>
          <div className="tb-sep" />
          <button className="tb-btn icon-only" onClick={p.onUndo} disabled={!p.canUndo} title={`${t.undo} (Ctrl+Z)`}>
            <Undo2 size={13} />
          </button>
          <button className="tb-btn icon-only" onClick={p.onRedo} disabled={!p.canRedo} title={`${t.redo} (Ctrl+Y)`}>
            <Redo2 size={13} />
          </button>
          <div className="tb-sep" />
          <button
            className={'tb-btn icon-only ' + (p.focusMode ? 'active' : '')}
            onClick={p.onToggleFocus}
            title={`${t.focus} (F)`}
          >
            <Focus size={13} />
          </button>
          <button className="tb-btn icon-only" onClick={p.onResetLayout} title={t.resetLayout}>
            <LayoutGrid size={13} />
          </button>
          <button
            className="tb-btn"
            onClick={() => p.onLangChange(p.lang === 'ar' ? 'en' : 'ar')}
            title="Switch Arabic RTL / English LTR"
          >
            <Languages size={13} /><span>{p.lang === 'ar' ? 'EN' : 'عربي'}</span>
          </button>
          <button className="tb-btn primary" onClick={p.onExport} disabled={p.busy || !p.canExport}>
            <Download size={13} /><span>{t.exportBtn}</span>
          </button>
        </div>

        <div className="win-controls" dir="ltr">
          <button className="win-btn" onClick={() => api?.minimize?.()} aria-label="Minimize"><Minimize2 size={12} /></button>
          <button className="win-btn" onClick={() => api?.maximize?.()} aria-label="Maximize">
            {maximized ? <Square size={11} /> : <Maximize2 size={12} />}
          </button>
          <button className="win-btn close" onClick={() => api?.close?.()} aria-label="Close"><X size={13} /></button>
        </div>
      </div>

      <nav className="workspace-modes-bar" aria-label="Workspace Modes">
        {WORKSPACE_MODES.map((m) => (
          <button
            key={m.id}
            data-workspace={m.id}
            className={'mode-pill ' + (p.mode === m.id ? 'active' : '')}
            onClick={() => p.onModeChange(m.id)}
          >
            {p.lang === 'ar' ? m.ar : m.en}
          </button>
        ))}
      </nav>
    </header>
  );
}
