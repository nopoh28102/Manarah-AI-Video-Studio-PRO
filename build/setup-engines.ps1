param([switch]$CoreOnly,[switch]$DetectOnly)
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
        if ($py) { & $py.Source -3.12 -c "import sys; assert sys.version_info[:2]==(3,12)" 2>$null | Out-Null; if ($LASTEXITCODE -eq 0) { return $true } }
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
Write-Log "Setup finished. Restart Studio to refresh inherited PATH. Models and account authentication are separate."
if ($failures -gt 0) {exit 1}
exit 0
