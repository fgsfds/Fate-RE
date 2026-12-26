[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Watcom,
    [ValidateSet('all', 'game', 'engine', 'direct', 'archive', 'replay', 'native', 'walls', 'movement', 'editor', 'palette', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'slopes', 'gamecore', 'startup', 'pcm', 'defaults', 'updates', 'scripts', 'streams', 'strings', 'paths', 'geometry', 'collide', 'render')]
    [string]$Target = 'all',
    [ValidateNotNullOrEmpty()][string]$Watcom100a,
    [ValidateNotNullOrEmpty()][string]$Tasm,
    [ValidateNotNullOrEmpty()][string]$SosLibrary
)
# Stage an isolated DOS filesystem. WMAKE owns compilation, archiving and linking.
$ErrorActionPreference = 'Stop'
$unit = switch ($Target) {
    'native' { 'engunit' }
    'walls'  { 'wallunit' }
    'movement' { 'moveunit' }
}
$archiveOnly = $unit -or $Target -eq 'gamecore'
if (($Target -eq 'render') -ne $PSBoundParameters.ContainsKey('Tasm')) {
    throw 'Supply -Tasm with the path to Turbo Assembler 3.1 for the render target only.'
}
if ($SosLibrary -and $Target -ne 'pcm') {
    throw 'Only the PCM comparison accepts -SosLibrary.'
}
if ($Target -in 'walls', 'collide', 'render', 'syncplay' -and [string]::IsNullOrWhiteSpace($Watcom100a)) {
    throw "The $Target target needs -Watcom100a with the DOS compiler kit."
}
if ($Target -notin 'walls', 'movement', 'editor', 'palette', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'slopes', 'geometry', 'gamecore', 'startup', 'collide', 'render', 'defaults', 'updates', 'scripts', 'streams', 'strings', 'paths' -and $PSBoundParameters.ContainsKey('Watcom100a')) {
    throw "The $Target target does not accept -Watcom100a."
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
$legacyLink = $Target -in 'palette', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'slopes', 'geometry', 'collide', 'render', 'startup', 'defaults', 'updates', 'scripts', 'streams', 'strings', 'paths' -and $Watcom100a
foreach ($path in $external.Keys) {
    if ($Target -eq 'menus' -and $path -eq 'lib386/math387r.lib') { continue }
    if ($Target -eq 'strings' -and $path -like '*.lib') { continue }
    if (($archiveOnly -or $legacyLink) -and $path -notin 'binw/wmake.exe', 'binw/wlib.exe' -and
        !($Target -in 'slopes', 'geometry', 'collide', 'render', 'updates', 'hmi', 'streams', 'strings' -and $path -eq 'binw/wasm.exe')) { continue }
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
# The routes, six HMI modules and projectile hit test match with WCC386
# 10.5. Keep compilation fixed to isolate the linker and runtime. The
# 10.0a control widens the hit tag and moves the second public by 11 bytes.
$fixedCompiler = $Target -in 'paths', 'hmi', 'scripts', 'streams', 'strings'
if ($Watcom100a -and !$fixedCompiler) {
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
if ($legacyLink) {
    # DOS WLINK 10.0 reads WLSYSTEM.LNK from BINB. Keep WMAKE and WLIB
    # on 10.5 and select the libraries and linker together.
    if ($fixedCompiler) {
        $pins = Get-Content -LiteralPath (Join-Path $root 'tools/data/watcom100a-compiler.json') -Raw |
            ConvertFrom-Json
        Copy-PinnedInput (Join-Path $Watcom100a 'bin/dos4gw.exe') 'binw/dos4gw.exe' $pins.'bin/dos4gw.exe'
    }
    New-Item -ItemType Directory -Path (Join-Path $stage 'binb') | Out-Null
    $legacy = @{
        'bin/wlink.exe' = '33379379fe3034b0083c4455b61600a841c7e97d9bd2dbb016176fd4536fb797'
        'bin/wlink.lnk' = 'f312c29d7fadd5823c0c64746ebc71845fa83198b591f8f3aae763deec990145'
        'binb/wlsystem.lnk' = '7efebd9bc495b68c1edcb4674e8d6fb188cbcdf355df8cd91f193a9a752c7bb9'
        'binb/wstub.exe' = '304f5f20b24894489363228d30ea8756025922eb9aecd929f10c2e3ac3e319f3'
        'lib386/dos/clib3r.lib' = '8241274ed4fd62f81b1524025cf0207245690241a340ba7388624145518a3eca'
        'lib386/dos/emu387.lib' = $bundled['watcom/lib386/dos/emu387.lib']
        'lib386/math387r.lib' = '0317ecaae6a4f993f991885466a15277c966c0b7e2be64ff9b0fc9812617a889'
    }
    foreach ($path in $legacy.Keys) {
        if ($Target -eq 'strings' -and $path -like '*.lib') { continue }
        if ($Target -eq 'menus' -and $path -in 'lib386/dos/emu387.lib', 'lib386/math387r.lib') { continue }
        $dest = $path -replace '^bin/', 'binw/'
        Copy-PinnedInput (Join-Path $Watcom100a $path) $dest $legacy[$path]
    }
} elseif (!$archiveOnly -and $Target -ne 'strings') {
    foreach ($path in 'lib386/dos/clib3r.lib', 'lib386/dos/emu387.lib') {
        if ($Target -eq 'menus' -and $path -eq 'lib386/dos/emu387.lib') { continue }
        Copy-PinnedInput (Join-Path $inputs "watcom/$path") $path $bundled["watcom/$path"]
    }
}
if ($Target -eq 'frontend') {
    if ($legacyLink) {
        Copy-PinnedInput (Join-Path $Watcom100a 'lib386/dos/graph.lib') 'lib386/dos/graph.lib' '93701eb6ae0d6bed268dc2b3217b5fe0b1da6ce43a9bea4b94c223b7ec4cc85e'
    } else {
        Copy-PinnedInput (Join-Path $inputs 'watcom/lib386/dos/graph.lib') 'lib386/dos/graph.lib' '95a4c2dd3b078e65f3793e0451b654abadf63ce0d73a5a5c53b9a9f78f087c04'
    }
}
if ($Target -eq 'startup') {
    # blast.c uses /fpi87. Both verified kits ship the same NOEMU387.
    $fpRoot = if ($legacyLink) { $Watcom100a } else { $Watcom }
    Copy-PinnedInput (Join-Path $fpRoot 'lib386/noemu387.lib') 'lib386/noemu387.lib' '21afb6e48ff0860fff42a55202770c5e844f2e860ab0d7c4b91bf4d8ce1d956a'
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
if ($Target -in 'netlink', 'syncplay', 'render') {
    $cacheSources = @{
        'src/cache/cacheunit.c' = 'cacheunt.c'
        'src/cache/cacheprefix.c' = 'cacheprf.c'
        'src/cache/initcache.c' = 'initcach.c'
        'src/cache/allocache.c' = 'allocach.c'
        'src/cache/agecache.c' = 'agecache.c'
        'src/cache/reportandexit.c' = 'report.c'
        'src/cache/initgroupfile.c' = 'initgr.c'
        'src/cache/uninitgroupfile.c' = 'uninitgr.c'
        'src/cache/kopen4load.c' = 'kopen4.c'
        'src/cache/kread.c' = 'kread.c'
        'src/cache/klseek.c' = 'klseek.c'
        'src/cache/kfilelength.c' = 'kfilelen.c'
        'src/cache/kclose.c' = 'kclose.c'
        'src/cache/messages_const.c' = 'msgconst.c'
        'src/cache/messages.c' = 'cachemsg.c'
        'src/cache/globals.c' = 'cacheglo.c'
    }
}
if ($Target -in 'netlink', 'syncplay') {
    $sources = @{
        'src/fate/network_initialize.c' = 'initnet.c'
        'src/fate/serial_shutdown.c' = 'serstop.c'
        'src/network/netsend.c' = 'netsend.c'
        'src/network/comsend.c' = 'comsend.c'
        'src/network/startcom.c' = 'startcom.c'
        'src/network/comhandler.c' = 'comhandl.c'
        'src/network/netinitconnection.c' = 'netinitc.c'
        'src/fate/network_join_request.c' = 'joinnet.c'
        'src/fate/network_ready.c' = 'netready.c'
        'src/network/output_queue_depth.c' = 'outqueue.c'
        'src/fate/network_socket.c' = 'ipxsock.c'
        'src/network/netuninitconnection.c' = 'netuninc.c'
        'src/network/sendpacket.c' = 'sendpack.c'
        'src/network/getpkt.c' = 'getpkt.c'
        'src/network/initcrc.c' = 'initcrc.c'
        'src/network/getcrc.c' = 'getcrc.c'
        'src/network/convalloc32.c' = 'convallo.c'
        'src/network/simulateint.c' = 'simint.c'
        'src/network/installbicomhandlers.c' = 'instbico.c'
        'src/network/uninstallbicomhandlers.c' = 'uninstbc.c'
        'src/network/netctrl.c' = 'netctrl.c'
        'src/fate/network_shutdown.c' = 'netstop.c'
        'src/network/ipxctx.c' = 'ipxctx.c'
        'src/network/serialin.c' = 'serialin.c'
        'src/network/netpkt.h' = 'netpkt.h'
        'src/network/netregs.h' = 'netregs.h'
        'src/network/defaults.c' = 'netdefs.c'
        'src/runtime/print_runtime_message.c' = 'rtprint.c'
        'src/fate/exit_callbacks.c' = 'exitcb.c'
        'src/fate/register_exit_callback.c' = 'exitreg.c'
        'src/fate/dpmi_real_mode_interrupt.c' = 'dpmirm.c'
        'src/fate/dpmi_real_mode_far_call.c' = 'dpmifar.c'
        'src/fate/engine_heap.c' = 'engheap.c'
        'src/fate/dpmiregs.h' = 'dpmiregs.h'
        'experiments/conventional/nethost.c' = 'nethost.c'
        'experiments/conventional/netstate.c' = 'netstate.c'
        'experiments/conventional/netlink.lst' = 'netlink.lst'
        'experiments/conventional/netlink.rsp' = 'netlink.rsp'
        'experiments/conventional/netalias.rsp' = 'netalias.rsp'
    }
}
if ($Target -eq 'syncplay') {
    $sources += @{
        'src/fate/add_listed_sprite.c' = 'add.c'
        'src/fate/move_listed_sprite.c' = 'movelist.c'
        'src/fate/input_snapshot.c' = 'inpsnap.c'
        'src/fate/process_gameplay_frame.c' = 'procfram.c'
        'src/fate/collect_input.c' = 'inp100.c'
        'src/fate/faketimerhandler.c' = 'faketick.c'
        'src/fate/receive_packets.c' = 'recvpkt.c'
        'src/fate/draw_map_overlays.c' = 'ov100.c'
        'src/fate/sprite_collision_move.c' = 'mvspr.c'
        'src/fate/synchronize_network_players.c' = 'netrsync.c'
        'src/fate/checksum_gameplay_state.c' = 'gamesum.c'
        'src/fate/finalize_board_state.c' = 'boardfin.c'
        'src/fate/movement.h' = 'movement.h'
        'src/fate/syncin.h' = 'syncin.h'
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'experiments/input_host.c' = 'inpstate.c'
        'experiments/conventional/synchost.c' = 'synchost.c'
        'experiments/conventional/syncplay.rsp' = 'syncplay.rsp'
        'experiments/conventional/syncbind.rsp' = 'syncbind.rsp'
    }
}
if ($Target -eq 'hmi') {
    $sources = @{
        'src/runtime/audio_driver_control.c' = 'hmictrl.c'
        'src/runtime/audio_driver_interface.c' = 'hmicaps.c'
        'src/runtime/audio_backend.c' = 'hmilock.c'
        'src/runtime/audio_driver_image.c' = 'hmiimage.c'
        'src/runtime/audio_workspace.c' = 'hmiwork.c'
        'src/runtime/audio_sample_start.c' = 'audstart.c'
        'src/runtime/audio_sample_controls.c' = 'audctrl.c'
        'src/runtime/audio_detector.c' = 'hmindet.c'
        'src/runtime/audio_error_messages.c' = 'hmierr.c'
        'src/runtime/audio_driver_init.c' = 'drvinit.c'
        'src/runtime/timer_callbacks.c' = 'timercb.c'
        'src/runtime/timer_irq_mask.c' = 'timerirq.c'
        'src/runtime/audio_range_markers.c' = 'hmimark.c'
        'src/runtime/timer_vector_noop.c' = 'tvnoop.c'
        'src/runtime/timer_state.c' = 'timstate.c'
        'src/runtime/audio_driver_state.c' = 'hmidata.c'
        'src/runtime/audio_dpmi_state.c' = 'dmstate.c'
        'src/runtime/audio_mixer_state.c' = 'mixstate.c'
        'src/runtime/mixbody.inc' = 'mixbody.inc'
        'experiments/conventional/mixserv.asm' = 'mixserv.asm'
        'src/runtime/hmidrv.h' = 'hmidrv.h'
        'src/runtime/hmisamp.h' = 'hmisamp.h'
        'src/runtime/hmitimer.h' = 'hmitimer.h'
        'src/runtime/timdata.h' = 'timdata.h'
        'experiments/conventional/hmihost.c' = 'hmihost.c'
        'experiments/conventional/hmi.lst' = 'hmi.lst'
        'experiments/conventional/hmi.rsp' = 'hmi.rsp'
    }
}
if ($Target -eq 'menus') {
    $sources = @{
        'src/fate/animation_defaults.c' = 'animdefs.c'
        'src/fate/text_archive_defaults.c' = 'arcdefs.c'
        'src/fate/level_defaults.c' = 'lvldefs.c'
        'src/fate/subsystem_state.c' = 'shutstat.c'
        'src/fate/subsys.h' = 'subsys.h'
        'src/fate/preload_game_tiles.c' = 'pretiles.c'
        'src/fate/initialize_game_subsystems.c' = 'gameinit.c'
        'src/fate/frame_prefix.c' = 'frameprf.c'
        'src/fate/shutdown.c' = 'shutdown.c'
        'src/fate/select_map.c' = 'selmap.c'
        'src/fate/game_loop.c' = 'gameloop.c'
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/fate/menu_defaults.c' = 'menudefs.c'
        'src/fate/text_selection.c' = 'itemsel.c'
        'src/fate/game_config.c' = 'gamecfg.c'
        'src/fate/gameset.h' = 'gameset.h'
        'src/fate/menurows.h' = 'menurows.h'
        'src/fate/main_menu_records.c' = 'capmain.c'
        'src/fate/configuration_menu_records.c' = 'cfgmenu.c'
        'src/fate/mouse_defaults.c' = 'mousedef.c'
        'src/fate/control_menu_records.c' = 'dlgstate.c'
        'src/fate/demo_menu.c' = 'demomenu.c'
        'src/fate/help_menu.c' = 'helpmenu.c'
        'src/fate/mouse_menu.c' = 'mouseui.c'
        'src/fate/mouse_scale.c' = 'mouscale.c'
        'src/fate/apply_mouse_button_binding.c' = 'mouseact.c'
        'src/fate/run_mouse_sensitivity_menu.c' = 'mousesen.c'
        'src/fate/run_mouse_button_menu.c' = 'mousebtn.c'
        'src/fate/run_mouse_settings.c' = 'mouseset.c'
        'src/fate/run_difficulty_menu.c' = 'diffmenu.c'
        'src/fate/run_audio_menu.c' = 'audmenu.c'
        'src/fate/run_control_limits_menu.c' = 'ctlmenu.c'
        'src/fate/audio_settings.c' = 'audset.c'
        'src/fate/audio_flags.c' = 'audflags.c'
        'src/fate/audio_levels.c' = 'audlevel.c'
        'src/fate/menus.c' = 'menuunit.c'
        'src/fate/trim_and_uppercase.c' = 'trimtext.c'
        'src/fate/game_menus.c' = 'gamemenu.c'
        'src/fate/menu_glyphs.c' = 'menugly.c'
        'src/fate/draw_status_banner.c' = 'statusbn.c'
        'src/fate/menu_render.c' = 'mnreturn.c'
        'src/fate/draw_menu_text.c' = 'menutext.c'
        'src/fate/draw_small_tile_text.c' = 'drawsml.c'
        'src/fate/menu_redraw.c' = 'menudraw.c'
        'src/fate/draw_intro_screen.c' = 'drawintr.c'
        'src/fate/draw_animated_intro.c' = 'animint.c'
        'src/fate/show_intro.c' = 'showintr.c'
        'src/fate/menusect.h' = 'menusect.h'
        'src/fate/advance_menu_animation.c' = 'menuanim.c'
        'src/fate/draw_menu_selection_marker.c' = 'mkrdraw.c'
        'src/fate/update_menu_selection.c' = 'menusel.c'
        'src/fate/cache_menu_tiles.c' = 'ctile.c'
        'src/fate/draw_menu_frame.c' = 'mnuframe.c'
        'src/fate/run_menu_loop.c' = 'menuloop.c'
        'src/fate/run_settings_menu.c' = 'setmenu.c'
        'src/fate/edit_save_slot_name.c' = 'savename.c'
        'src/fate/save_slot_preview.c' = 'svprev.c'
        'src/fate/save_menus.c' = 'savmenu.c'
        'src/fate/confirm_menu_action.c' = 'cfmact.c'
        'src/fate/mainmenu.c' = 'mainmenu.c'
        'src/fate/key_bindings.c' = 'keyunit.c'
        'src/fate/validate_key_binding.c' = 'keyvalid.c'
        'src/fate/confirm_reset_key_bindings.c' = 'cfmreset.c'
        'src/fate/run_key_binding_menu.c' = 'keybind.c'
        'src/fate/run_keyboard_settings.c' = 'keyset.c'
        'src/fate/keydata.h' = 'keydata.h'
        'src/fate/menuinit.h' = 'menuinit.h'
        'src/fate/bindmenu.h' = 'bindmenu.h'
        'src/fate/menurec.h' = 'menurec.h'
        'src/fate/menucall.h' = 'menucall.h'
        'src/fate/dosio.h' = 'dosio.h'
        'src/fate/saverow.h' = 'saverow.h'
        'experiments/conventional/menuhost.c' = 'menuhost.c'
        'experiments/conventional/386inite.asm' = '386inite.asm'
        'experiments/conventional/emu387.asm' = 'emu387.asm'
        'src/runtime/chp.asm' = 'fchop.asm'
        'src/runtime/ini87386.asm' = 'ini87386.asm'
        'experiments/conventional/__stos.asm' = '__stos.asm'
        'src/runtime/rtfill.inc' = 'rtfill.inc'
        'experiments/conventional/stk386.asm' = 'stk386.asm'
        'src/runtime/hook387.c' = 'hook387.c'
        'src/runtime/fpu_startup.asm' = 'dosinite.asm'
        'experiments/conventional/menus.lst' = 'menus.lst'
        'experiments/conventional/menus.rsp' = 'menus.rsp'
    }
}
if ($Target -in 'palette', 'frontend') {
    $sources = @{
        'src/engine/bmouse.h' = 'bmouse.h'
        'src/engine/getmousevalues.c' = 'mouse.c'
        'src/fate/presentation_input.c' = 'presinp.c'
        'src/fate/palette_fade.c' = 'palfade.c'
        'src/fate/palfade.h' = 'palfade.h'
        'src/fate/palette_fade_tables.c' = 'fadetab.c'
        'src/fate/run_palette_fade.c' = 'fadeloop.c'
        'src/fate/palette_fade_start.c' = 'palstart.c'
        'src/fate/palette_fade_in_entry.c' = 'fadeinen.c'
        'src/fate/palette_adjust.c' = 'paladj.c'
        'src/fate/update_palette_fade.c' = 'fadeupd.c'
        'src/fate/vgapal.h' = 'vgapal.h'
        'src/fate/wait_vertical_retrace.c' = 'waitret.c'
        'src/fate/write_vga_palette.c' = 'vgapal.c'
        'experiments/conventional/palhost.c' = 'palhost.c'
    }
    if ($Target -eq 'palette') {
        $sources['experiments/conventional/palette.rsp'] = 'palette.rsp'
    }
}
if ($Target -eq 'frontend') {
    $sources += @{
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/engine/getangle.c' = 'getangle.c'
        'src/engine/ksqrt.c' = 'ksqrt.c'
        'src/fate/animation_defaults.c' = 'animdefs.c'
        'src/fate/animation_prestep.c' = 'prestep.c'
        'src/fate/apply_video_mode.c' = 'applyvid.c'
        'src/fate/cd_audio.c' = 'cdaudio.c'
        'src/fate/command_line_help.c' = 'cmdhelp.c'
        'src/fate/dpmiregs.h' = 'dpmiregs.h'
        'src/fate/draw_weapon_overlay.c' = 'weapover.c'
        'src/fate/parse_startup_arguments.c' = 'launch.c'
        'src/fate/parse_video_mode.c' = 'vidparse.c'
        'src/fate/prompt_video_mode.c' = 'vidprmpt.c'
        'src/fate/setup_data.c' = 'setupdat.c'
        'src/fate/video_setup.c' = 'vidsetup.c'
        'src/fate/video_text.c' = 'vidtext.c'
        'src/fate/append_configuration_integer.c' = 'cfgins.c'
        'src/fate/append_configuration_section.c' = 'cfgapnd.c'
        'src/fate/append_configuration_value.c' = 'cfgapval.c'
        'src/fate/audio_attenuation.c' = 'audatten.c'
        'src/fate/audio_config.c' = 'audiocfg.c'
        'src/fate/audio_flags.c' = 'audflags.c'
        'src/fate/audio_levels.c' = 'audlevel.c'
        'src/fate/audio_pan.c' = 'audiopan.c'
        'src/fate/audio_settings.c' = 'audset.c'
        'src/fate/audio_shutdown.c' = 'audshut.c'
        'src/fate/audio_volume.c' = 'avol.c'
        'src/fate/cfgabi.h' = 'cfgabi.h'
        'src/fate/config_boolean_write.c' = 'cfgbool.c'
        'src/fate/config_close.c' = 'cfgclose.c'
        'src/fate/config_key.c' = 'cfgkey.c'
        'src/fate/config_open.c' = 'cfgopen.c'
        'src/fate/config_read.c' = 'cfgread.c'
        'src/fate/config_remove.c' = 'cfgrem.c'
        'src/fate/config_section.c' = 'cfgsect.c'
        'src/fate/config_value.c' = 'cfgcopy.c'
        'src/fate/configuration.c' = 'cfgunit.c'
        'src/fate/disabled_positioned_sound.c' = 'sndstub.c'
        'src/fate/dispatch_presentation.c' = 'dispres.c'
        'src/fate/dispatch_timing.c' = 'distime.c'
        'src/fate/dispatcher.c' = 'dispatch.c'
        'src/fate/dosio.h' = 'dosio.h'
        'src/fate/draw_status_text.c' = 'sttext.c'
        'src/fate/draw_view_border.c' = 'viewbdf.c'
        'src/fate/game_timer.c' = 'gametime.c'
        'src/fate/hex_digit.c' = 'hexdigit.c'
        'src/fate/hex_parse.c' = 'hexparse.c'
        'src/fate/initialize_game_audio.c' = 'audinit.c'
        'src/fate/initialize_sound_slots.c' = 'sndinit.c'
        'src/fate/interpolation.c' = 'interp.c'
        'src/fate/interpolation_draw.c' = 'intdraw.c'
        'src/fate/load_sound_archive.c' = 'sndindex.c'
        'src/fate/load_video_settings.c' = 'vidload.c'
        'src/fate/parse_configuration_integer.c' = 'cfgparse.c'
        'src/fate/play_sound.c' = 'playsnd.c'
        'src/fate/presentation_group.c' = 'presgrp.c'
        'src/fate/read_configuration_line.c' = 'cfgline.c'
        'src/fate/replace_configuration_value.c' = 'cfgnumb.c'
        'src/fate/sndslot.h' = 'sndslot.h'
        'src/fate/sound_stop.c' = 'sndstop.c'
        'src/fate/update_audio.c' = 'updaudio.c'
        'src/fate/video_settings_save.c' = 'vidset.c'
        'src/fate/video_settings.c' = 'vidcfg.c'
        'src/fate/viddefs.h' = 'viddefs.h'
        'src/fate/write_configuration_value.c' = 'cfgvalue.c'
        'src/runtime/far_move.c' = 'rtfmove.c'
        'experiments/conventional/fronthst.c' = 'fronthst.c'
        'src/runtime/near_heap_growth.c' = 'grownear.c'
        'src/runtime/adjust_break.c' = 'sbrk386.c'
        'src/runtime/rtbreak.h' = 'rtbreak.h'
        'experiments/conventional/front.rsp' = 'front.rsp'
        'experiments/conventional/front.lst' = 'front.lst'
    }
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
        'src/engine/wallfront.c' = 'walfrnt.c'
        'src/engine/plane_scan.c' = 'planes.c'
        'src/engine/transcol.c' = 'transcol.c'
        'src/engine/load_art_files.c' = 'loadart.c'
        'src/engine/screencapture.c' = 'scrncap.c'
        'src/engine/vgaport.h' = 'vgaport.h'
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
        'src/engine/vgaport.h' = 'vgaport.h'
        'src/engine/clear2dscreen.c' = 'clear2d.c'
        'src/engine/draw2dgrid.c' = 'grid2d.c'
        'src/engine/draw_2d_screen.c' = 'screen2d.c'
        'src/engine/printscreeninterrupt.c' = 'codehelp.c'
        'src/engine/editor_group.c' = 'editunit.c'
        'src/engine/editor16.c' = 'edvideo.c'
        'src/engine/lines.c' = 'lines.c'
        'experiments/conventional/edhost.c' = 'edhost.c'
        'experiments/conventional/editor.rsp' = 'editor.rsp'
    }
}
if ($Target -in 'slopes', 'geometry') {
    $sources = @{
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/scale4.h' = 'scale4.h'
        'src/engine/slpsqrt.h' = 'slpsqrt.h'
        'src/engine/slope_height.c' = 'slphgt.c'
        'src/engine/pallook.c' = 'pallook.c'
        'src/engine/animateoffs.c' = 'animate.c'
        'src/engine/grouscan.c' = 'grouscan.c'
        'experiments/conventional/returns.asm' = 'returns.asm'
        'experiments/conventional/slhost.c' = 'slhost.c'
    }
    if ($Target -eq 'geometry') {
        $sources += @{
            'src/engine/completemirror.c' = 'cmpmir.c'
            'experiments/conventional/mirret.asm' = 'mirret.asm'
            'src/engine/sectorofwall.c' = 'sectwall.c'
            'src/engine/alignslopes.c' = 'align.c'
            'src/engine/wall_projection.c' = 'wallproj.c'
            'experiments/conventional/geohost.c' = 'geohost.c'
            'experiments/conventional/geometry.rsp' = 'geometry.rsp'
        }
    } else {
        $sources['experiments/conventional/slopes.rsp'] = 'slopes.rsp'
    }
}
if ($Target -eq 'strings') {
    $orderedUnits = 'rtstrcpy', 'rtstrlen', 'rtmemst', 'rtatoi', 'rtitoa', 'rtmemmv',
                    'rtstric', 'asciiup', 'rtfill', 'rtstrupr', 'strfind', 'rttok',
                    'rtfmove', 'rtmemcpy', 'rtfmemcp', 'rtncpy', 'rtncmp', 'rtctype',
                    'delimmap', 'rtltoa', 'rtnicmp', 'rtstrchr', 'strstart'
    $sources = @{
        'src/runtime/strcpy.c' = 'rtstrcpy.c'
        'src/runtime/string_length.c' = 'rtstrlen.c'
        'src/runtime/fill_memory.c' = 'rtmemst.c'
        'src/runtime/atoi.c' = 'rtatoi.c'
        'src/runtime/itoa.c' = 'rtitoa.c'
        'src/runtime/move_memory.c' = 'rtmemmv.c'
        'src/runtime/compare_ascii_case.c' = 'rtstric.c'
        'src/runtime/ascii_uppercase.c' = 'asciiup.c'
        'src/runtime/strupr.c' = 'rtstrupr.c'
        'src/runtime/strstr.c' = 'strfind.c'
        'src/runtime/tokenize.c' = 'rttok.c'
        'src/runtime/far_move.c' = 'rtfmove.c'
        'src/runtime/memory_copy.c' = 'rtmemcpy.c'
        'src/runtime/far_memory_copy.c' = 'rtfmemcp.c'
        'src/runtime/strncpy.c' = 'rtncpy.c'
        'src/runtime/strncmp.c' = 'rtncmp.c'
        'src/runtime/character_types.c' = 'rtctype.c'
        'src/runtime/delimiter_map.c' = 'delimmap.c'
        'src/runtime/ltoa.c' = 'rtltoa.c'
        'src/runtime/compare_ascii_case_n.c' = 'rtnicmp.c'
        'src/runtime/find_character.c' = 'rtstrchr.c'
        'src/runtime/rtctype.h' = 'rtctype.h'
        'src/runtime/rtdigits.h' = 'rtdigits.h'
        'src/runtime/rtdiff.h' = 'rtdiff.h'
        'experiments/conventional/strstart.asm' = 'strstart.asm'
        'experiments/conventional/strings.rsp' = 'strings.rsp'
    }
}
if ($Target -eq 'streams') {
    $orderedUnits = 'openflag', 'rtdoopen', 'rtclose', 'rtfread', 'rtfclose', 'rttmp', 'rtdocls', 'rtfwrite',
                    'nearmal', 'rtmemst', 'rtopen', 'rtlseek', 'rtread', 'dosfree', 'clthunk', 'rtwrite',
                    'asciiup', 'rtfill', 'stdwrap', 'rtgetch', 'segread', 'dosint', 'rtfmove', 'dosacc', 'rtflen',
                    'asciilow', 'errno', 'alstream', 'rtrecycl', 'rtfseek', 'strmbuf', 'rawread', 'rtfgetc',
                    'pspsel', 'rtflush', 'cldesc', 'rtfputc', 'isatty', 'doserrno', 'iomode', 'rtstack',
                    'dosframe', 'erraddr', 'rttell', 'conread', 'dwrite', 'dosunlnk', 'dosio', 'dossstat',
                    'iohost', 'errvals', 'dosdesc', 'heapvars'
    $sources = @{
        'src/runtime/parse_stdio_mode.c' = 'openflag.c'
        'src/runtime/open_stdio_stream.c' = 'rtdoopen.c'
        'src/runtime/close_file.c' = 'rtclose.c'
        'src/runtime/stdio_read_items.c' = 'rtfread.c'
        'src/runtime/stdio_close.c' = 'rtfclose.c'
        'src/runtime/make_temporary_filename.c' = 'rttmp.c'
        'src/runtime/close_stream_resources.c' = 'rtdocls.c'
        'src/runtime/stdio_write_items.c' = 'rtfwrite.c'
        'src/runtime/seek_dos_descriptor.c' = 'rtlseek.c'
        'src/runtime/open_file.c' = 'rtopen.c'
        'src/runtime/read_descriptor.c' = 'rtread.c'
        'src/runtime/close_handle.c' = 'clthunk.c'
        'src/runtime/write_descriptor.c' = 'rtwrite.c'
        'src/runtime/stack_available.c' = 'rtstack.c'
        'src/runtime/ascii_uppercase.c' = 'asciiup.c'
        'src/runtime/stdio_helpers.c' = 'stdwrap.c'
        'src/runtime/ascii_lowercase.c' = 'asciilow.c'
        'src/runtime/errno.c' = 'errno.c'
        'src/runtime/allocate_stream.c' = 'alstream.c'
        'src/runtime/recycle_stream.c' = 'rtrecycl.c'
        'src/runtime/seek_stream.c' = 'rtfseek.c'
        'src/runtime/allocate_stream_buffer.c' = 'strmbuf.c'
        'src/runtime/stdio_read_character.c' = 'rtfgetc.c'
        'src/runtime/get_psp_selector.c' = 'pspsel.c'
        'src/runtime/flush_stream.c' = 'rtflush.c'
        'src/runtime/stdio_write_character.c' = 'rtfputc.c'
        'src/runtime/dos_errno.c' = 'doserrno.c'
        'src/runtime/error_addresses.c' = 'erraddr.c'
        'src/runtime/tell_descriptor.c' = 'rttell.c'
        'src/runtime/dos_stream_write.c' = 'dwrite.c'
        'src/runtime/getch.c' = 'rtgetch.c'
        'src/runtime/file_length.c' = 'rtflen.c'
        'src/runtime/read_descriptor_raw.c' = 'rawread.c'
        'src/runtime/close_descriptor.c' = 'cldesc.c'
        'src/runtime/detect_dos_device.c' = 'isatty.c'
        'src/runtime/dos_descriptor_mode.c' = 'iomode.c'
        'src/runtime/read_console_character.c' = 'conread.c'
        'src/runtime/remove_dos_file.c' = 'dosunlnk.c'
        'src/runtime/near_malloc.c' = 'nearmal.c'
        'src/runtime/dos_free.c' = 'dosfree.c'
        'src/runtime/fill_memory.c' = 'rtmemst.c'
        'src/runtime/near_heap_defaults.c' = 'heapvars.c'
        'src/runtime/heapreg.h' = 'heapreg.h'
        'src/runtime/dos_descriptor_defaults.c' = 'dosdesc.c'
        'src/runtime/dosmode.h' = 'dosmode.h'
        'src/runtime/doskey.h' = 'doskey.h'
        'src/runtime/dos_errno_values.c' = 'errvals.c'
        'src/runtime/refill_stream_buffer.c' = 'rtfillb.c'
        'src/runtime/seek_within_buffer.c' = 'bufseek.c'
        'src/runtime/rtstream.h' = 'rtstream.h'
        'src/fate/dpmiregs.h' = 'dpmiregs.h'
        'src/runtime/segread.c' = 'segread.c'
        'src/runtime/dos_interrupt.c' = 'dosint.c'
        'src/runtime/dos_access.c' = 'dosacc.c'
        'src/runtime/dos_search_status.c' = 'dossstat.c'
        'src/runtime/dosio.inc' = 'dosio.inc'
        'src/runtime/dosframe.inc' = 'dosframe.inc'
        'src/runtime/far_move.c' = 'rtfmove.c'
        'experiments/conventional/dosio.asm' = 'dosio.asm'
        'experiments/conventional/dosframe.asm' = 'dosframe.asm'
        'experiments/conventional/iohost.c' = 'iohost.c'
        'experiments/conventional/streams.rsp' = 'streams.rsp'
    }
}
if ($Target -in 'strings', 'streams') {
    $sources['src/runtime/rtfill.inc'] = 'rtfill.inc'
    $sources['experiments/conventional/rtfill.asm'] = 'rtfill.asm'
}
if ($Target -eq 'scripts') {
    $orderedUnits = 'lvlstub', 'boards', 'brdsp', 'boardact', 'numboard', 'adjpstat',
                   'prjhit', 'floupd', 'telterm', 'savboard', 'gamup', 'actdisp',
                   'inside', 'updsect', 'krand', 'ksqrt', 'statadj', 'randcrt',
                   'actstate', 'termdata', 'scrhost'
    $sources = @{
        'src/fate/empty_game_hooks.c' = 'lvlstub.c'
        'src/fate/level_scripts.c' = 'boards.c'
        'src/fate/level_script_board_5.c' = 'board5.c'
        'src/fate/level_script_board_7.c' = 'board7.c'
        'src/fate/level_script_dispatch.c' = 'brdsp.c'
        'src/fate/restore_board_actor_sprites.c' = 'boardact.c'
        'src/fate/game_error.c' = 'gamerr.c'
        'src/fate/numbered_board_loader.c' = 'numboard.c'
        'src/fate/adjust_player_status.c' = 'adjpstat.c'
        'src/fate/actor_initial_state.c' = 'actstate.c'
        'src/fate/boardids.h' = 'boardids.h'
        'src/fate/boardini.h' = 'boardini.h'
        'src/fate/actstate.h' = 'actstate.h'
        'src/fate/acttempl.h' = 'acttempl.h'
        'src/engine/inside.c' = 'inside.c'
        'src/engine/updatesector.c' = 'updsect.c'
        'src/engine/krand.c' = 'krand.c'
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/fate/projectile_hit.c' = 'prjhit.c'
        'src/fate/projectile_update.c' = 'projup.c'
        'src/fate/float_sprite_update.c' = 'floupd.c'
        'src/fate/float_sprite_spawn.c' = 'floatnew.c'
        'src/fate/teleport_terminals.c' = 'telterm.c'
        'src/fate/save_board_sprites.c' = 'savboard.c'
        'src/fate/discard_board_sprites.c' = 'disboard.c'
        'src/fate/gameplay_update.c' = 'gamup.c'
        'src/fate/actor_dispatch.c' = 'actdisp.c'
        'src/fate/adjust_status_value.c' = 'statadj.c'
        'src/engine/ksqrt.c' = 'ksqrt.c'
        'src/runtime/random.c' = 'randcrt.c'
        'src/fate/terminal_and_inventory_defaults.c' = 'termdata.c'
        'src/fate/terminal.h' = 'terminal.h'
        'experiments/conventional/scrhost.c' = 'scrhost.c'
        'experiments/conventional/scripts.rsp' = 'scripts.rsp'
    }
}
if ($Target -eq 'paths') {
    $sources = @{
        'src/fate/sprite_path_initializers.c' = 'brdpath.c'
        'src/fate/sprite_navigation_data.c' = 'navdata.c'
        'src/fate/navdata.h' = 'navdata.h'
        'src/fate/navtypes.h' = 'navtypes.h'
        'src/fate/route_sectors.c' = 'routesec.c'
        'src/fate/routes.h' = 'routes.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'experiments/conventional/rtehost.c' = 'rtehost.c'
        'experiments/conventional/routes.rsp' = 'routes.rsp'
        'experiments/conventional/pathhost.c' = 'pathhost.c'
        'experiments/conventional/paths.rsp' = 'paths.rsp'
    }
}
if ($Target -in 'defaults', 'updates') {
    $sources = @{
        'src/fate/initialize_board_actors.c' = 'actinit.c'
        'src/fate/init_object_sequences.c' = 'initseq.c'
        'src/fate/crushers.c' = 'crushers.c'
        'src/fate/crush.h' = 'crush.h'
        'src/fate/flatten_sprite.c' = 'flatsp.c'
        'src/fate/crush_view.c' = 'crushvw.c'
        'src/fate/advance_animation.c' = 'animstep.c'
        'src/fate/animation.c' = 'anim.c'
        'src/fate/animation_prestep.c' = 'prestep.c'
        'src/fate/interpolation.c' = 'interp.c'
        'src/fate/adjust_status_value.c' = 'statadj.c'
        'src/fate/boardini.h' = 'boardini.h'
        'src/fate/objseq.h' = 'objseq.h'
        'experiments/conventional/inithost.c' = 'inithost.c'
        'experiments/conventional/defaults.lst' = 'defaults.lst'
        'experiments/conventional/defaults.rsp' = 'defaults.rsp'
    }
    if ($Target -eq 'updates') {
        $sources += @{
            'src/runtime/rtstream.h' = 'rtstream.h'
            'src/runtime/dos_interrupt_vectors.c' = 'd_getvec.c'
            'src/runtime/set_interrupt_vector.c' = 'd_setvec.c'
            'src/runtime/format_stream.c' = 'fprtf.c'
            'src/runtime/float_fallback.c' = 'noefgfmt.c'
            'src/runtime/fatal_error.c' = 'xmsg.c'
            'src/fate/sprite_interaction.c' = 'pickup.c'
            'src/fate/weapon_animation.c' = 'wanim.c'
            'src/fate/animrow.h' = 'animrow.h'
            'src/fate/sprite_view.c' = 'sprview.c'
            'src/fate/tagcode.c' = 'tagcode.c'
            'src/fate/dispatch_hit_event.c' = 'hitdisp.c'
            'src/fate/game_input.c' = 'gamekeys.c'
            'src/fate/rotate_network_lead_player.c' = 'netlead.c'
            'src/fate/syncin.h' = 'syncin.h'
            'src/fate/install_keyboard_interrupt.c' = 'kbdinst.c'
            'src/fate/restore_keyboard_interrupt.c' = 'kbdrest.c'
            'src/fate/kbdvect.h' = 'kbdvect.h'
            'src/fate/keyboard_interrupt.c' = 'kbdirq.c'
            'src/fate/sectors_share_portal.c' = 'sectport.c'
            'src/engine/bgeom.h' = 'bgeom.h'
            'src/fate/animation_defaults.c' = 'animdefs.c'
            'src/fate/level_animation_data.c' = 'framedat.c'
            'src/fate/initialize_board_entry.c' = 'boardent.c'
            'src/fate/run_recorded_session.c' = 'playrec.c'
            'src/fate/input_snapshot.c' = 'inpsnap.c'
            'src/fate/initialize_board_sprite_state.c' = 'boardvp.c'
            'src/fate/find_spawn_position.c' = 'spawnpos.c'
            'src/fate/resolve_teleport_destination.c' = 'telepdst.c'
            'src/fate/teleport_sprite.c' = 'telepspr.c'
            'src/fate/copybuf.h' = 'copybuf.h'
            'src/fate/initialize_ripple_tables.c' = 'ripinit.c'
            'src/fate/animate_ripple_texture.c' = 'ripflow.c'
            'src/fate/interaction_configuration.c' = 'cfgdata.c'
            'src/engine/frame_timing.c' = 'frmtime.c'
            'src/engine/video_messages.c' = 'vidmsgs.c'
            'src/engine/inside.c' = 'inside.c'
            'src/engine/updatesector.c' = 'updsect.c'
            'src/runtime/random.c' = 'randcrt.c'
            'src/fate/save_game.c' = 'svgame.c'
            'src/fate/save_game_strings.c' = 'svtext.c'
            'src/fate/svtext.h' = 'svtext.h'
            'src/fate/svfields.h' = 'svfields.h'
            'src/fate/sprtmpl.h' = 'sprtmpl.h'
            'src/fate/interaction_sprite_templates.c' = 'sprdefs.c'
            'src/fate/actor_initial_state.c' = 'actstate.c'
            'src/fate/actstate.h' = 'actstate.h'
            'src/fate/acttempl.h' = 'acttempl.h'
            'src/engine/bsprite.h' = 'bsprite.h'
            'src/engine/initspritelists.c' = 'initspr.c'
            'src/engine/spritelists.c' = 'sprlists.c'
            'src/engine/spriteinsert.c' = 'insert.c'
            'src/engine/spritechange.c' = 'sprchang.c'
            'src/engine/ksqrt.c' = 'ksqrt.c'
            'src/engine/krecip.c' = 'krecip.c'
            'experiments/conventional/mirret.asm' = 'mirret.asm'
            'experiments/conventional/svhost.c' = 'svhost.c'
            'src/engine/clipinsidebox.c' = 'clbox.c'
            'src/engine/getangle.c' = 'getangle.c'
            'src/engine/krand.c' = 'krand.c'
            'experiments/conventional/uphost.c' = 'uphost.c'
            'experiments/conventional/updates.lst' = 'updates.lst'
            'experiments/conventional/updates.rsp' = 'updates.rsp'
        }
    }
}
if ($Target -eq 'pcm') {
    $sources = @{
        'experiments/conventional/pcmhost.c' = 'pcmhost.c'
        'experiments/conventional/pcm.rsp' = 'pcm.rsp'
    }
    if ($SosLibrary) {
        $hash = (Get-FileHash -LiteralPath $SosLibrary -Algorithm SHA256).Hash
        if ($hash -notin '284d392503609b21753b74c78d0ca5cee6ecf14694d55a8e9f0c239c5d164aa3',
                        '9b6aa90d6e3eee26678bf10c2403ac42ed54aab3a401f60aefaf8427c151b161') {
            throw 'Unrecognized SOSW1CR.LIB for the optional mixer comparison.'
        }
        Copy-PinnedInput $SosLibrary 'sosw1cr.lib' $hash
        $sources['experiments/conventional/pcmsos.rsp'] = 'pcmsos.rsp'
    }
}
if ($Target -in 'pcm', 'hmi') {
    $sources['src/runtime/audio_input_pcm.c'] = 'pcminput.c'
    $sources['src/runtime/audio_output_pcm.c'] = 'pcmaudio.c'
    $sources['src/runtime/mixstate.h'] = 'mixstate.h'
}
if ($Target -in 'gamecore', 'startup') {
    $sources = @{
        'src/fate/main_cleanup.c' = 'maincln.c'
        'src/fate/main.c' = 'fatemain.c'
        'src/fate/startup_group.c' = 'startgrp.c'
        'src/fate/restore_level_modifications.c' = 'levrest.c'
        'src/fate/save_level_modifications.c' = 'levsave.c'
        'src/fate/proximity_sprites.c' = 'proxupd.c'
        'src/fate/sprite_sequence_state.c' = 'sprseq.c'
        'src/fate/player_distance.c' = 'plyrdist.c'
        'src/fate/status_panel.c' = 'statpan.c'
        'src/fate/adjust_status_value.c' = 'statadj.c'
        'src/fate/spawn_counted_player_effect.c' = 'peffspn.c'
        'src/fate/melee_trigger.c' = 'melee.c'
        'src/fate/sprite_blast.c' = 'blast.c'
        'src/fate/append_sprite_event.c' = 'event.c'
        'src/fate/sprite_creation.c' = 'sprmake.c'
        'src/fate/lookup_record_value.c' = 'lookup.c'
        'src/fate/lookup_type_index.c' = 'type.c'
        'src/fate/sprtmpl.h' = 'sprtmpl.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/fate/record_lookups.c' = 'reclook.c'
        'src/fate/spawn_template_sprite.c' = 'spawn.c'
        'src/fate/levmods.h' = 'levmods.h'
        'src/fate/copybuf.h' = 'copybuf.h'
        'experiments/conventional/gamecore.lst' = 'gamecore.lst'
    }
    if ($Target -eq 'startup') {
        $sources['src/engine/ksqrt.c'] = 'ksqrt.c'
        $sources['src/fate/interaction_sprite_templates.c'] = 'sprdefs.c'
        $sources['experiments/conventional/gchost.c'] = 'gchost.c'
        $sources['experiments/conventional/startup.rsp'] = 'startup.rsp'
    }
}
if ($Target -in 'movement', 'collide') {
    $sources = @{
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/engine/clip_lines.c' = 'cliplins.c'
        'src/engine/vertical_range.c' = 'zrange.c'
        'src/engine/copytilepiece.c' = 'tilecopy.c'
        'src/engine/cansee.c' = 'vizporta.c'
        'src/engine/wall_push.c' = 'pushmove.c'
        'src/engine/preparemirror.c' = 'prepmir.c'
        'src/engine/movement_unit.c' = 'moveunit.c'
    }
}
if ($Target -eq 'collide') {
    $sources += @{
        'src/engine/slpsqrt.h' = 'slpsqrt.h'
        'src/engine/slope_height.c' = 'slphgt.c'
        'src/engine/raytrace.c' = 'raytrace.c'
        'src/engine/keepaway.c' = 'keepaway.c'
        'src/engine/clipadd.c' = 'clipadd.c'
        'src/engine/hitscan.c' = 'hit100.c'
        'src/engine/inside.c' = 'inside.c'
        'src/engine/clipinsideboxline.c' = 'clipline.c'
        'src/engine/clipinsidebox.c' = 'clbox.c'
        'src/engine/updatesector.c' = 'updsect.c'
        'src/engine/getangle.c' = 'getangle.c'
        'experiments/conventional/collide.lst' = 'collide.lst'
        'experiments/conventional/mvhost.c' = 'mvhost.c'
        'experiments/conventional/returns.asm' = 'returns.asm'
        'experiments/conventional/keepret.asm' = 'keepret.asm'
        'experiments/conventional/collide.rsp' = 'collide.rsp'
    }
}
if ($Target -eq 'render') {
    Copy-PinnedInput $Tasm 'binw/tasm.exe' '80534cd6a1e2c2b4376ae3f21954c6dbfa77a6998d5e0bf8b8bee6153f3174ea'
    $sources = @{
        'src/engine/raster.asm' = 'raster.asm'
        'src/engine/nextpage.c' = 'page100.c'
        'src/engine/load_palette.c' = 'loadpal.c'
        'src/engine/makepalookup.c' = 'palookmk.c'
        'src/engine/initialize_color_lookup.c' = 'palinit.c'
        'src/engine/stereo.c' = 'stereo.c'
        'src/engine/set_vga_vertical_timing.c' = 'vgavtime.c'
        'src/engine/drawmapview.c' = 'map100.c'
        'src/engine/rotated_sprite.c' = 'rot100.c'
        'src/engine/clippoly4.c' = 'clipfour.c'
        'src/engine/clip_automap_polygon.c' = 'clpoly.c'
        'src/fate/reset_vesa_state.c' = 'vesares.c'
        'src/fate/exit_callbacks.c' = 'exitcb.c'
        'src/fate/register_exit_callback.c' = 'exitreg.c'
        'src/fate/dpmi_real_mode_interrupt.c' = 'dpmirm.c'
        'src/fate/dpmi_real_mode_far_call.c' = 'dpmifar.c'
        'src/fate/dpmiregs.h' = 'dpmiregs.h'
        'src/fate/vesa.h' = 'vesa.h'
        'src/fate/vesa_bios.c' = 'vesabios.c'
        'src/fate/initialize_vesa_mode.c' = 'vesainit.c'
        'src/fate/select_vesa_draw_page.c' = 'vesapage.c'
        'src/fate/engine_heap.c' = 'engheap.c'
        'src/engine/bgeom.h' = 'bgeom.h'
        'src/engine/bsprite.h' = 'bsprite.h'
        'src/engine/scale4.h' = 'scale4.h'
        'src/engine/bufbyte.h' = 'bufbyte.h'
        'src/engine/vgaport.h' = 'vgaport.h'
        'src/engine/dmul14.h' = 'dmul14.h'
        'src/engine/slpsqrt.h' = 'slpsqrt.h'
        'src/engine/present_regions.c' = 'presregs.c'
        'src/engine/drawrooms.c' = 'rooms.c'
        'src/engine/sector_scan.c' = 'scanfull.c'
        'src/engine/wallfront.c' = 'walfrnt.c'
        'src/engine/spritewallfront.c' = 'sprfront.c'
        'src/engine/bunchfront.c' = 'bfront.c'
        'src/engine/wall_bunch.c' = 'wallbnch.c'
        'src/engine/prepwall.c' = 'prepwall.c'
        'src/engine/plane_scan.c' = 'planes.c'
        'src/engine/wall_columns.c' = 'wcols.c'
        'src/engine/transmaskwallscan.c' = 'transwal.c'
        'src/engine/hline.c' = 'hline.c'
        'src/engine/transcol.c' = 'transcol.c'
        'src/engine/load_art_files.c' = 'loadart.c'
        'src/engine/clipinsideboxline.c' = 'clipline.c'
        'src/engine/screencapture.c' = 'scrncap.c'
        'src/engine/copytilepiece.c' = 'tilecopy.c'
        'src/engine/drawmasks_projection.c' = 'drawproj.c'
        'src/engine/drawmaskwall.c' = 'maskdraw.c'
        'src/engine/world_sprite.c' = 'spr100.c'
        'src/engine/ceilspr.c' = 'ceilspr.c'
        'src/engine/wall_push.c' = 'pushmove.c'
        'src/engine/rotatepoint.c' = 'rotpoint.c'
        'src/engine/setbrightness.c' = 'setbrigh.c'
        'src/engine/draw_screen_text.c' = 'text256.c'
        'src/engine/print_text_16.c' = 'text16.c'
        'src/engine/completemirror.c' = 'cmpmir.c'
        'src/engine/fillpolygon.c' = 'fillpoly.c'
        'src/engine/wall_projection.c' = 'wallproj.c'
        'src/engine/slope_height.c' = 'slphgt.c'
        'src/engine/grouscan.c' = 'grouscan.c'
        'src/engine/animateoffs.c' = 'animate.c'
        'src/engine/pallook.c' = 'pallook.c'
        'src/engine/clipinsidebox.c' = 'clbox.c'
        'src/engine/inside.c' = 'inside.c'
        'src/engine/updatesector.c' = 'updsect.c'
        'src/engine/getangle.c' = 'getangle.c'
        'src/engine/ceilscan.c' = 'ceilscan.c'
        'src/engine/ceilhl.c' = 'ceilhl.c'
        'src/fate/load_build_map.c' = 'loadmap.c'
        'src/fate/save_build_map.c' = 'savemap.c'
        'src/engine/loadtables.c' = 'loadtabl.c'
        'src/engine/shutdown_video_engine.c' = 'vidshut.c'
        'src/engine/initksqrt.c' = 'sqrtinit.c'
        'src/engine/sprite_position.c' = 'sprpos.c'
        'src/engine/initspritelists.c' = 'initspr.c'
        'src/engine/spritelists.c' = 'sprlists.c'
        'src/engine/spriteinsert.c' = 'insert.c'
        'src/engine/spritechange.c' = 'sprchang.c'
        'src/engine/rebuild_view_angle_table.c' = 'viewang.c'
        'src/engine/ksqrt.c' = 'ksqrt.c'
        'src/engine/krecip.c' = 'krecip.c'
        'src/engine/neighbor_height.c' = 'neighz.c'
        'src/engine/dragpoint.c' = 'dragpt.c'
        'src/engine/lastwall.c' = 'lastwall.c'
        'src/engine/initialize_video_scanline.c' = 'vidscan.c'
        'src/engine/setgamemode_display.c' = 'mode100.c'
        'src/engine/frame_timing.c' = 'frmtime.c'
        'src/engine/setview.c' = 'setview.c'
        'src/engine/setxmode.c' = 'setxmode.c'
        'src/engine/pixels.c' = 'pixels.c'
        'src/engine/clear_viewport.c' = 'viewfill.c'
        'src/engine/clear_display_pages.c' = 'pagefill.c'
        'src/engine/setviewtotile.c' = 'viewtile.c'
        'src/engine/setviewback.c' = 'viewback.c'
        'src/engine/squarerotatetile.c' = 'tilerot.c'
        'src/engine/video_messages.c' = 'vidmsgs.c'
        'src/engine/viewfill.h' = 'viewfill.h'
        'experiments/conventional/render.c' = 'render.c'
        'experiments/conventional/rndhost.c' = 'rndhost.c'
        'experiments/conventional/returns.asm' = 'returns.asm'
        'src/engine/sectorofwall.c' = 'sectwall.c'
        'src/engine/alignslopes.c' = 'align.c'
        'experiments/conventional/render.rsp' = 'render.rsp'
    }
}
if ($Target -eq 'walls') {
    $sources = @{
        'src/engine/wall_columns.c' = 'wcols.c'
        'src/engine/print_text_16.c' = 'text16.c'
        'experiments/conventional/wallunit.c' = 'wallunit.c'
    }
}
if ($Target -in 'netlink', 'syncplay', 'render') { $sources += $cacheSources }
$runtimeStartup = $Target -in 'frontend', 'menus', 'hmi'
if ($runtimeStartup) {
    $sources += @{
        'src/runtime/spawn_fpu_callbacks.c' = 'chk8087.c'
        'src/runtime/initialize_arguments.c' = 'initargv.c'
        'src/runtime/environment_copy.c' = 'setenvp.c'
    }
}
if (@($sources.Values | Sort-Object -Unique).Count -ne $sources.Count) {
    throw 'Conflicting DOS source names'
}
foreach ($source in $sources.Keys) {
    Copy-Item -LiteralPath (Join-Path $root $source) -Destination (Join-Path $stage $sources[$source])
}
$isolated = $archiveOnly -or $Target -in 'editor', 'palette', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'slopes', 'pcm', 'defaults', 'updates', 'scripts', 'streams', 'strings', 'paths', 'geometry', 'collide', 'render', 'startup'
foreach ($item in 'makefile', 'common.rsp', 'direct.rsp', 'archive.rsp', 'replay.rsp', 'engine.lst',
                  'host.c', 'state.c', 'returns.asm') {
    if ($isolated -and $item -ne 'makefile') { continue }
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $item) -Destination $stage
}
# Check literal local includes at every depth in this flat stage. Read only
# the copies DOS sees. Do this before starting the emulator.
$files = Get-ChildItem -LiteralPath $stage -File | Where-Object { $_.Extension -in '.c', '.h' }
# WCC386 and TASM record local DOS file times in OMF dependency comments.
# Normalize only these fresh source copies. Incremental edits keep their times.
$sourceTime = [datetime]::new(2000, 1, 1, 12, 0, 0, [DateTimeKind]::Local)
if ($Target -eq 'render') {
    (Get-Item -LiteralPath (Join-Path $stage 'raster.asm')).LastWriteTime = $sourceTime
}
# The DOS build selects short include names. The alternate long forms in
# those same sources must map to the very same staged files.
$aliases = @{}
if ($Target -in 'palette', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'gamecore', 'startup', 'editor', 'render', 'scripts', 'streams', 'strings') {
    foreach ($path in $sources.Keys) {
        $aliases.Add([IO.Path]::GetFileName($path), $sources[$path])
    }
}
$includes = @{}
if ($Target -in 'hmi', 'streams', 'strings', 'menus') {
    $assemblyFiles = Get-ChildItem -LiteralPath $stage -File | Where-Object { $_.Extension -in '.asm', '.inc' }
    foreach ($file in $assemblyFiles) {
        $file.LastWriteTime = $sourceTime
        $includes[$file.Name] = @(foreach ($line in Get-Content -LiteralPath $file.FullName) {
            if ($line -notmatch '^\s*(?:include\s+(\S+)|%include\s+"([^"]+)")') { continue }
            $include = if ($Matches[1]) { $Matches[1] } else { $Matches[2] }
            if ($include -notin $assemblyFiles.Name) { throw "$($file.Name) includes missing file $include" }
            $include
        })
    }
}
foreach ($file in $files) {
    $file.LastWriteTime = $sourceTime
    $includes[$file.Name] = @()
    foreach ($line in Get-Content -LiteralPath $file.FullName) {
        if ($line -notmatch '^\s*#\s*include\s*"([^"]+)"') { continue }
        $name = $Matches[1]
        if ($name -notin $files.Name -and $aliases.ContainsKey($name)) { $name = $aliases[$name] }
        if ($name -notin $files.Name) { throw "$($file.Name) includes missing staged file $name" }
        $includes[$file.Name] += $name
    }
}
function Get-UnitInputs([string]$Source) {
    $seen = @{}
    $queue = [Collections.Generic.Queue[string]]::new()
    $queue.Enqueue($Source)
    while ($queue.Count) {
        $name = $queue.Dequeue()
        if ($seen.ContainsKey($name)) { continue }
        $seen[$name] = $true
        foreach ($child in $includes[$name]) { $queue.Enqueue($child) }
    }
    $seen.Keys
}
function Assert-UnitInputs([string]$Name, [string[]]$Expected) {
    if ($rules -notmatch "(?mi)^$Name\.obj\s*:\s*([^\r\n]+)") { throw "Missing $Name.obj rule" }
    $deps = $Matches[1].Trim() -split '\s+'
    if (Compare-Object -ReferenceObject $Expected -DifferenceObject $deps) {
        throw "$Name.obj prerequisites differ from its staged sources"
    }
}
if ($isolated) {
    $rules = (Get-Content -LiteralPath (Join-Path $stage 'makefile') -Raw) -replace '&\r?\n', ' '
    if ($Target -eq 'palette') {
        foreach ($object in 'palfade', 'vgapal', 'presinp', 'mouse', 'palhost') {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } elseif ($Target -in 'scripts', 'streams', 'strings') {
        foreach ($object in $orderedUnits) {
            $source = if ($includes.ContainsKey("$object.asm")) { "$object.asm" } else { "$object.c" }
            Assert-UnitInputs $object (Get-UnitInputs $source)
        }
    } elseif ($Target -eq 'paths') {
        foreach ($object in 'brdpath', 'navdata', 'pathhost', 'routesec', 'rtehost') {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } elseif ($Target -eq 'pcm') {
        foreach ($object in 'pcminput', 'pcmaudio', 'pcmhost') {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } elseif ($Target -eq 'render') {
        foreach ($object in 'rndhost', 'cacheunt', 'rot100', 'clipfour', 'map100', 'exitcb', 'exitreg', 'vidmsgs', 'render', 'sectwall', 'align', 'wallproj', 'slphgt', 'grouscan', 'pallook') {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } elseif ($Target -in 'slopes', 'geometry') {
        $members = 'grouscan', 'pallook', 'animate', 'slphgt'
        if ($Target -eq 'geometry') {
            $members += 'geohost', 'cmpmir', 'sectwall', 'align', 'wallproj'
        } else {
            $members += 'slhost'
        }
        foreach ($object in $members) {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } elseif ($Target -in 'gamecore', 'startup', 'frontend', 'menus', 'hmi', 'netlink', 'syncplay', 'defaults', 'updates', 'collide') {
        $library = switch ($Target) {
            'frontend' { 'front' }
            'menus' { 'menus' }
            'hmi' { 'hmi' }
            'netlink' { 'netlink' }
            'syncplay' { 'netlink' }
            'defaults' { 'defaults' }
            'updates' { 'updates' }
            'collide' { 'collide' }
            default { 'gamecore' }
        }
        if ($rules -notmatch "(?mi)^$library\.lib\s*:\s*([^\r\n]+)") { throw "Missing $library.lib rule" }
        $deps = $Matches[1].Trim() -split '\s+'
        $members = @(Get-Content -LiteralPath (Join-Path $stage "$library.lst") | ForEach-Object {
            if ($_ -notmatch '^\-\+([a-z0-9_]{1,8})\.obj$') { throw "Invalid WLIB input $_" }
            $Matches[1]
        })
        [array]::Reverse($members)
        $objects = @($members | ForEach-Object { "$_.obj" })
        if (($members | Sort-Object -Unique).Count -ne $members.Count -or
            ($objects + "$library.lst") -join ' ' -ne ($deps -join ' ')) {
            throw "WLIB order differs from the $library.lib prerequisites"
        }
        if ($Target -eq 'collide') { $members += 'moveunit', 'mvhost' }
        if ($Target -eq 'updates') {
            if ($rules -notmatch '(?mi)^SVHEADERS\s*=\s*(.+)$') { throw 'Missing slot header list' }
            $rules = $rules.Replace('$(SVHEADERS)', $Matches[1].Trim())
            $members += 'actinit', 'initseq', 'crushers', 'flatsp', 'crushvw', 'inpsnap', 'boardent',
                        'playrec', 'boardvp', 'spawnpos', 'telepdst', 'telepspr', 'ripinit', 'ripflow',
                        'animstep', 'anim', 'gamekeys', 'loadslot', 'saveslot', 'prestep', 'interp',
                        'statadj', 'frmtime', 'clbox', 'krand', 'inside', 'getangle', 'ksqrt', 'krecip',
                        'sprlists', 'updsect', 'randcrt', 'animdefs', 'framedat', 'actstate', 'svtext',
                        'sprdefs', 'cfgdata', 'vidmsgs', 'svhost', 'uphost', 'sprret',
                        'd_getvec', 'd_setvec', 'fprtf', 'noefgfmt', 'xmsg'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($Target -eq 'defaults') {
            $members += 'interp', 'statadj', 'inithost'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($Target -in 'netlink', 'syncplay') {
            $members += 'engheap', 'netstate', 'nethost'
            if ($Target -eq 'syncplay') {
                $members += 'add', 'movelist', 'inpsnap', 'procfram', 'inp100', 'faketick',
                            'recvpkt', 'ov100', 'mvspr', 'netrsync', 'gamesum', 'boardfin', 'synchost'
            }
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($Target -eq 'hmi') {
            $members += 'timerirq', 'hmimark', 'tvnoop', 'timstate', 'hmidata', 'hmihost',
                        'dmstate', 'mixstate', 'mixserv', 'pcminput', 'pcmaudio'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($Target -eq 'menus') {
            $members += 'itemsel', 'gamecfg', 'animdefs', 'arcdefs', 'menudefs', 'capmain', 'cfgmenu',
                        'dlgstate', 'gameinit', 'shutstat', 'frameprf', 'lvldefs', 'audset', 'menuhost',
                        '386inite', 'emu387', 'fchop', 'dosinite', 'hook387', 'stk386', '__stos', 'ini87386'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($Target -eq 'startup') { $members += 'ksqrt', 'sprdefs', 'gchost' }
        if ($Target -eq 'frontend') {
            $members += 'setupdat', 'animdefs', 'ksqrt', 'getangle', 'mouse', 'vgapal', 'rtfmove', 'fronthst', 'grownear', 'sbrk386'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        if ($runtimeStartup) {
            $members += 'chk8087', 'initargv', 'setenvp'
            $objects = @($members | ForEach-Object { "$_.obj" })
        }
        foreach ($object in $members) {
            $source = switch ($object) {
                'loadslot' { 'svgame.c' }
                'saveslot' { 'svgame.c' }
                'sprret'   { 'mirret.asm' }
                'emu387'   { 'emu387.asm' }
                '__stos'   { '__stos.asm' }
                'stk386'   { 'stk386.asm' }
                'ini87386' { 'ini87386.asm' }
                '386inite' { '386inite.asm' }
                'fchop'    { 'fchop.asm' }
                'dosinite' { 'dosinite.asm' }
                'mixserv'  { 'mixserv.asm' }
                default    { "$object.c" }
            }
            Assert-UnitInputs $object (Get-UnitInputs $source)
        }
    } elseif ($Target -eq 'editor') {
        foreach ($object in 'editunit', 'edhost') {
            Assert-UnitInputs $object (Get-UnitInputs "$object.c")
        }
    } else {
        Assert-UnitInputs $unit $files.Name
    }
}
if ($Target -eq 'menus') {
    # The pinned NASM is a Windows binary. Both WMAKE processes read the
    # same rules. All compilation, library creation and linking stay in DOS.
    New-Item -ItemType Directory -Path (Join-Path $stage 'binnt') | Out-Null
    Copy-PinnedInput (Join-Path $Watcom 'binnt/wmake.exe') 'binnt/wmake.exe' '0bcf15db07ebb0c716a0dd77b0458c7b582624167742e604d22024c8caf2fc7f'
    Copy-PinnedInput (Join-Path $inputs 'nasm/nasm.exe') 'binnt/nasm.exe' '04ec2385879f7e1c45dbe76c4020970555de48eeb97c23f59620ede061328f51'
    Push-Location -LiteralPath $stage
    try {
        & .\binnt\wmake.exe menuasm *> nasm.log
        if ($LASTEXITCODE -ne 0) {
            throw "NASM build failed. Inspect $stage\nasm.log"
        }
        # WLIB puts each input's DOS file time into the archive. Use the same
        # reproducible stage time as the source files before building it.
        foreach ($obj in '386inite.obj', 'emu387.obj', 'dosinite.obj', 'fchop.obj', 'stk386.obj', '__stos.obj', 'ini87386.obj') {
            (Get-Item -LiteralPath $obj).LastWriteTime = $sourceTime
        }
    } finally {
        Pop-Location
    }
}
$dosPath = if ($legacyLink) { 'C:\BINW;C:\BINB;Z:\' } else { 'C:\BINW;Z:\' }
$makeTarget = if ($SosLibrary) { 'pcmpair' } else { $Target }
if ($legacyLink -and ($runtimeStartup -or $Target -eq 'updates')) {
    # Reproduce the verified small-model library objects with 10.5
    # while exercising the older compiler on the game units.
    New-Item -ItemType Directory -Path (Join-Path $stage 'bin105') | Out-Null
    foreach ($file in 'wcc386.exe', 'w32run.exe') {
        Copy-PinnedInput (Join-Path $inputs "watcom/binw/$file") "bin105/$file" $bundled["watcom/binw/$file"]
    }
    $makeTarget += ' CC105=bin105\wcc386'
}
@"
@echo off
set WATCOM=C:
set PATH=$dosPath
wmake $makeTarget > build.log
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
# Another build can start during staging. Only terminate our own timed-out process.
$waiting = [Diagnostics.Stopwatch]::StartNew()
while (Get-Process -Name 'DOSBox*' -ErrorAction SilentlyContinue) {
    if ($waiting.Elapsed.TotalSeconds -ge 120) { throw 'Timed out waiting for DOSBox to exit.' }
    Start-Sleep -Milliseconds 500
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
if ($Target -eq 'render') {
    $assembly = Get-Content -LiteralPath $log
    foreach ($kind in 'Error', 'Warning') {
        if (@($assembly -match "^$kind messages:\s+None\s*$").Count -ne 1) {
            throw "Expected a clean Turbo Assembler report. Inspect $log"
        }
    }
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
    'palette' { 'palette.exe', 'palette.map', 'palette.lib', 'palhost.obj', 'palfade.obj', 'vgapal.obj', 'presinp.obj', 'mouse.obj' }
    'slopes' { 'slopes.exe', 'slopes.map', 'slopes.lib', 'slhost.obj', 'returns.obj',
               'grouscan.obj', 'pallook.obj', 'animate.obj', 'slphgt.obj' }
    'geometry' { 'geometry.exe', 'geometry.map', 'geometry.lib', 'geohost.obj', 'returns.obj',
                 'mirret.obj', 'cmpmir.obj', 'sectwall.obj', 'slphgt.obj', 'align.obj', 'wallproj.obj', 'grouscan.obj',
                 'pallook.obj', 'animate.obj' }
    'editor'  { 'editor.exe', 'editor.map', 'editor.lib', 'edhost.obj', 'editunit.obj' }
    'native'  { 'native.lib', 'engunit.obj' }
    'walls'   { 'walls.lib', 'wallunit.obj' }
    { $_ -in 'scripts', 'streams', 'strings' } {
        "$Target.exe", "$Target.map"
        foreach ($unit in $orderedUnits) { "$unit.obj" }
    }
    'paths'   { 'paths.exe', 'paths.map', 'paths.lib', 'pathhost.obj', 'brdpath.obj', 'navdata.obj',
                'routes.exe', 'routes.map', 'routesec.obj', 'rtehost.obj' }
    'defaults' { 'defaults.exe', 'defaults.map', 'defaults.lib'; $objects }
    'updates' { 'updates.exe', 'updates.map', 'updates.lib', 'rtsrc.lib'; $objects }
    'pcm' { 'pcm.exe', 'pcm.map', 'pcm.lib', 'pcmhost.obj', 'pcminput.obj', 'pcmaudio.obj' }
    'netlink' { 'netlink.exe', 'netlink.map', 'netlink.lib'; $objects }
    'syncplay' { 'syncplay.exe', 'syncplay.map', 'netlink.lib'; $objects }
    'hmi' { 'hmi.exe', 'hmi.map', 'hmi.lib', 'pcm.lib', 'rtstart.lib'; $objects }
    'menus' { 'menus.exe', 'menus.map', 'menus.lib', 'hooks.lib', 'lib386/dos/emu387.lib', 'lib386/math387r.lib', 'rtstart.lib', 'rtasm.lib'; $objects }
    'frontend' { 'front.exe', 'front.map', 'front.lib', 'rtstart.lib', 'rtheap.lib'; $objects }
    'gamecore' { 'gamecore.lib'; $objects }
    'startup' { 'startup.exe', 'startup.map', 'gamecore.lib', 'ksqrt.obj', 'sprdefs.obj', 'gchost.obj'; $objects }
    'movement' { 'movement.lib', 'moveunit.obj' }
    'render' { 'render.exe', 'render.map', 'render.lib', 'cacheunt.obj', 'raster.obj', 'rot100.obj', 'clipfour.obj', 'map100.obj', 'rndhost.obj', 'returns.obj', 'render.obj',
               'exitcb.obj', 'exitreg.obj', 'vidmsgs.obj', 'sectwall.obj', 'align.obj',
               'wallproj.obj', 'slphgt.obj', 'grouscan.obj', 'pallook.obj' }
    'collide' { 'collide.exe', 'collide.map', 'collide.lib', 'movement.lib', 'mvhost.obj', 'moveunit.obj',
                'returns.obj', 'keepret.obj', 'slphgt.obj', 'raytrace.obj', 'keepaway.obj', 'clipadd.obj',
                'hit100.obj', 'inside.obj', 'clipline.obj', 'clbox.obj', 'updsect.obj', 'getangle.obj' }
    'game'    { 'interp.obj', 'intdraw.obj' }
}
if ($SosLibrary) { $required += 'pcmsos.exe', 'pcmsos.map' }
foreach ($name in $required) {
    if (!(Get-Item -LiteralPath (Join-Path $stage $name)).Length) { throw "Empty build output $name" }
}
Write-Output $stage
