param([switch]$CoreOnly,[switch]$DetectOnly,[switch]$IncludeTools)
$ErrorActionPreference='Continue'
$ProgressPreference='SilentlyContinue'
$logDir=Join-Path $env:LOCALAPPDATA 'ManarahStudio\setup'
New-Item -ItemType Directory -Force $logDir | Out-Null
$log=Join-Path $logDir 'engines.log'
function Write-Log($message) { $line="$(Get-Date -Format s) $message"; Write-Host $line; Add-Content -LiteralPath $log -Value $line -Encoding UTF8 }
function Refresh-Path {
    $env:Path=[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')+';'+$env:Path
}
function Test-Engine($engine) {
    if ($engine.Name -eq 'Python') {
        $py=Get-Command py.exe -ErrorAction SilentlyContinue
        if ($py) {
            foreach ($ver in @('-3.12','-3.13','-3.11','-3.14')) {
                & $py.Source $ver -c "import sys; assert sys.version_info>=(3,10)" 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) { return $true }
            }
        }
        $p=Get-Command python.exe -ErrorAction SilentlyContinue
        if ($p) {
            & $p.Source -c "import sys; assert sys.version_info>=(3,10)" 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) { return $true }
        }
        return $false
    }
    if ($engine.Name -eq 'FFmpeg') {
        $a=Get-Command ffmpeg.exe -ErrorAction SilentlyContinue; $b=Get-Command ffprobe.exe -ErrorAction SilentlyContinue
        if (!$a -or !$b) {return $false}
        $filters=(& $a.Source -hide_banner -filters 2>&1 | Out-String)
        $encoders=(& $a.Source -hide_banner -encoders 2>&1 | Out-String)
        return ($filters -match '\bass\b' -and $filters -match '\bsubtitles\b' -and $encoders -match '\blibx264\b')
    }
    if ($engine.Name -eq 'ComfyUI') {
        try { $response=Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8188/system_stats' -TimeoutSec 2; if ($response.StatusCode -eq 200) {return $true} } catch {}
        return $false
    }
    return [bool](Get-Command $engine.Command -ErrorAction SilentlyContinue)
}
$engines=@(
    @{Name='FFmpeg';Id='Gyan.FFmpeg';Command='ffmpeg.exe';Core=$true},
    @{Name='Python';Id='Python.Python.3.12';Command='py.exe';Core=$true},
    @{Name='Node.js';Id='OpenJS.NodeJS.LTS';Command='node.exe';Core=$true},
    @{Name='Git';Id='Git.Git';Command='git.exe';Core=$true},
    @{Name='Blender';Id='BlenderFoundation.Blender';Command='blender.exe';Core=$false},
    @{Name='Ollama';Id='Ollama.Ollama';Command='ollama.exe';Core=$false},
    @{Name='ComfyUI';Id='Comfy.ComfyUI-Desktop';Command='';Core=$false}
)
Refresh-Path
$winget=Get-Command winget.exe -ErrorAction SilentlyContinue
$failures=0
foreach($engine in $engines) {
    if ($CoreOnly -and !$engine.Core) {continue}
    if (Test-Engine $engine) {Write-Log "$($engine.Name): detected compatible executable; skipped";continue}
    # Detect registered applications even if they aren't on PATH. Never upgrade or reinstall automatically.
    if ($winget) {
        $listed=(& $winget.Source list --id $engine.Id --exact --accept-source-agreements --disable-interactivity 2>&1 | Out-String)
        if ($LASTEXITCODE -eq 0 -and $listed -match [regex]::Escape($engine.Id)) {
            Write-Log "$($engine.Name): installed package registered; skipped. Restart or configure executable path if unavailable."
            continue
        }
    }
    if ($DetectOnly) {Write-Log "$($engine.Name): missing";continue}
    if (!$winget) {Write-Log "$($engine.Name): WinGet unavailable; manual setup required";$failures++;continue}
    Write-Log "$($engine.Name): installing missing dependency through WinGet"
    & $winget.Source install --id $engine.Id --exact --source winget --no-upgrade --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) {Write-Log "$($engine.Name): WinGet returned $LASTEXITCODE; check log and Settings";$failures++}
    else {Write-Log "$($engine.Name): installation command completed"}
    Refresh-Path
}
if ($IncludeTools) {
    Refresh-Path
    $npm=Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (!$npm) { $npm=Get-Command npm -ErrorAction SilentlyContinue }
    $tools=@(
        @{Name='Codex CLI';Command='codex';Package='@openai/codex'},
        @{Name='Claude Code';Command='claude';Package='@anthropic-ai/claude-code'},
        @{Name='ElevenLabs CLI';Command='elevenlabs';Package='@elevenlabs/cli'},
        @{Name='HyperFrames';Command='hyperframes';Package='hyperframes'}
    )
    foreach($item in $tools) {
        if (Get-Command $item.Command -ErrorAction SilentlyContinue) {Write-Log "$($item.Name): existing executable; skipped";continue}
        if (!$npm) {Write-Log "$($item.Name): npm unavailable, restart and retry";if(!$DetectOnly){$failures++};continue}
        $installed=(& $npm.Source list -g --depth=0 --json 2>$null | Out-String)
        try { $parsed=$installed | ConvertFrom-Json; if ($parsed.dependencies.PSObject.Properties.Name -contains $item.Package) {Write-Log "$($item.Name): existing npm package; skipped";continue} } catch {}
        if ($DetectOnly) {Write-Log "$($item.Name): missing";continue}
        Write-Log "$($item.Name): installing from npm registry"
        & $npm.Source install -g $item.Package --registry https://registry.npmjs.org/ --no-audit --no-fund
        if ($LASTEXITCODE -ne 0) {Write-Log "$($item.Name): npm failed ($LASTEXITCODE)";$failures++}
        Refresh-Path
    }
    # Official Antigravity native installer; skip even when current PATH is stale.
    $agyExe=Join-Path $env:LOCALAPPDATA 'agy\bin\agy.exe'
    if ((Get-Command agy.exe -ErrorAction SilentlyContinue) -or (Test-Path -LiteralPath $agyExe -PathType Leaf)) {
        Write-Log 'Antigravity CLI: existing executable; skipped'
    } elseif ($DetectOnly) {Write-Log 'Antigravity CLI: missing'}
    else {
        $agyInstaller=Join-Path $logDir ('agy-install-'+[guid]::NewGuid().ToString()+'.ps1')
        try {
            Write-Log 'Antigravity CLI: installing from official Google endpoint'
            Invoke-WebRequest -UseBasicParsing -Uri 'https://antigravity.google/cli/install.ps1' -OutFile $agyInstaller -ErrorAction Stop
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $agyInstaller
            $agyExit=$LASTEXITCODE
            Refresh-Path
            if ($agyExit -ne 0 -or (!(Get-Command agy.exe -ErrorAction SilentlyContinue) -and !(Test-Path -LiteralPath $agyExe -PathType Leaf))) { $failures++;Write-Log 'Antigravity CLI installation not verified' }
            else { Write-Log 'Antigravity CLI installed; sign in separately' }
        } catch { $failures++;Write-Log 'Antigravity installation failed; use official setup guide' }
        finally { Remove-Item -LiteralPath $agyInstaller -Force -ErrorAction SilentlyContinue }
    }
    # Install Remotion in a managed workspace, not in the user's existing projects.
    $motion=Join-Path $env:LOCALAPPDATA 'ManarahStudio\engines\remotion'
    $manifest=Join-Path $motion 'package.json'
    if (Test-Path (Join-Path $motion 'node_modules\@remotion\cli\package.json')) {Write-Log 'Managed Remotion: already installed; skipped'}
    elseif ($DetectOnly) {Write-Log 'Managed Remotion: not installed (existing user projects are untouched)'}
    elseif ($npm) {
        New-Item -ItemType Directory -Force $motion | Out-Null
        if (!(Test-Path $manifest)) {'{"name":"manarah-managed-motion","private":true,"version":"1.0.0"}' | Set-Content -LiteralPath $manifest -Encoding ascii}
        Push-Location $motion
        try {
            & $npm.Source install --save-exact remotion@4.0.548 '@remotion/cli@4.0.548' react@19 react-dom@19 --registry https://registry.npmjs.org/ --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) {$failures++;Write-Log 'Remotion installation failed'}
            elseif (!(Test-Path 'src\index.tsx')) {
                New-Item -ItemType Directory -Force src | Out-Null
                @'
import React from 'react';
import {AbsoluteFill,Composition,registerRoot,useCurrentFrame,interpolate} from 'remotion';
const Main=()=>{const frame=useCurrentFrame();const opacity=interpolate(frame,[0,15,100,120],[0,1,1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});return <AbsoluteFill style={{background:'#111827',alignItems:'center',justifyContent:'center',color:'white',fontFamily:'Arial',fontSize:76,opacity}}>منارة | تعلم وتطور</AbsoluteFill>};
registerRoot(()=> <Composition id="Main" component={Main} durationInFrames={120} fps={30} width={1920} height={1080}/>);
'@ | Set-Content -LiteralPath 'src\index.tsx' -Encoding UTF8
            }
        } finally {Pop-Location}
    }
}
Write-Log "Setup finished. Restart Studio to refresh inherited PATH. Models and account authentication are separate."
if ($failures -gt 0) {exit 1}
exit 0
