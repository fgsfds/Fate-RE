# Isolated DOS Watcom link experiment. Run inside the stage only.
CC = wcc386
CC105 = $(CC)
AS = wasm
AR = wlib
LD = wlink
CFLAGS = /4r /s /or /bt=dos
HOSTFLAGS = /4r /s /os /bt=dos
STREAMFLAGS = /4r /s /or /ms /r /bt=dos
STRINGFLAGS = /4r /ms /r /s /fpc /zl /zld /bt=dos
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

sprmake.obj : sprmake.c event.c reclook.c lookup.c type.c spawn.c copybuf.h sprtmpl.h bsprite.h
    $(CC) sprmake.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
sprdefs.obj : sprdefs.c sprtmpl.h

gamecore.lib : startgrp.obj levrest.obj levsave.obj proxupd.obj sprseq.obj &
               plyrdist.obj statpan.obj statadj.obj peffspn.obj melee.obj &
               blast.obj sprmake.obj gamecore.lst
    $(AR) gamecore.lib /n /b @gamecore.lst

# Pass the whole archive to WLINK. The entry point is the game's main.
startup : startup.exe .SYMBOLIC

ksqrt.obj : ksqrt.c
# Keep the link-only callbacks distinct so a misdirected call is detectable.
gchost.obj : gchost.c
    $(CC) gchost.c /4r /s /od /bt=dos /fo=$@

startup.exe : gamecore.lib ksqrt.obj sprdefs.obj gchost.obj startup.rsp
    $(LD) @startup.rsp

paths : paths.exe routes.exe .SYMBOLIC

# Keep each board entry intact without coalescing common instruction tails.
brdpath.obj : brdpath.c navdata.h navtypes.h
    $(CC) brdpath.c /4r /s /zm /bt=dos /fo=$@

navdata.obj : navdata.c navdata.h

pathhost.obj : pathhost.c navtypes.h
    $(CC) pathhost.c $(HOSTFLAGS) /fo=$@

paths.lib : brdpath.obj navdata.obj
    $(AR) paths.lib /n /b +navdata.obj +brdpath.obj

paths.exe : pathhost.obj paths.lib paths.rsp
    $(LD) @paths.rsp

# Link the actual dispatcher against the same 25 providers as the control.
routesec.obj : routesec.c routes.h bsprite.h navtypes.h

rtehost.obj : rtehost.c routes.h bsprite.h navtypes.h
    $(CC) rtehost.c $(HOSTFLAGS) /fo=$@

routes.exe : rtehost.obj routesec.obj paths.lib routes.rsp
    $(LD) @routes.rsp

defaults : defaults.exe .SYMBOLIC

actinit.obj : actinit.c boardini.h
initseq.obj : initseq.c objseq.h

crushers.obj : crushers.c crush.h
flatsp.obj : flatsp.c crush.h
crushvw.obj : crushvw.c
animstep.obj : animstep.c
anim.obj : anim.c
prestep.obj : prestep.c

inithost.obj : inithost.c boardini.h objseq.h crush.h
    $(CC) inithost.c $(HOSTFLAGS) /fo=$@

defaults.lib : actinit.obj initseq.obj crushers.obj flatsp.obj crushvw.obj &
               animstep.obj anim.obj prestep.obj defaults.lst
    $(AR) defaults.lib /n /b @defaults.lst

defaults.exe : defaults.lib interp.obj statadj.obj inithost.obj defaults.rsp
    $(LD) @defaults.rsp

# Self-contained string and memory routines. Keep the CODE order in strings.rsp.
strings : strings.exe .SYMBOLIC

rtstrcpy.obj : rtstrcpy.c
    $(CC) rtstrcpy.c $(STRINGFLAGS) /or /nm=strcpy /fo=$@
rtstrlen.obj : rtstrlen.c
    $(CC) rtstrlen.c $(STRINGFLAGS) /or /os /nm=strlen /fo=$@
rtatoi.obj : rtatoi.c rtctype.h
    $(CC) rtatoi.c $(STRINGFLAGS) /os /nm=atoi /fo=$@
rtitoa.obj : rtitoa.c rtdigits.h
    $(CC) rtitoa.c $(STRINGFLAGS) /or /nm=itoa /fo=$@
rtmemmv.obj : rtmemmv.c
    $(CC) rtmemmv.c $(STRINGFLAGS) /or /nm=memmove /fo=$@
rtstric.obj : rtstric.c rtdiff.h
    $(CC) rtstric.c $(STRINGFLAGS) /or /nm=stricmp /fo=$@
rtfill.obj : rtfill.asm rtfill.inc
strstart.obj : strstart.asm
rtstrupr.obj : rtstrupr.c
    $(CC) rtstrupr.c $(STRINGFLAGS) /or /nm=strupr /fo=$@
strfind.obj : strfind.c
    $(CC) strfind.c $(STRINGFLAGS) /or /nm=strstr /fo=$@
