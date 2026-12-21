[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Watcom,
    [ValidateSet('all', 'game', 'engine', 'direct', 'archive', 'replay', 'native', 'walls', 'movement', 'editor')]
    [string]$Target = 'all',
    [string]$Watcom100a
)
# Stage an isolated DOS filesystem. WMAKE owns compilation, archiving and linking.
$ErrorActionPreference = 'Stop'
$unit = switch ($Target) {
    'native' { 'engunit' }
    'walls'  { 'wallunit' }
    'movement' { 'moveunit' }
}
if ($Target -in 'walls', 'editor' -and [string]::IsNullOrWhiteSpace($Watcom100a)) {
    throw "The $Target target needs -Watcom100a with the DOS compiler kit."
}
if ($Target -notin 'walls', 'movement', 'editor' -and $PSBoundParameters.ContainsKey('Watcom100a')) {
    throw 'Only the walls, movement and editor targets accept -Watcom100a.'
}
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$inputs = Join-Path $root 'tools/inputs'
$stage = Join-Path $root ('work/wmake-' + [Guid]::NewGuid().ToString('N'))
Write-Host "WMAKE stage $stage"
foreach ($dir in 'binw', 'lib386/dos', 'dosbox', 'direct', 'archive', 'replay') {
    New-Item -ItemType Directory -Path (Join-Path $stage $dir) -Force | Out-Null
}

