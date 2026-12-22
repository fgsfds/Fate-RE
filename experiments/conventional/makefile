# Isolated DOS Watcom link experiment. Run inside the stage only.
CC = wcc386
AS = wasm
AR = wlib
LD = wlink
CFLAGS = /4r /s /or /bt=dos
HOSTFLAGS = /4r /s /os /bt=dos
GAME = interp.obj intdraw.obj
BUILD = ksqrt.obj krand.obj slphgt.obj
SUPPORT = host.obj state.obj returns.obj

all : direct archive replay .SYMBOLIC

direct : direct\trial.exe .SYMBOLIC

archive : archive\trial.exe .SYMBOLIC

replay : replay\trial.exe .SYMBOLIC

game : $(GAME) .SYMBOLIC

engine : engine.lib .SYMBOLIC

# Compile the shared-return trial independently of the three link targets.
native : native.lib .SYMBOLIC

# First consecutive source modules after the CODE trap. WLIB prepends
# modules, so the response list runs in reverse physical order.
gamecore : gamecore.lib .SYMBOLIC

startgrp.obj : startgrp.c maincln.c fatemain.c
    $(CC) startgrp.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

levrest.obj : levrest.c levmods.h
levsave.obj : levsave.c levmods.h
proxupd.obj : proxupd.c
    $(CC) proxupd.c /3r /s /or /bt=dos /fo=$@

sprseq.obj : sprseq.c
    $(CC) sprseq.c /3r /s /or /bt=dos /fo=$@

plyrdist.obj : plyrdist.c
statpan.obj : statpan.c
statadj.obj : statadj.c
peffspn.obj : peffspn.c
    $(CC) peffspn.c /3r /s /or /oa /bt=dos /fo=$@

melee.obj : melee.c
blast.obj : blast.c
    $(CC) blast.c $(CFLAGS) /fpi87 /fo=$@

event.obj : event.c
reclook.obj : reclook.c
spawn.obj : spawn.c copybuf.h

gamecore.lib : startgrp.obj levrest.obj levsave.obj proxupd.obj sprseq.obj &
               plyrdist.obj statpan.obj statadj.obj peffspn.obj melee.obj &
               blast.obj event.obj reclook.obj spawn.obj gamecore.lst
    $(AR) gamecore.lib /n /b @gamecore.lst

paths : paths.exe .SYMBOLIC

# Keep each board entry intact without coalescing common instruction tails.
brdpath.obj : brdpath.c navdata.h
    $(CC) brdpath.c /4r /s /zm /bt=dos /fo=$@

navdata.obj : navdata.c navdata.h

pathhost.obj : pathhost.c navdata.h
    $(CC) pathhost.c $(HOSTFLAGS) /fo=$@

paths.lib : brdpath.obj navdata.obj
    $(AR) paths.lib /n /b +navdata.obj +brdpath.obj

paths.exe : pathhost.obj paths.lib paths.rsp
    $(LD) @paths.rsp

defaults : defaults.exe .SYMBOLIC

actinit.obj : actinit.c boardini.h
initseq.obj : initseq.c objseq.h

inithost.obj : inithost.c boardini.h objseq.h
    $(CC) inithost.c $(HOSTFLAGS) /fo=$@

defaults.lib : actinit.obj initseq.obj
    $(AR) defaults.lib /n /b +initseq.obj +actinit.obj

defaults.exe : inithost.obj defaults.lib defaults.rsp
    $(LD) @defaults.rsp

pcm : pcm.exe .SYMBOLIC

pcminput.obj : pcminput.c
    $(CC) pcminput.c /3r /s /bt=dos /fo=$@

pcmaudio.obj : pcmaudio.c
    $(CC) pcmaudio.c /4r /s /bt=dos /fo=$@

pcmhost.obj : pcmhost.c
    $(CC) pcmhost.c $(HOSTFLAGS) /fo=$@

pcm.lib : pcminput.obj pcmaudio.obj
    $(AR) pcm.lib /n /b +pcmaudio.obj +pcminput.obj

pcm.exe : pcmhost.obj pcm.lib pcm.rsp
    $(LD) @pcm.rsp

palette : palette.exe .SYMBOLIC

palfade.obj : palfade.c palfade.h fadetab.c fadeloop.c palstart.c &
              fadeinen.c paladj.c fadeupd.c vgapal.h
    $(CC) palfade.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

vgapal.obj : vgapal.c vgapal.h waitret.c
    $(CC) vgapal.c $(CFLAGS) /os /dFATE_DOS_SHORT_NAMES /fo=$@

presinp.obj : presinp.c bmouse.h
mouse.obj : mouse.c bmouse.h

palhost.obj : palhost.c palfade.h
    $(CC) palhost.c $(HOSTFLAGS) /fo=$@

palette.lib : presinp.obj palfade.obj vgapal.obj mouse.obj
    $(AR) palette.lib /n /b +presinp.obj +palfade.obj +vgapal.obj +mouse.obj

