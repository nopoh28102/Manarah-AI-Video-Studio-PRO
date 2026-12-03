import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('studio', {
  pick: (kind: string) => ipcRenderer.invoke('pick', kind),
  output: (kind: string) => ipcRenderer.invoke('output', kind),
  run: (op: string, data: unknown) => ipcRenderer.invoke('run', op, data),
  cancel: () => ipcRenderer.invoke('cancel'),
  history: () => ipcRenderer.invoke('history'),
  autosave: (data: unknown) => ipcRenderer.invoke('autosave', data),
  recovery: () => ipcRenderer.invoke('recovery'),
  clearRecovery: () => ipcRenderer.invoke('clear-recovery'),
  keyStatus: () => ipcRenderer.invoke('key-status'),
  saveKey: (key: string) => ipcRenderer.invoke('set-voice-key', key),
  reopen: (paths: string[]) => ipcRenderer.invoke('reopen-project-media', paths),
  reveal: (p: string) => ipcRenderer.invoke('reveal', p),
  mcpConfig: () => ipcRenderer.invoke('mcp-config'),
  appInfo: () => ipcRenderer.invoke('app-info'),
  minimize: () => ipcRenderer.invoke('win:minimize'),
  maximize: () => ipcRenderer.invoke('win:maximize'),
  close: () => ipcRenderer.invoke('win:close'),
  isMaximized: () => ipcRenderer.invoke('win:isMaximized'),
  onMaximized: (fn: (v: boolean) => void) => {
    const cb = (_: unknown, v: boolean) => fn(v);
    ipcRenderer.on('win:maximized', cb);
    return () => ipcRenderer.removeListener('win:maximized', cb);
  },
  progress: (fn: (v: unknown) => void) => {
    const cb = (_: unknown, v: unknown) => fn(v);
    ipcRenderer.on('job:progress', cb);
    return () => ipcRenderer.removeListener('job:progress', cb);
  },
});