rttok.obj : rttok.c
    $(CC) rttok.c $(STRINGFLAGS) /or /ol /nm=strtok /fo=$@
# /ot keeps the instructions but changes both alignments to paragraph.
# /or alone reproduces the byte-aligned CODE in the historical library.
rtmemcpy.obj : rtmemcpy.c
    $(CC) rtmemcpy.c $(STRINGFLAGS) /or /nm=memcpy /fo=$@
rtfmemcp.obj : rtfmemcp.c
    $(CC) rtfmemcp.c $(STRINGFLAGS) /or /nm=fmemcpy /fo=$@
rtncpy.obj : rtncpy.c
    $(CC) rtncpy.c $(STRINGFLAGS) /or /nm=strncpy /fo=$@
rtncmp.obj : rtncmp.c
    $(CC) rtncmp.c $(STRINGFLAGS) /or /nm=strncmp /fo=$@
rtctype.obj : rtctype.c rtctype.h
    $(CC) rtctype.c $(STRINGFLAGS) /or /nm=istable /fo=$@
delimmap.obj : delimmap.c
    $(CC) delimmap.c $(STRINGFLAGS) /or /nm=bits /fo=$@
rtltoa.obj : rtltoa.c rtdigits.h
    $(CC) rtltoa.c $(STRINGFLAGS) /or /nm=ltoa /fo=$@
rtnicmp.obj : rtnicmp.c rtdiff.h
    $(CC) rtnicmp.c $(STRINGFLAGS) /or /nm=strnicmp /fo=$@
rtstrchr.obj : rtstrchr.c
    $(CC) rtstrchr.c $(STRINGFLAGS) /or /nm=strchr /fo=$@
strings.exe : rtstrcpy.obj rtstrlen.obj rtmemst.obj rtatoi.obj rtitoa.obj rtmemmv.obj &
              rtstric.obj asciiup.obj rtfill.obj rtstrupr.obj strfind.obj rttok.obj &
              rtfmove.obj rtmemcpy.obj rtfmemcp.obj rtncpy.obj rtncmp.obj rtctype.obj &
              delimmap.obj rtltoa.obj rtnicmp.obj rtstrchr.obj strstart.obj strings.rsp
    $(LD) @strings.rsp

# Stream services stay in demo order, including adjacent helper entries.
streams : streams.exe .SYMBOLIC

openflag.obj : openflag.c
rtdoopen.obj : rtdoopen.c rtstream.h
rtclose.obj : rtclose.c rtstream.h
rtfread.obj : rtfread.c rtstream.h
    $(CC) rtfread.c $(STREAMFLAGS) /fo=$@
rtfclose.obj : rtfclose.c rtstream.h
rttmp.obj : rttmp.c
rtdocls.obj : rtdocls.c rtstream.h
rtfwrite.obj : rtfwrite.c rtstream.h
    $(CC) rtfwrite.c $(STREAMFLAGS) /fo=$@
nearmal.obj : nearmal.c heapreg.h
    $(CC) nearmal.c $(STREAMFLAGS) /fo=$@
rtmemst.obj : rtmemst.c
    $(CC) rtmemst.c $(STREAMFLAGS) /ot /fo=$@
dosfree.obj : dosfree.c heapreg.h
    $(CC) dosfree.c $(STREAMFLAGS) /ol /fo=$@
heapvars.obj : heapvars.c heapreg.h
rtopen.obj : rtopen.c dosmode.h
    $(CC) rtopen.c $(STREAMFLAGS) /fo=$@
rtlseek.obj : rtlseek.c
    $(CC) rtlseek.c /4r /s /bt=dos /fo=$@
rtread.obj : rtread.c dosmode.h
    $(CC) rtread.c $(STREAMFLAGS) /fo=$@
clthunk.obj : clthunk.c
rtwrite.obj : rtwrite.c dosmode.h
    $(CC) rtwrite.c $(STREAMFLAGS) /fo=$@
rtstack.obj : rtstack.c
    $(CC) rtstack.c /4r /s /bt=dos /fo=$@
asciiup.obj : asciiup.c
stdwrap.obj : stdwrap.c rtstream.h
asciilow.obj : asciilow.c
errno.obj : errno.c
alstream.obj : alstream.c rtstream.h
rtrecycl.obj : rtrecycl.c rtstream.h
rtfseek.obj : rtfseek.c bufseek.c rtstream.h
    $(CC) rtfseek.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
strmbuf.obj : strmbuf.c rtstream.h
rtfgetc.obj : rtfgetc.c rtfillb.c rtstream.h
    $(CC) rtfgetc.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
pspsel.obj : pspsel.c
rtflush.obj : rtflush.c rtstream.h
rtfputc.obj : rtfputc.c rtstream.h
doserrno.obj : doserrno.c
erraddr.obj : erraddr.c
rttell.obj : rttell.c
dwrite.obj : dwrite.c
    $(CC) dwrite.c $(STREAMFLAGS) /fo=$@