function Copy-PinnedInput([string]$Source, [string]$Name, [string]$Hash) {
    $dest = Join-Path $stage $Name
    Copy-Item -LiteralPath $Source -Destination $dest
    if (!$Hash -or (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $Hash) {
        throw "Unexpected input $Name"
    }
}

$external = @{
    'lib386/math387r.lib' = '14c1fde264b0488c4df68aa3c8ca5291857216c6ac3a08f16f505f3d746291c0'
    'binw/wmake.exe' = '2d4c45ea2cea86f1fb9e601a3ec09e1d0c3fb797291ffd0e9e9d9664e47cc535'
    'binw/wasm.exe' = '06c5bb2488d3b5f936d01c1006712ba618c8c802e1cecb8372db16d5e75adad8'
    'binw/wlib.exe' = '2e8a9e945d8c739dfbf851c056fa5db985629ede05908d6ce36930c49afab3a8'
    'binw/wlink.exe' = 'a0f1162b3e68a80bdee2cf6d10db9b33235fb1f074146e3d0a08f928f4a1685c'
    'binw/wstub.exe' = '78e532cf0a7461b07e901779bdf2257bfb058a8ab3a416ed4edcbf66edd3ad18'
    'binw/wlink.lnk' = '41698b441c9d5fed7f985077d95a919751b5a6fd640981335b3a6cbd22d46286'
    'binw/wlsystem.lnk' = '98c3b63e490e53a3518da65fd5611d96ed731edec2ee27854f6bf20cd756b0e2'
}
foreach ($path in $external.Keys) {
    if ($unit -and $path -notin 'binw/wmake.exe', 'binw/wlib.exe') { continue }
    Copy-PinnedInput (Join-Path $Watcom $path) $path $external[$path]
}

$bundled = @{
    'watcom/lib386/dos/clib3r.lib' = '151fc7d895b171145466f77b1624d27952fa631971b0fc33d479e02eda3bbcc8'
    'watcom/lib386/dos/emu387.lib' = '5b150d1cdca625eb27747b7ac182e36f5a66571e4441ccc19caccc6fbf773b5c'
}
foreach ($line in Get-Content -LiteralPath (Join-Path $root 'tools/inputs.sha256')) {
    if ($line -match '^([a-f0-9]{64})\s+(\S+)$') {
        $bundled[$Matches[2]] = $Matches[1]
    }
}
if ($Watcom100a) {
    $pins = Get-Content -LiteralPath (Join-Path $root 'tools/data/watcom100a-compiler.json') -Raw |
        ConvertFrom-Json
    foreach ($path in 'binb/wcc386.exe', 'bin/w32run.exe', 'bin/dos4gw.exe') {
        $dest = 'binw/' + [IO.Path]::GetFileName($path)
        Copy-PinnedInput (Join-Path $Watcom100a $path) $dest $pins.$path
    }
} else {
    foreach ($path in 'binw/wcc386.exe', 'binw/w32run.exe') {
        Copy-PinnedInput (Join-Path $inputs "watcom/$path") $path $bundled["watcom/$path"]
    }
}
if (!$unit) {
    foreach ($path in 'lib386/dos/clib3r.lib', 'lib386/dos/emu387.lib') {
        Copy-PinnedInput (Join-Path $inputs "watcom/$path") $path $bundled["watcom/$path"]
    }
}
foreach ($name in 'DOSBox.exe', 'SDL.dll', 'SDL_net.dll') {
    $file = Join-Path $inputs "dosbox/$name"
    Copy-PinnedInput $file "dosbox/$name" $bundled["dosbox/$name"]
}

# DOS names are explicit so two long filenames cannot silently share an alias.
$sources = @{
    'src/engine/krand.c' = 'krand.c'
    'src/engine/ksqrt.c' = 'ksqrt.c'
    'src/engine/slope_height.c' = 'slphgt.c'
    'src/engine/slpsqrt.h' = 'slpsqrt.h'
    'src/fate/interpolation.c' = 'interp.c'
    'src/fate/interpolation_draw.c' = 'intdraw.c'
}
if ($Target -eq 'native') {
    $sources = @{
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/dmul14.h' = 'dmul14.h'
        'src/engine/scale4.h' = 'scale4.h'
        'src/engine/bufbyte.h' = 'bufbyte.h'
        'src/engine/drawmaskwall.c' = 'maskdraw.c'
        'src/engine/clipinsideboxline.c' = 'clipline.c'
        'src/engine/rotatepoint.c' = 'rotpoint.c'
        'src/engine/plane_scan.c' = 'planes.c'
        'src/engine/transcol.c' = 'transcol.c'
        'src/engine/load_art_files.c' = 'loadart.c'
        'src/engine/screencapture.c' = 'scrncap.c'
        'src/engine/ceilspr.c' = 'ceilspr.c'
        'src/engine/ceilscan.c' = 'ceilscan.c'
        'src/engine/ceilhl.c' = 'ceilhl.c'
        'src/engine/initialize_color_lookup.c' = 'palinit.c'
        'src/engine/setbrightness.c' = 'setbrigh.c'
        'src/engine/fillpolygon.c' = 'fillpoly.c'
        'src/engine/copytilepiece.c' = 'tilecopy.c'
        'src/engine/wall_push.c' = 'pushmove.c'
        'experiments/conventional/engunit.c' = 'engunit.c'
    }
}
if ($Target -eq 'editor') {
    $sources = @{
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/engine/drawline256.c' = 'line256.c'
        'src/engine/drawline16.c' = 'line16.c'
        'src/engine/modes16.c' = 'modes16.c'
        'src/engine/clear2dscreen.c' = 'clear2d.c'
        'src/engine/draw2dgrid.c' = 'grid2d.c'
        'src/engine/draw_2d_screen.c' = 'screen2d.c'
        'experiments/conventional/editunit.c' = 'editunit.c'
        'experiments/conventional/edhost.c' = 'edhost.c'
        'experiments/conventional/editor.rsp' = 'editor.rsp'
    }
}
if ($Target -eq 'movement') {
    $sources = @{
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/engine/clip_lines.c' = 'cliplins.c'
        'src/engine/vertical_range.c' = 'zrange.c'
        'experiments/conventional/moveunit.c' = 'moveunit.c'
    }
}
if ($Target -eq 'walls') {
    $sources = @{
        'src/engine/wall_columns.c' = 'wcols.c'
        'src/engine/print_text_16.c' = 'text16.c'
        'experiments/conventional/wallunit.c' = 'wallunit.c'
    }
}
if (@($sources.Values | Sort-Object -Unique).Count -ne $sources.Count) {
    throw 'Conflicting DOS source names'
}
foreach ($source in $sources.Keys) {
    Copy-Item -LiteralPath (Join-Path $root $source) -Destination (Join-Path $stage $sources[$source])
}
foreach ($item in 'makefile', 'common.rsp', 'direct.rsp', 'archive.rsp', 'replay.rsp', 'engine.lst',
                  'host.c', 'state.c', 'returns.asm') {
    if (($unit -or $Target -eq 'editor') -and $item -ne 'makefile') { continue }
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $stage
}
# Check literal local includes at every depth in this flat stage. Read only
# the copies DOS sees. Do this before starting the emulator.
$files = Get-ChildItem -LiteralPath $stage -File | Where-Object { $_.Extension -in '.c', '.h' }
# WCC386 records local DOS file times in OMF dependency comments.
# Normalize only these fresh source copies. Incremental edits keep their times.
$sourceTime = [datetime]::new(2000, 1, 1, 12, 0, 0, [DateTimeKind]::Local)
foreach ($file in $files) {
    $file.LastWriteTime = $sourceTime
    foreach ($line in Get-Content -LiteralPath $file.FullName) {
        if ($line -match '^\s*#\s*include\s*"([^"]+)"' -and $Matches[1] -notin $files.Name) {
            throw "$($file.Name) includes missing staged file $($Matches[1])"
        }
    }
}
function Assert-UnitInputs([string]$Name, [string[]]$Expected) {
    if ($rules -notmatch "(?mi)^$Name\.obj\s*:\s*([^\r\n]+)") { throw "Missing $Name.obj rule" }
    $deps = $Matches[1].Trim() -split '\s+'
    if (Compare-Object -ReferenceObject $Expected -DifferenceObject $deps) {
        throw "$Name.obj prerequisites differ from its staged sources"
    }
}
if ($unit -or $Target -eq 'editor') {
    $rules = (Get-Content -LiteralPath (Join-Path $stage 'makefile') -Raw) -replace '&\r?\n', ' '
    if ($Target -eq 'editor') {
        Assert-UnitInputs 'editunit' ($files.Name -ne 'edhost.c')
        Assert-UnitInputs 'edhost' @('edhost.c', 'bgeom.h', 'bsprite.h')
    } else {
        Assert-UnitInputs $unit $files.Name
    }
}
@"
@echo off
set WATCOM=C:
set PATH=C:\BINW;Z:\
wmake $Target > build.log
if errorlevel 1 goto end
echo PASS > done.txt
:end
"@ | Set-Content -LiteralPath (Join-Path $stage 'run.bat') -Encoding ASCII
@'
[sdl]
fullscreen=false
output=surface
[dosbox]
memsize=31
[cpu]
core=dynamic
cycles=max
[mixer]
nosound=true
[midi]
mpu401=none
[autoexec]
mount c .
c:
call run.bat
exit
'@ | Set-Content -LiteralPath (Join-Path $stage 'run.conf') -Encoding ASCII

$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = Join-Path $stage 'dosbox/DOSBox.exe'
$start.WorkingDirectory = $stage
$start.Arguments = '-conf run.conf -noconsole'
$start.UseShellExecute = $false
$start.CreateNoWindow = $true
$start.EnvironmentVariables['SDL_VIDEODRIVER'] = 'dummy'
$start.EnvironmentVariables['SDL_AUDIODRIVER'] = 'dummy'
if (Get-Process -Name 'DOSBox*' -ErrorAction SilentlyContinue) {
    throw 'Wait for the active DOSBox process to exit before launching another.'
}
$process = [Diagnostics.Process]::Start($start)
try {
    if (!$process.WaitForExit(120000)) {
        if (!$process.HasExited) { $process.Kill() }
        $process.WaitForExit()
        throw "Build timed out in $stage"
    }
    $done = Join-Path $stage 'done.txt'
    if ($process.ExitCode -ne 0 -or !(Test-Path -LiteralPath $done) -or
        (Get-Content -Raw -LiteralPath $done).Trim() -ne 'PASS') {
        throw "WMAKE failed. Inspect $stage\build.log"
    }
} finally {
    $process.Dispose()
}
$log = Join-Path $stage 'build.log'
if (Select-String -LiteralPath $log -Pattern '^\s*(warning|(?:fatal )?error)[(!:]|[1-9][0-9]* (?:warnings?|errors?)\b') {
    throw "Reported tool diagnostic. Inspect $log"
}
$required = switch ($Target) {
    'all'     {
        'direct/trial.exe', 'direct/trial.map', 'archive/trial.exe', 'archive/trial.map',
        'replay/trial.exe', 'replay/trial.map', 'engine.lib'
    }
    'replay'  { 'replay/trial.exe', 'replay/trial.map' }
    'direct'  { 'direct/trial.exe', 'direct/trial.map' }
    'archive' { 'archive/trial.exe', 'archive/trial.map', 'engine.lib' }
    'engine'  { 'engine.lib' }
    'editor'  { 'editor.exe', 'editor.map', 'editor.lib', 'edhost.obj', 'editunit.obj' }
    'native'  { 'native.lib', 'engunit.obj' }
    'walls'   { 'walls.lib', 'wallunit.obj' }
    'movement' { 'movement.lib', 'moveunit.obj' }
    'game'    { 'interp.obj', 'intdraw.obj' }
}
foreach ($name in $required) {
    if (!(Get-Item -LiteralPath (Join-Path $stage $name)).Length) { throw "Empty build output $name" }
}
Write-Output $stage
