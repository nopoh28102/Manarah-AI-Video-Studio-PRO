import { BrowserWindow } from 'electron';
import { spawn } from 'node:child_process';
import { mkdtemp, writeFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';

export interface OffscreenRenderOptions {
  html: string;
  width: number;
  height: number;
  fps: number;
  duration: number;
  outputPath: string;
  onProgress?: (msg: string) => void;
}

/**
 * Deterministic Electron Offscreen Chromium Renderer:
 * Renders self-contained HTML5 + GSAP + Lottie + Canvas2D + SVG + bundled Arabic Cairo/Tajawal
 * motion scenes frame-by-frame via capturePage().toBitmap() piped directly into FFmpeg.
 * 100% sandboxed (nodeIntegration: false, contextIsolation: true, sandbox: true).
 */
export async function renderHtmlSceneOffscreen(opts: OffscreenRenderOptions): Promise<{ output: string; frames: number; width: number; height: number; fps: number; duration: number }> {
  const width = Math.max(320, Math.min(1920, Math.round(opts.width / 2) * 2));
  const height = Math.max(320, Math.min(1920, Math.round(opts.height / 2) * 2));
  const fps = Math.max(15, Math.min(60, Math.round(opts.fps || 30)));
  const duration = Math.max(1, Math.min(60, Number(opts.duration) || 4));
  const totalFrames = Math.max(1, Math.round(duration * fps));

  const tempDir = await mkdtemp(path.join(tmpdir(), 'manarah-offscreen-'));
  const htmlFile = path.join(tempDir, 'scene.html');
  await writeFile(htmlFile, opts.html, 'utf8');

  let win: BrowserWindow | null = null;
  let ffProc: ReturnType<typeof spawn> | null = null;

  try {
    win = new BrowserWindow({
      show: false,
      width,
      height,
      useContentSize: true,
      enableLargerThanScreen: true,
      frame: false,
      backgroundColor: '#070d19',
      webPreferences: {
        offscreen: true,
        sandbox: true,
        contextIsolation: true,
        nodeIntegration: false,
      },
    });

    // Enforce exact logical viewport size independent of Windows HiDPI display scaling
    win.webContents.setZoomFactor(1);
    win.setContentSize(width, height);
    await win.loadFile(htmlFile);

    // Wait for fonts & GSAP timeline ready
    await win.webContents.executeJavaScript(
      `new Promise(async resolve => {
        window.__MANARAH_CAPTURE__ = true;
        if (document.fonts && document.fonts.ready) { try { await document.fonts.ready; } catch {} }
        setTimeout(() => resolve(true), 120);
      })`
    );

    // Probe actual bitmap size (handles Windows DPI scaleFactor gracefully)
    await win.webContents.executeJavaScript(
      `window.__MANARAH_SEEK__ && window.__MANARAH_SEEK__(0); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`
    );
    const sampleImg = await win.webContents.capturePage();
    const sampleSize = sampleImg.getSize();
    const capW = sampleSize.width;
    const capH = sampleSize.height;

    const ffArgs = [
      '-hide_banner', '-nostdin', '-y', '-loglevel', 'error',
      '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', `${capW}x${capH}`, '-r', String(fps), '-i', 'pipe:0',
      '-f', 'lavfi', '-t', duration.toFixed(3), '-i', 'anullsrc=r=48000:cl=stereo',
      '-vf', `scale=${width}:${height}:flags=lanczos,setsar=1`,
      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p',
      '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-movflags', '+faststart',
      opts.outputPath,
    ];

    let ffStderr = '';
    ffProc = spawn('ffmpeg', ffArgs, { windowsHide: true, stdio: ['pipe', 'ignore', 'pipe'] });
    ffProc.stderr?.setEncoding('utf8');
    ffProc.stderr?.on('data', (chunk) => { ffStderr = (ffStderr + chunk).slice(-3000); });
    const ffDone = new Promise<void>((resolve, reject) => {
      ffProc!.on('error', reject);
      ffProc!.on('close', (code) => (code === 0 ? resolve() : reject(new Error(ffStderr || `FFmpeg exited ${code}`))));
    });

    const expectedBytes = capW * capH * 4;
    for (let f = 0; f < totalFrames; f++) {
      const t = f / fps;
      await win.webContents.executeJavaScript(
        `if (window.__MANARAH_SEEK__) window.__MANARAH_SEEK__(${t.toFixed(4)}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`
      );
      const img = await win.webContents.capturePage();
      const buf = img.toBitmap();
      if (buf.length !== expectedBytes) {
        throw new Error(`Captured frame size mismatch: ${buf.length} vs ${expectedBytes}`);
      }
      if (!ffProc.stdin!.write(buf)) {
        await new Promise<void>((resolve) => ffProc!.stdin!.once('drain', resolve));
      }
      if (f % 15 === 0 || f === totalFrames - 1) {
        opts.onProgress?.(`Chromium GSAP Render: frame ${f + 1}/${totalFrames} (${Math.round(((f + 1) / totalFrames) * 100)}%)`);
      }
    }

    ffProc.stdin!.end();
    await ffDone;

    return { output: opts.outputPath, frames: totalFrames, width, height, fps, duration };
  } finally {
    try { win?.destroy(); } catch {}
    try { await rm(tempDir, { recursive: true, force: true }); } catch {}
  }
}