iohost.obj : iohost.c rtstream.h
    $(CC) iohost.c $(HOSTFLAGS) /fo=$@
errvals.obj : errvals.c

rtgetch.obj : rtgetch.c doskey.h
rtflen.obj : rtflen.c
rawread.obj : rawread.c
    $(CC) rawread.c $(STREAMFLAGS) /fo=$@
cldesc.obj : cldesc.c dosmode.h
isatty.obj : isatty.c
iomode.obj : iomode.c dosmode.h
conread.obj : conread.c doskey.h
dosunlnk.obj : dosunlnk.c
dosdesc.obj : dosdesc.c dosmode.h
    $(CC) dosdesc.c /4r /s /or /os /bt=dos /fo=$@

segread.obj : segread.c dpmiregs.h
dosint.obj : dosint.c dpmiregs.h
# Small model keeps the caller's selectors. Loop optimization uses the
# ascending word-copy path and backward byte loop in the same function.
rtfmove.obj : rtfmove.c
    $(CC) rtfmove.c /4r /s /or /ol /ms /r /fpc /zl /zld /nm=fmemmove /bt=dos /fo=$@
dosacc.obj : dosacc.c
dosframe.obj : dosframe.asm dosframe.inc
dosio.obj : dosio.asm dosio.inc
dossstat.obj : dossstat.c

streams.exe : openflag.obj rtdoopen.obj rtclose.obj rtfread.obj rtfclose.obj rttmp.obj rtdocls.obj rtfwrite.obj &
              nearmal.obj rtmemst.obj rtopen.obj rtlseek.obj rtread.obj dosfree.obj clthunk.obj rtwrite.obj &
              asciiup.obj rtfill.obj stdwrap.obj rtgetch.obj segread.obj dosint.obj rtfmove.obj dosacc.obj rtflen.obj &
              asciilow.obj errno.obj alstream.obj rtrecycl.obj rtfseek.obj strmbuf.obj rawread.obj rtfgetc.obj &
              pspsel.obj rtflush.obj cldesc.obj rtfputc.obj isatty.obj doserrno.obj iomode.obj rtstack.obj &
              dosframe.obj erraddr.obj rttell.obj conread.obj dwrite.obj dosunlnk.obj dosio.obj dossstat.obj &
              iohost.obj errvals.obj dosdesc.obj heapvars.obj streams.rsp
    $(LD) @streams.rsp

# Level hooks have distinct entry points even when they share a body.
scripts : scripts.exe .SYMBOLIC

lvlstub.obj : lvlstub.c
    $(CC) lvlstub.c $(CFLAGS) /zm /fo=$@
boards.obj : boards.c board5.c board7.c bsprite.h bgeom.h boardids.h boardini.h
    $(CC) boards.c $(CFLAGS) /zm /dFATE_DOS_SHORT_NAMES /fo=$@
brdsp.obj : brdsp.c boardids.h boardini.h
boardact.obj : boardact.c gamerr.c boardids.h boardini.h bgeom.h bsprite.h acttempl.h
    $(CC) boardact.c /4r /s /bt=dos /dFATE_DOS_SHORT_NAMES /fo=$@
numboard.obj : numboard.c boardids.h boardini.h bgeom.h bsprite.h
adjpstat.obj : adjpstat.c bsprite.h
prjhit.obj : prjhit.c projup.c bsprite.h bgeom.h boardids.h boardini.h
    $(CC) prjhit.c /3r /s /or /bt=dos /dFATE_DOS_SHORT_NAMES /fo=$@
floupd.obj : floupd.c floatnew.c bsprite.h bgeom.h
    $(CC) floupd.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
telterm.obj : telterm.c terminal.h
savboard.obj : savboard.c disboard.c bsprite.h boardids.h boardini.h
    $(CC) savboard.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
gamup.obj : gamup.c bsprite.h bgeom.h boardids.h boardini.h
actdisp.obj : actdisp.c bsprite.h boardids.h boardini.h
    $(CC) actdisp.c /4r /s /bt=dos /fo=$@
termdata.obj : termdata.c terminal.h
scrhost.obj : scrhost.c boardids.h boardini.h bgeom.h bsprite.h
    $(CC) scrhost.c $(HOSTFLAGS) /fo=$@

scripts.exe : lvlstub.obj boards.obj brdsp.obj boardact.obj numboard.obj adjpstat.obj &
              prjhit.obj floupd.obj telterm.obj savboard.obj gamup.obj actdisp.obj &
              inside.obj updsect.obj krand.obj ksqrt.obj statadj.obj randcrt.obj &
              actstate.obj termdata.obj scrhost.obj scripts.rsp
    $(LD) @scripts.rsp

