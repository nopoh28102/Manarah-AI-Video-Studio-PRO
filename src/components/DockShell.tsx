import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { createDockview, themeAbyss, type DockviewApi, type IContentRenderer } from 'dockview';

export interface DockPanelsMap {
  media: React.ReactNode;
  monitor: React.ReactNode;
  inspector: React.ReactNode;
  timeline: React.ReactNode;
}

interface DockShellProps {
  panels: DockPanelsMap;
  titles: Record<keyof DockPanelsMap, string>;
  focusMode: boolean;
  resetSignal: number;
}

const STORAGE_KEY = 'manarah.dockview.layout.v2';

export default function DockShell({ panels, titles, focusMode, resetSignal }: DockShellProps) {
  const hostRef = useRef<HTMLDivElement>(null);
  const apiRef = useRef<DockviewApi | null>(null);
  const [portals, setPortals] = useState<Record<string, HTMLElement>>({});

  function buildDefaultLayout(api: DockviewApi) {
    api.clear();
    api.addPanel({
      id: 'monitor',
      component: 'monitor',
      title: titles.monitor,
    });
    api.addPanel({
      id: 'media',
      component: 'media',
      title: titles.media,
      position: { referencePanel: 'monitor', direction: 'left' },
      initialWidth: 260,
    });
    api.addPanel({
      id: 'inspector',
      component: 'inspector',
      title: titles.inspector,
      position: { referencePanel: 'monitor', direction: 'right' },
      initialWidth: 340,
    });
    api.addPanel({
      id: 'timeline',
      component: 'timeline',
      title: titles.timeline,
      position: { direction: 'below' },
      initialHeight: 245,
    });
  }

  useEffect(() => {
    const el = hostRef.current;
    if (!el) return;

    const containers: Record<string, HTMLElement> = {};
    const api = createDockview(el, {
      theme: themeAbyss,
      createComponent: (options): IContentRenderer => {
        const div = document.createElement('div');
        div.className = 'dv-panel-slot';
        div.style.width = '100%';
        div.style.height = '100%';
        div.style.overflow = 'hidden';
        containers[options.id] = div;
        setPortals({ ...containers });
        return {
          element: div,
          init: () => {},
          dispose: () => {
            delete containers[options.id];
            setPortals({ ...containers });
          },
        };
      },
    });
    apiRef.current = api;

    let restored = false;
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        api.fromJSON(JSON.parse(saved));
        restored = api.panels.length >= 4;
      }
    } catch {
      restored = false;
    }
    if (!restored) buildDefaultLayout(api);

    const disp = api.onDidLayoutChange(() => {
      try {
        if (!api.hasMaximizedGroup()) {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(api.toJSON()));
        }
      } catch {}
    });

    return () => {
      disp.dispose();
      api.dispose();
      apiRef.current = null;
    };
  }, []);

  // Update panel titles on language switch
  useEffect(() => {
    const api = apiRef.current;
    if (!api) return;
    (['media', 'monitor', 'inspector', 'timeline'] as const).forEach((id) => {
      api.getPanel(id)?.api.setTitle(titles[id]);
    });
  }, [titles.media, titles.monitor, titles.inspector, titles.timeline]);

  // Focus mode maximizes the Preview Monitor group cleanly
  useEffect(() => {
    const api = apiRef.current;
    if (!api) return;
    const monitorPanel = api.getPanel('monitor');
    if (!monitorPanel) return;
    if (focusMode) {
      monitorPanel.api.maximize();
    } else if (api.hasMaximizedGroup()) {
      api.exitMaximizedGroup();
    }
  }, [focusMode]);

  // Reset layout on user click
  useEffect(() => {
    if (resetSignal === 0 || !apiRef.current) return;
    localStorage.removeItem(STORAGE_KEY);
    buildDefaultLayout(apiRef.current);
  }, [resetSignal]);

  return (
    <div className="pro-dock-shell" dir="ltr">
      <div ref={hostRef} className="dock-host" />
      {portals.media && createPortal(panels.media, portals.media)}
      {portals.monitor && createPortal(panels.monitor, portals.monitor)}
      {portals.inspector && createPortal(panels.inspector, portals.inspector)}
      {portals.timeline && createPortal(panels.timeline, portals.timeline)}
    </div>
  );
}
