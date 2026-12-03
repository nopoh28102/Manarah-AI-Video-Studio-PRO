!macro customInstall
  IfSilent skipManarahEngines
  MessageBox MB_YESNO|MB_ICONQUESTION "Install missing video-production prerequisites now? FFmpeg, Python 3.12, Node.js and Git. Existing installations will be preserved. Internet access and possible Windows permission prompts are required." IDNO skipManarahEngines
  DetailPrint "Checking and installing missing prerequisites..."
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\backend\setup-engines.ps1" -CoreOnly' $0
  StrCmp $0 "0" coreDone
  MessageBox MB_OK|MB_ICONEXCLAMATION "Some prerequisites could not be installed. Use the engine manager in Studio. The installation log is in LocalAppData\ManarahStudio\setup."
  coreDone:
  MessageBox MB_YESNO|MB_ICONQUESTION "Also check and install missing Blender and ComfyUI Desktop? These optional engines require additional disk space. AI models are not downloaded automatically." IDNO toolsPrompt
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\backend\setup-engines.ps1"' $0
  StrCmp $0 "0" toolsPrompt
  MessageBox MB_OK|MB_ICONEXCLAMATION "Some optional engines need manual setup. See Studio Settings."
  toolsPrompt:
  MessageBox MB_YESNO|MB_ICONQUESTION "Install missing Codex, Claude Code, Antigravity CLI, ElevenLabs CLI, HyperFrames and managed Remotion? Existing CLI installations are preserved. Sign-in is separate." IDNO skipManarahEngines
  ExecWait '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\resources\backend\setup-engines.ps1" -CoreOnly -IncludeTools' $0
  StrCmp $0 "0" skipManarahEngines
  MessageBox MB_OK|MB_ICONEXCLAMATION "Some tools need manual setup. See Studio Settings."
  skipManarahEngines:
!macroend