# Board updates, input and slot transfers. Both directions use the same
# record declarations and the same storage for the initialized fields.
updates : updates.exe .SYMBOLIC

pickup.obj : pickup.c
wanim.obj : wanim.c animrow.h syncin.h
sprview.obj : sprview.c
tagcode.obj : tagcode.c
hitdisp.obj : hitdisp.c
gamekeys.obj : gamekeys.c netlead.c syncin.h kbdinst.c kbdrest.c kbdvect.h &
               kbdirq.c sectport.c bgeom.h
krand.obj : krand.c
animdefs.obj : animdefs.c
framedat.obj : framedat.c animrow.h
boardent.obj : boardent.c
playrec.obj : playrec.c syncin.h
    $(CC) playrec.c /3r /s /or /bt=dos /fo=$@
boardvp.obj : boardvp.c
spawnpos.obj : spawnpos.c
telepdst.obj : telepdst.c
telepspr.obj : telepspr.c bsprite.h copybuf.h
ripinit.obj : ripinit.c
ripflow.obj : ripflow.c
cfgdata.obj : cfgdata.c
frmtime.obj : frmtime.c
randcrt.obj : randcrt.c
sprlists.obj : sprlists.c initspr.c insert.c sprchang.c bsprite.h
krecip.obj : krecip.c
actstate.obj : actstate.c actstate.h acttempl.h
svtext.obj : svtext.c svtext.h
SVHEADERS = svfields.h syncin.h boardini.h actstate.h acttempl.h bsprite.h sprtmpl.h
loadslot.obj : svgame.c svtext.h bgeom.h $(SVHEADERS)
    $(CC) svgame.c $(CFLAGS) /dLOAD_GAME /fo=$@
saveslot.obj : svgame.c svtext.h bgeom.h $(SVHEADERS)
    $(CC) svgame.c $(CFLAGS) /fo=$@
svhost.obj : svhost.c $(SVHEADERS)
    $(CC) svhost.c $(HOSTFLAGS) /fo=$@
sprret.obj : mirret.asm
    $(AS) -3r -dSPRITE_RETURN -fo=$@ mirret.asm
uphost.obj : uphost.c inithost.c boardini.h objseq.h crush.h syncin.h kbdvect.h
    $(CC) uphost.c $(HOSTFLAGS) /fo=$@

updates.lib : pickup.obj wanim.obj sprview.obj tagcode.obj hitdisp.obj updates.lst
    $(AR) updates.lib /n /b @updates.lst

# Keep WCC386 10.5 for the small-model runtime in both link trials.
RTFLAGS = $(STRINGFLAGS) /or /zp1

d_getvec.obj : d_getvec.c
    $(CC105) d_getvec.c $(RTFLAGS) /nm=d_getvec /fo=$@
d_setvec.obj : d_setvec.c
    $(CC105) d_setvec.c $(RTFLAGS) /nm=d_setvec /fo=$@
fprtf.obj : fprtf.c rtstream.h
    $(CC105) fprtf.c $(RTFLAGS) /nm=fprtf /fo=$@
noefgfmt.obj : noefgfmt.c
    $(CC105) noefgfmt.c $(RTFLAGS) /nm=noefgfmt /fo=$@
xmsg.obj : xmsg.c
    $(CC105) xmsg.c $(RTFLAGS) /nm=xmsg /fo=$@

rtsrc.lib : d_getvec.obj d_setvec.obj fprtf.obj noefgfmt.obj xmsg.obj
    $(AR) $@ /n /b -+xmsg.obj -+noefgfmt.obj -+fprtf.obj -+d_setvec.obj -+d_getvec.obj

# Each consumer resolves its own startup entry through WLINK library search.
chk8087.obj : chk8087.c
    $(CC105) chk8087.c $(RTFLAGS) /nm=chk8087 /fo=$@
initargv.obj : initargv.c
    $(CC105) initargv.c $(RTFLAGS) /ola /nm=initargv /fo=$@
setenvp.obj : setenvp.c
    $(CC105) setenvp.c $(RTFLAGS) /ola /nm=setenvp /fo=$@

rtstart.lib : chk8087.obj initargv.obj setenvp.obj
    $(AR) $@ /n /b -+setenvp.obj -+initargv.obj -+chk8087.obj

updates.exe : updates.lib rtsrc.lib actinit.obj initseq.obj crushers.obj flatsp.obj crushvw.obj &
              inpsnap.obj boardent.obj playrec.obj boardvp.obj spawnpos.obj telepdst.obj telepspr.obj &
              ripinit.obj ripflow.obj animstep.obj anim.obj gamekeys.obj loadslot.obj saveslot.obj &
              prestep.obj frmtime.obj inside.obj updsect.obj randcrt.obj cfgdata.obj vidmsgs.obj &
              interp.obj statadj.obj clbox.obj krand.obj getangle.obj ksqrt.obj krecip.obj sprlists.obj &
              animdefs.obj framedat.obj actstate.obj svtext.obj sprdefs.obj svhost.obj uphost.obj sprret.obj updates.rsp
    $(LD) @updates.rsp

