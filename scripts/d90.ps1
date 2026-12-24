New-Item -ItemType Directory -Force runtime/d90/src,runtime/d90/out | Out-Null
Copy-Item lab100/fixture.py runtime/d90/src
$env:PRIVATE_ONLY='true'; $env:PQMIGRATE_CACHE_DIR=(Resolve-Path runtime/d90/out).Path
'{}' | Set-Content runtime/d90/pin.json -Encoding ascii
& .\.venv-live\Scripts\python.exe runtime/d70s-engine/worker/scan_runner.py runtime/d90/src runtime/d90/out runtime/d90/pin.json *> runtime/d90/scan.log
Get-Content runtime/d90/scan.log -Tail 4; Get-ChildItem runtime/d90/out -Name