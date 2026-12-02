import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

test('Electron security hardening: sandbox, contextIsolation, nodeIntegration=false, strict CSP', () => {
  const mainTs = readFileSync('src/main.ts', 'utf8');
  assert.match(mainTs, /contextIsolation:\s*true/);
  assert.match(mainTs, /nodeIntegration:\s*false/);
  assert.match(mainTs, /sandbox:\s*true/);
  assert.match(mainTs, /setWindowOpenHandler\(\(\)\s*=>\s*\(\{\s*action:\s*'deny'\s*\}\)\)/);

  const indexHtml = readFileSync('src/index.html', 'utf8');
  assert.match(indexHtml, /Content-Security-Policy/);
  assert.match(indexHtml, /connect-src 'none'/);
  assert.match(indexHtml, /object-src 'none'/);

  const monitorTsx = readFileSync('src/components/ProMonitor.tsx', 'utf8');
  assert.match(monitorTsx, /sandbox="allow-scripts"/);
  assert.doesNotMatch(monitorTsx, /allow-same-origin/);
});