pcm : pcm.exe .SYMBOLIC

pcmpair : pcm.exe pcmsos.exe .SYMBOLIC

pcmsos.exe : pcmhost.obj sosw1cr.lib pcmsos.rsp
    $(LD) @pcmsos.rsp

pcminput.obj : pcminput.c mixstate.h
    $(CC) pcminput.c /3r /s /bt=dos /fo=$@

pcmaudio.obj : pcmaudio.c
    $(CC) pcmaudio.c /4r /s /bt=dos /fo=$@

pcmhost.obj : pcmhost.c
    $(CC) pcmhost.c $(HOSTFLAGS) /fo=$@

pcm.lib : pcminput.obj pcmaudio.obj
    $(AR) pcm.lib /n /b +pcmaudio.obj +pcminput.obj

pcm.exe : pcmhost.obj pcm.lib pcm.rsp
    $(LD) @pcm.rsp

# Consecutive interpolation, presentation, audio, configuration and video.
frontend : front.exe .SYMBOLIC

grownear.obj : grownear.c rtbreak.h
    $(CC105) grownear.c $(RTFLAGS) /nm=grownear /ol /fo=$@

sbrk386.obj : sbrk386.c rtbreak.h
    $(CC105) sbrk386.c $(RTFLAGS) /nm=sbrk386 /ol /fo=$@

rtheap.lib : grownear.obj sbrk386.obj
    $(AR) $@ /n /b -+sbrk386.obj -+grownear.obj

interp.obj : interp.c
intdraw.obj : intdraw.c
sttext.obj : sttext.c
viewbdf.obj : viewbdf.c
presgrp.obj : presgrp.c bsprite.h audatten.c audiocfg.c audiopan.c audshut.c &
             avol.c cfgabi.h sndstub.c dispres.c distime.c dosio.h &
             gametime.c audinit.c sndinit.c sndindex.c playsnd.c sndslot.h &
             sndstop.c updaudio.c
    $(CC) presgrp.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

dispatch.obj : dispatch.c
audset.obj : audset.c audflags.c audlevel.c
    $(CC) audset.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

cfgunit.obj : cfgunit.c cfgins.c cfgapnd.c cfgapval.c cfgabi.h cfgbool.c &
             cfgclose.c cfgkey.c cfgopen.c cfgread.c cfgrem.c cfgsect.c &
             cfgcopy.c dosio.h hexdigit.c hexparse.c cfgparse.c cfgline.c &
             cfgnumb.c cfgvalue.c
    $(CC) cfgunit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

vidcfg.obj : vidcfg.c viddefs.h vidload.c vidset.c dosio.h
    $(CC) vidcfg.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

vidsetup.obj : vidsetup.c viddefs.h vidtext.c vidparse.c vidprmpt.c applyvid.c cmdhelp.c launch.c
    $(CC) vidsetup.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

setupdat.obj : setupdat.c viddefs.h
cdaudio.obj : cdaudio.c dosio.h dpmiregs.h
weapover.obj : weapover.c

fronthst.obj : fronthst.c palhost.c palfade.h sndslot.h bsprite.h
    $(CC) fronthst.c /4r /s /od /bt=dos /fo=$@

front.lib : interp.obj intdraw.obj sttext.obj viewbdf.obj presgrp.obj &
           dispatch.obj audset.obj cfgunit.obj presinp.obj palfade.obj &
           vidcfg.obj vidsetup.obj cdaudio.obj prestep.obj weapover.obj front.lst
    $(AR) front.lib /n /b @front.lst

front.exe : setupdat.obj front.lib animdefs.obj ksqrt.obj getangle.obj mouse.obj &
           vgapal.obj rtfmove.obj fronthst.obj rtstart.lib rtheap.lib front.rsp
    $(LD) @front.rsp

# Preserve the cross-function epilogues and switch table alignment.
menus : menus.exe .SYMBOLIC

menuunit.obj : menuunit.c trimtext.c gamemenu.c menugly.c statusbn.c &
               mnreturn.c menutext.c drawsml.c menudraw.c drawintr.c &
               animint.c showintr.c menusect.h menuanim.c mkrdraw.c menusel.c ctile.c mnuframe.c &
               menuloop.c setmenu.c savename.c svprev.c savmenu.c cfmact.c &
               mainmenu.c menurec.h menucall.h saverow.h dosio.h
    $(CC) menuunit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

keyunit.obj : keyunit.c keyvalid.c cfmreset.c keybind.c keyset.c keydata.h &
              bindmenu.h menuinit.h menurec.h menurows.h menucall.h
    $(CC) keyunit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

