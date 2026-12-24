param([ValidateSet('All','Setup','Backend','Worker','Frontend')][string]$Mode='All')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $projectRoot
$runtime=Join-Path $projectRoot 'runtime'
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$secretFile=Join-Path $runtime 'live-secrets.json'
if(!(Test-Path -LiteralPath $secretFile)) {
    @{jwt=[Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(48));worker=[Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(48))} |
        ConvertTo-Json | Set-Content -LiteralPath $secretFile
}
$secrets=Get-Content -LiteralPath $secretFile -Raw | ConvertFrom-Json
$env:JWT_SECRET=$secrets.jwt
$env:WORKER_TOKEN=$secrets.worker
$env:TARGETS_FILE=Join-Path $projectRoot 'deployment/targets.json'
$env:PYTHONUTF8='1'
$env:API_URL='http://127.0.0.1:8080'
if(!$env:JAVA_HOME -or !(Test-Path "$env:JAVA_HOME/bin/java.exe")) {
    $javaHomeCandidate=Get-ChildItem 'C:/Program Files/Java' -Directory -Filter 'jdk-21*' -ErrorAction SilentlyContinue | Sort-Object Name -Descending | Select-Object -First 1
    if($javaHomeCandidate){$env:JAVA_HOME=$javaHomeCandidate.FullName}
}
$python=Join-Path $projectRoot '.venv-live/Scripts/python.exe'
if($Mode -eq 'Setup') {
    if(!(Test-Path $python)) {
        $basePython=Get-Command python -ErrorAction SilentlyContinue
        $candidate=Join-Path $env:LOCALAPPDATA 'Python/pythoncore-3.12-64/python.exe'
        if(Test-Path $candidate){$basePython=$candidate}else{$basePython=$basePython.Source}
        & $basePython -m venv .venv-live
        if($LASTEXITCODE){throw 'Could not create Python environment'}
    }
    & $python -m pip install -r worker/requirements.txt pytest
    if($LASTEXITCODE){throw 'Python dependency installation failed'}
    Push-Location backend
    try { & mvn.cmd package; if($LASTEXITCODE){throw 'Backend build failed'} } finally {Pop-Location}
    Push-Location frontend
    try { & npm.cmd ci; if($LASTEXITCODE){throw 'Frontend installation failed'}; & npm.cmd run build; if($LASTEXITCODE){throw 'Frontend build failed'} } finally {Pop-Location}
    exit
}
if($Mode -eq 'Backend') {
    Set-Location backend
    & "$env:JAVA_HOME/bin/java.exe" -jar target/pqmigrate-0.0.1-SNAPSHOT.jar --spring.profiles.active=dev
    exit $LASTEXITCODE
}
if($Mode -eq 'Worker') { & $python -u worker/service.py; exit $LASTEXITCODE }
if($Mode -eq 'Frontend') {
    Set-Location frontend
    & npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
    exit $LASTEXITCODE
}
if(!(Test-Path backend/target/pqmigrate-0.0.1-SNAPSHOT.jar) -or !(Test-Path $python) -or !(Test-Path frontend/node_modules)) {
    throw 'Run scripts/start_live_dashboard.ps1 -Mode Setup first.'
}
$pidsFile=Join-Path $runtime 'live-processes.json'
if(Test-Path $pidsFile) {
    $running=Get-Content $pidsFile -Raw | ConvertFrom-Json
    foreach($item in $running) {
        if(Get-Process -Id $item.pid -ErrorAction SilentlyContinue){throw 'A recorded dashboard process is still running. Use the existing instance or stop its terminal before starting again.'}
    }
}
$children=@()
foreach($part in @('Backend','Worker','Frontend')) {
    $child=Start-Process -FilePath (Get-Process -Id $PID).Path -WindowStyle Hidden -PassThru -WorkingDirectory $projectRoot -ArgumentList @('-NoProfile','-File',('"'+$PSCommandPath+'"'),'-Mode',$part) -RedirectStandardOutput (Join-Path $runtime "$part.stdout.log") -RedirectStandardError (Join-Path $runtime "$part.stderr.log")
    $children+=@{service=$part;pid=$child.Id}
}
$children | ConvertTo-Json | Set-Content $pidsFile
$healthy=$false
for($check=0;$check -lt 30;$check++) {
    try { $health=Invoke-RestMethod "$env:API_URL/actuator/health" -TimeoutSec 2; if($health.status -eq 'UP'){$healthy=$true;break} } catch {}
    Start-Sleep -Seconds 2
}
if(!$healthy){throw 'API did not become healthy. Inspect runtime/Backend.stdout.log and runtime/Backend.stderr.log.'}
Write-Output 'Dashboard: http://127.0.0.1:5173 - create a local review account on the login page.'
Write-Output 'API: http://127.0.0.1:8080 - logs and process IDs are under runtime/.'
