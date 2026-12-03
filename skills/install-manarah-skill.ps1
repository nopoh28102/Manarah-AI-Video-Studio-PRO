param(
  [ValidateSet('Codex','Claude','Both')][string]$Client='Both',
  [switch]$Force
)
$ErrorActionPreference='Stop'
$source=Join-Path $PSScriptRoot 'manarah-video-director'
if (!(Test-Path (Join-Path $source 'SKILL.md'))) { throw 'Skill bundle missing.' }
$destinations=@()
if($Client -in @('Codex','Both')){$destinations+=Join-Path $HOME '.agents/skills/manarah-video-director'}
if($Client -in @('Claude','Both')){$destinations+=Join-Path $HOME '.claude/skills/manarah-video-director'}
foreach($dest in $destinations){
  if(Test-Path $dest){
    $different=$false
    Get-ChildItem -LiteralPath $source -File -Recurse | ForEach-Object {
      $relative=$_.FullName.Substring($source.Length).TrimStart([char[]]@('\','/'))
      $target=Join-Path $dest $relative
      if(!(Test-Path -LiteralPath $target) -or (Get-FileHash -LiteralPath $_.FullName).Hash -ne (Get-FileHash -LiteralPath $target).Hash){$different=$true}
    }
    if(!$different){Write-Host "Already installed: $dest";continue}
    if(!$Force){Write-Warning "Existing modified skill retained: $dest. Use -Force to update after review.";continue}
    $backup="$dest.backup-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
    Copy-Item -LiteralPath $dest -Destination $backup -Recurse
    Write-Host "Previous skill backed up: $backup"
  }
  New-Item -ItemType Directory -Path $dest -Force | Out-Null
  Copy-Item -Path (Join-Path $source '*') -Destination $dest -Recurse -Force
  Write-Host "Installed: $dest"
}
Write-Host 'Restart the chosen client. Configure Manarah MCP separately using the Studio-generated configuration.'