itemsel.obj : itemsel.c dosio.h
gamecfg.obj : gamecfg.c dosio.h gameset.h
demomenu.obj : demomenu.c menuinit.h menurec.h
helpmenu.obj : helpmenu.c menuinit.h menucall.h menurec.h
mouseui.obj : mouseui.c menuinit.h menurec.h keydata.h gameset.h bindmenu.h menucall.h &
              mouscale.c mouseact.c mousesen.c mousebtn.c mouseset.c
    $(CC) mouseui.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
diffmenu.obj : diffmenu.c menuinit.h menurec.h
audmenu.obj : audmenu.c menuinit.h menucall.h menurec.h
ctlmenu.obj : ctlmenu.c menuinit.h menucall.h menurec.h
arcdefs.obj : arcdefs.c
menudefs.obj : menudefs.c
lvldefs.obj : lvldefs.c
shutstat.obj : shutstat.c subsys.h
gameinit.obj : gameinit.c pretiles.c subsys.h
    $(CC) gameinit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
frameprf.obj : frameprf.c shutdown.c selmap.c gameloop.c bgeom.h subsys.h
    $(CC) frameprf.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
capmain.obj : capmain.c menurows.h menurec.h
cfgmenu.obj : cfgmenu.c menurows.h menurec.h mousedef.c
    $(CC) cfgmenu.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@
dlgstate.obj : dlgstate.c menurows.h menurec.h gameset.h

menuhost.obj : menuhost.c saverow.h menurec.h bgeom.h bsprite.h
    $(CC) menuhost.c /4r /s /od /bt=dos /fo=$@

# Run the NASM rules with host WMAKE before starting DOS WMAKE.
NASM = binnt\nasm.exe -f obj -Ox -Werror
menuasm : 386inite.obj emu387.obj dosinite.obj fchop.obj stk386.obj __stos.obj ini87386.obj .SYMBOLIC

stk386.obj : stk386.asm
    $(NASM) -o $@ stk386.asm

__stos.obj : __stos.asm rtfill.inc
    $(NASM) -o $@ __stos.asm

ini87386.obj : ini87386.asm
    $(NASM) -o $@ ini87386.asm

rtasm.lib : stk386.obj __stos.obj ini87386.obj
    $(AR) $@ /n /b -+ini87386.obj -+__stos.obj -+stk386.obj

emu387.obj : emu387.asm
    $(NASM) -o $@ emu387.asm

386inite.obj : 386inite.asm
    $(NASM) -o $@ 386inite.asm

dosinite.obj : dosinite.asm
    $(NASM) -o $@ dosinite.asm

fchop.obj : fchop.asm
    $(NASM) -o $@ fchop.asm

lib386\math387r.lib : dosinite.obj fchop.obj
    $(AR) $@ /n /b -+fchop.obj -+dosinite.obj

lib386\dos\emu387.lib : 386inite.obj emu387.obj
    $(AR) $@ /n /b -+emu387.obj -+386inite.obj

hook387.obj : hook387.c
    $(CC105) hook387.c $(STRINGFLAGS) /or /nm=hook387 /fo=$@

hooks.lib : hook387.obj
    $(AR) $@ /n /b -+hook387.obj

menus.lib : menuunit.obj keyunit.obj demomenu.obj helpmenu.obj mouseui.obj diffmenu.obj audmenu.obj ctlmenu.obj menus.lst
    $(AR) menus.lib /n /b @menus.lst

menus.exe : itemsel.obj gamecfg.obj animdefs.obj arcdefs.obj menudefs.obj &
            capmain.obj menus.lib cfgmenu.obj dlgstate.obj gameinit.obj shutstat.obj &
            frameprf.obj lvldefs.obj audset.obj menuhost.obj &
            lib386\dos\emu387.lib lib386\math387r.lib hooks.lib rtstart.lib rtasm.lib menus.rsp
    $(LD) @menus.rsp

# The 11 complete HMI C modules retain the unoptimized 386 calling convention.
hmi : hmi.exe .SYMBOLIC

HMIFLAGS = /3r /s /od /bt=dos
timercb.obj : timercb.c hmitimer.h timdata.h
    $(CC) timercb.c $(HMIFLAGS) /fo=$@

hmictrl.obj : hmictrl.c hmidrv.h
    $(CC) hmictrl.c $(HMIFLAGS) /fo=$@

drvinit.obj : drvinit.c hmidrv.h
    $(CC) drvinit.c $(HMIFLAGS) /fo=$@

audstart.obj : audstart.c hmisamp.h hmidrv.h
    $(CC) audstart.c $(HMIFLAGS) /fo=$@

audctrl.obj : audctrl.c hmisamp.h hmidrv.h
    $(CC) audctrl.c $(HMIFLAGS) /fo=$@

hmilock.obj : hmilock.c
    $(CC) hmilock.c $(HMIFLAGS) /fo=$@

hmiimage.obj : hmiimage.c hmidrv.h
    $(CC) hmiimage.c $(HMIFLAGS) /fo=$@

