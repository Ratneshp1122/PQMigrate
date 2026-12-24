$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
$file=Join-Path $projectRoot 'runtime/live-processes.json'
if(!(Test-Path $file)){Write-Output 'No recorded live dashboard processes.';exit}
$recorded=Get-Content $file -Raw | ConvertFrom-Json
$allProcesses=Get-CimInstance Win32_Process
function Stop-Descendants([int]$processId) {
    foreach($child in @($allProcesses | Where-Object ParentProcessId -eq $processId)){Stop-Descendants $child.ProcessId}
    Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
}
foreach($item in $recorded) {
    $process=$allProcesses | Where-Object ProcessId -eq $item.pid
    if(!$process){continue}
    if(!$process.CommandLine -or !$process.CommandLine.Contains((Join-Path $projectRoot 'scripts/start_live_dashboard.ps1').Replace('/','\'))) {
        # PowerShell may preserve forward slashes in the script argument.
        if(!$process.CommandLine -or !$process.CommandLine.Contains($projectRoot)){throw "Refusing to stop PID $($item.pid): launcher identity does not match this workspace."}
    }
    Stop-Descendants $item.pid
}
Write-Output 'Stopped the recorded dashboard service trees. Database and evidence were preserved.'