palette.exe : palhost.obj palette.lib palette.rsp
    $(LD) @palette.rsp

slopes : slopes.exe .SYMBOLIC

grouscan.obj : grouscan.c bgeom.h scale4.h
pallook.obj : pallook.c
animate.obj : animate.c
slphgt.obj : slphgt.c slpsqrt.h

slhost.obj : slhost.c bgeom.h
    $(CC) slhost.c $(HOSTFLAGS) /fo=$@

slopes.lib : grouscan.obj pallook.obj animate.obj slphgt.obj
    $(AR) slopes.lib /n /b +grouscan.obj +pallook.obj +animate.obj +slphgt.obj

slopes.exe : slhost.obj returns.obj slopes.lib slopes.rsp
    $(LD) @slopes.rsp

# Retain the adjacent engine blocks in source order. The two utility
# members can be pulled from their library on demand.
geometry : geometry.exe .SYMBOLIC

cmpmir.obj : cmpmir.c
sectwall.obj : sectwall.c
align.obj : align.c
wallproj.obj : wallproj.c

geohost.obj : geohost.c slhost.c bgeom.h
    $(CC) geohost.c $(HOSTFLAGS) /fo=$@

geometry.lib : pallook.obj animate.obj
    $(AR) geometry.lib /n /b +pallook.obj +animate.obj

geometry.exe : geohost.obj returns.obj mirret.obj cmpmir.obj &
               sectwall.obj slphgt.obj align.obj &
               wallproj.obj grouscan.obj geometry.lib geometry.rsp
    $(LD) @geometry.rsp

editor : editor.exe .SYMBOLIC

editunit.obj : editunit.c edvideo.c lines.c line256.c line16.c modes16.c &
               clear2d.c grid2d.c screen2d.c bgeom.h bsprite.h vgaport.h
    $(CC) editunit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

edhost.obj : edhost.c bgeom.h bsprite.h
    $(CC) edhost.c $(HOSTFLAGS) /fo=$@

editor.lib : editunit.obj
    $(AR) editor.lib /n /b +editunit.obj

editor.exe : edhost.obj editor.lib editor.rsp
    $(LD) @editor.rsp

# The collision trial uses the 10.0a compiler for all engine sources.
# Movement stays in its own archive to preserve the shared compiler return.
collide : collide.exe .SYMBOLIC

hit100.obj : hit100.c bgeom.h bsprite.h
inside.obj : inside.c
clipline.obj : clipline.c
clipadd.obj : clipadd.c
keepaway.obj : keepaway.c
raytrace.obj : raytrace.c

mvhost.obj : mvhost.c bgeom.h bsprite.h
    $(CC) mvhost.c $(HOSTFLAGS) /fo=$@

collide.lib : slphgt.obj raytrace.obj keepaway.obj clipadd.obj hit100.obj inside.obj clipline.obj
    $(AR) collide.lib /n /b +slphgt.obj +raytrace.obj +keepaway.obj +clipadd.obj +hit100.obj +inside.obj +clipline.obj

collide.exe : mvhost.obj returns.obj keepret.obj movement.lib collide.lib collide.rsp
    $(LD) @collide.rsp

movement : movement.lib .SYMBOLIC

moveunit.obj : moveunit.c bgeom.h bsprite.h cliplins.c zrange.c

movement.lib : moveunit.obj
    $(AR) movement.lib /n /b +moveunit.obj

# This stage uses the 10.0a compiler for the whole translation unit.
walls : walls.lib .SYMBOLIC

wallunit.obj : wallunit.c wcols.c text16.c

walls.lib : wallunit.obj
    $(AR) walls.lib /n /b +wallunit.obj

engunit.obj : engunit.c bgeom.h dmul14.h scale4.h bufbyte.h vgaport.h &
             walfrnt.c planes.c transcol.c loadart.c clipline.c scrncap.c maskdraw.c &
             ceilspr.c ceilscan.c ceilhl.c rotpoint.c &
             palinit.c setbrigh.c fillpoly.c tilecopy.c pushmove.c

native.lib : engunit.obj
    $(AR) native.lib /n /b +engunit.obj

.c.obj :
    $(CC) $< $(CFLAGS) /fo=$@

.asm.obj :
    $(AS) -3r -fo=$@ $<

# Keep the link harness on separate flags.
host.obj : host.c
    $(CC) host.c $(HOSTFLAGS) /fo=$@

state.obj : slpsqrt.h

engine.lib : $(BUILD) engine.lst
    $(AR) engine.lib /n /b @engine.lst

direct\trial.exe : $(GAME) $(BUILD) $(SUPPORT) direct.rsp common.rsp
    $(LD) @direct.rsp

archive\trial.exe : $(GAME) engine.lib $(SUPPORT) archive.rsp common.rsp
    $(LD) @archive.rsp

# Same explicit objects in the order observed in archive\trial.map.
replay\trial.exe : $(GAME) $(BUILD) $(SUPPORT) replay.rsp common.rsp
    $(LD) @replay.rsp