hmiwork.obj : hmiwork.c hmidrv.h
    $(CC) hmiwork.c $(HMIFLAGS) /fo=$@

hmicaps.obj : hmicaps.c hmidrv.h
    $(CC) hmicaps.c $(HMIFLAGS) /fo=$@

hmindet.obj : hmindet.c hmidrv.h
    $(CC) hmindet.c $(HMIFLAGS) /fo=$@

hmierr.obj : hmierr.c hmidrv.h
    $(CC) hmierr.c $(HMIFLAGS) /fo=$@

timerirq.obj : timerirq.c timdata.h
# Keep the resident-range markers distinct until their hardware modules link.
hmimark.obj : hmimark.c
    $(CC) hmimark.c $(HMIFLAGS) /fo=$@
tvnoop.obj : tvnoop.c
    $(CC) tvnoop.c $(HMIFLAGS) /fo=$@
timstate.obj : timstate.c timdata.h
hmidata.obj : hmidata.c hmidrv.h hmitimer.h timdata.h
dmstate.obj : dmstate.c
mixstate.obj : mixstate.c mixstate.h
mixserv.obj : mixserv.asm mixbody.inc
hmihost.obj : hmihost.c
    $(CC) hmihost.c /4r /s /od /bt=dos /fo=$@

hmi.lib : timercb.obj hmictrl.obj drvinit.obj audstart.obj audctrl.obj &
          hmilock.obj hmiimage.obj hmiwork.obj hmicaps.obj hmindet.obj hmierr.obj hmi.lst
    $(AR) hmi.lib /n /b @hmi.lst

hmi.exe : hmi.lib timerirq.obj hmimark.obj tvnoop.obj mixserv.obj pcm.lib &
          timstate.obj hmidata.obj dmstate.obj mixstate.obj hmihost.obj rtstart.lib hmi.rsp
    $(LD) @hmi.rsp

# Runtime callbacks, cache, networking and the two DPMI entry points.
netlink : netlink.exe .SYMBOLIC

rtprint.obj : rtprint.c
exitcb.obj : exitcb.c
exitreg.obj : exitreg.c

cacheunt.obj : cacheunt.c cacheprf.c initcach.c allocach.c agecache.c report.c &
               initgr.c uninitgr.c kopen4.c kread.c klseek.c kfilelen.c kclose.c &
               msgconst.c cachemsg.c cacheglo.c
    $(CC) cacheunt.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

initnet.obj : initnet.c netstop.c ipxctx.c serialin.c
serstop.obj : serstop.c
netsend.obj : netsend.c
comsend.obj : comsend.c
startcom.obj : startcom.c
comhandl.obj : comhandl.c

netinitc.obj : netinitc.c netuninc.c sendpack.c getpkt.c initcrc.c getcrc.c &
               convallo.c simint.c instbico.c uninstbc.c netctrl.c netregs.h netpkt.h
    $(CC) netinitc.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

joinnet.obj : joinnet.c
netready.obj : netready.c
outqueue.obj : outqueue.c
ipxsock.obj : ipxsock.c
dpmirm.obj : dpmirm.c dpmiregs.h
dpmifar.obj : dpmifar.c dpmiregs.h
engheap.obj : engheap.c
netstate.obj : netstate.c netpkt.h netdefs.c

nethost.obj : nethost.c netpkt.h
    $(CC) nethost.c $(HOSTFLAGS) /fo=$@

netlink.lib : rtprint.obj exitcb.obj exitreg.obj cacheunt.obj initnet.obj &
              serstop.obj netsend.obj comsend.obj startcom.obj comhandl.obj &
              netinitc.obj joinnet.obj netready.obj outqueue.obj ipxsock.obj &
              dpmirm.obj dpmifar.obj netlink.lst
    $(AR) netlink.lib /n /b @netlink.lst

netlink.exe : netlink.lib engheap.obj netstate.obj nethost.obj netlink.rsp netalias.rsp
    $(LD) @netlink.rsp

# Watcom 10.0a preserves both complete input collection and map drawing.
syncplay : syncplay.exe .SYMBOLIC

add.obj : add.c
movelist.obj : movelist.c movement.h bsprite.h
inpsnap.obj : inpsnap.c syncin.h
procfram.obj : procfram.c syncin.h bsprite.h
inp100.obj : inp100.c syncin.h
faketick.obj : faketick.c syncin.h
recvpkt.obj : recvpkt.c syncin.h
ov100.obj : ov100.c
mvspr.obj : mvspr.c movement.h bsprite.h
netrsync.obj : netrsync.c
gamesum.obj : gamesum.c bsprite.h
boardfin.obj : boardfin.c

synchost.obj : synchost.c bgeom.h bsprite.h syncin.h inpstate.c
    $(CC) synchost.c $(HOSTFLAGS) /fo=$@

syncplay.exe : add.obj movelist.obj inpsnap.obj procfram.obj inp100.obj faketick.obj &
               recvpkt.obj ov100.obj mvspr.obj netrsync.obj gamesum.obj boardfin.obj &
               netlink.lib engheap.obj netstate.obj nethost.obj synchost.obj &
               syncplay.rsp netalias.rsp syncbind.rsp
    $(LD) @syncplay.rsp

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

cmpmir.obj : cmpmir.c bgeom.h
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

editunit.obj : editunit.c codehelp.c edvideo.c lines.c line256.c line16.c modes16.c &
               clear2d.c grid2d.c screen2d.c bgeom.h bsprite.h vgaport.h
    $(CC) editunit.c $(CFLAGS) /dFATE_DOS_SHORT_NAMES /fo=$@

edhost.obj : edhost.c bgeom.h bsprite.h
    $(CC) edhost.c $(HOSTFLAGS) /fo=$@

editor.lib : editunit.obj
    $(AR) editor.lib /n /b +editunit.obj

editor.exe : edhost.obj editor.lib editor.rsp
    $(LD) @editor.rsp

# The 10.0a compiler chooses the shared exits across the ordered renderer.
render : render.exe .SYMBOLIC

render.obj : render.c dpmirm.c dpmifar.c vesabios.c vesainit.c vesapage.c vesa.h dpmiregs.h &
             vidscan.c mode100.c frmtime.c clbox.c inside.c getangle.c ksqrt.c krecip.c &
             animate.c neighz.c dragpt.c lastwall.c updsect.c setview.c setxmode.c &
             viewfill.c pagefill.c pixels.c viewtile.c viewback.c tilerot.c viewfill.h &
             presregs.c vesares.c engheap.c rooms.c scanfull.c walfrnt.c sprfront.c bfront.c &
             wallbnch.c prepwall.c planes.c wcols.c transwal.c loadpal.c hline.c &
             loadmap.c savemap.c loadtabl.c transcol.c vidshut.c page100.c loadart.c &
             clipline.c scrncap.c sqrtinit.c tilecopy.c drawproj.c &
             sprpos.c initspr.c insert.c sprlists.c sprchang.c viewang.c &
             maskdraw.c spr100.c ceilspr.c pushmove.c rotpoint.c text16.c text256.c &
             palookmk.c palinit.c stereo.c vgavtime.c &
             setbrigh.c clpoly.c fillpoly.c cmpmir.c ceilscan.c ceilhl.c bgeom.h &
             bsprite.h scale4.h bufbyte.h vgaport.h dmul14.h

rndhost.obj : rndhost.c bgeom.h bsprite.h vesa.h dpmiregs.h
    $(CC) rndhost.c $(HOSTFLAGS) /fo=$@

rot100.obj : rot100.c
clipfour.obj : clipfour.c
map100.obj : map100.c
clbox.obj : clbox.c bgeom.h
updsect.obj : updsect.c bgeom.h
getangle.obj : getangle.c

# One pass retains the historical branch reservations and ALIGN fills.
raster.obj : raster.asm
    tasm /ml raster.asm

vidmsgs.obj : vidmsgs.c

# WLIB prepends each addition. Match the callback and cache order in netlink.lib.
render.lib : exitcb.obj exitreg.obj cacheunt.obj
    $(AR) render.lib /n /b +cacheunt.obj +exitreg.obj +exitcb.obj

render.exe : rndhost.obj returns.obj vidmsgs.obj &
             render.obj sectwall.obj slphgt.obj align.obj &
             wallproj.obj grouscan.obj pallook.obj rot100.obj clipfour.obj &
             map100.obj raster.obj render.lib render.rsp
    $(LD) @render.rsp

# The collision trial uses the 10.0a compiler for all engine sources.
# Movement stays in its own archive to preserve the shared compiler return.
collide : collide.exe .SYMBOLIC

hit100.obj : hit100.c bgeom.h bsprite.h
inside.obj : inside.c bgeom.h
clipline.obj : clipline.c
clipadd.obj : clipadd.c
keepaway.obj : keepaway.c
raytrace.obj : raytrace.c

mvhost.obj : mvhost.c bgeom.h bsprite.h
    $(CC) mvhost.c $(HOSTFLAGS) /fo=$@

collide.lib : clipline.obj inside.obj hit100.obj clipadd.obj keepaway.obj raytrace.obj &
              slphgt.obj clbox.obj updsect.obj getangle.obj collide.lst
    $(AR) collide.lib /n /b @collide.lst

collide.exe : mvhost.obj returns.obj keepret.obj movement.lib collide.lib collide.rsp
    $(LD) @collide.rsp

movement : movement.lib .SYMBOLIC

moveunit.obj : moveunit.c bgeom.h bsprite.h tilecopy.c vizporta.c cliplins.c &
               pushmove.c zrange.c prepmir.c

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
