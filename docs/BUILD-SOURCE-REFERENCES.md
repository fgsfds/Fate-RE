# Pinned Build source references

Use historical sources for algorithms, names, types and loop order. They are not
link inputs or proof of matching Fate. Preserve attribution and the applicable
[Build license](../BUILDLIC.TXT); modern behavior does not override the target.
See [additional reviewed trees](ADDITIONAL-BUILD-SOURCES.md) before repeating research.

## Vanilla Duke

Repository: [fabiensanglard/vanilla_duke3D](https://github.com/fabiensanglard/vanilla_duke3D),
commit `05ba48edb2da5b3256736039b03a853e1ea0ceef`.

| File | SHA-256 |
| --- | --- |
| `SRC/ENGINE.C` | `73deb68fc2dc07dc668febbf70ab55441c8b9221cd541fb49792688b1de09760` |
| `SRC/drawing_routines/A.C` | `2feddec08525545b8e64389d95ac2bc7d783b75d8512499b801b47a9ab434c34` |

Sources/manifests: ignored `work/build-source-reference/`.

Useful correspondences in `ENGINE.C`:
- Lines 766–782: `bunchfront` interval ordering and scan-chain walk.
- Lines 1270–1288 and 1436 onward: ceiling/floor transpose, double-size shifts
  and orientation flips. Fate's shared frame/register contracts still differ.
- Lines 2793–2828: `copytilepiece`, including column-major forward overlap,
  transparency 255, lazy loads, wrapping and clipping. Keeping `char dat` and
  widening the comparison expression reproduces MOVZX; changing signedness or
  widening the local changes allocation.
- Lines 2779–2790 are not Fate's square-root initializer: later source uses
  4,096 entries and `msqrtasm/shlookup`; Fate uses 2,048 seed-128 Newton/error
  corrections for `index << 20`.

The raster readme calls `A.C` a nonexact C port of `A.ASM`: four-column variants
are omitted, and its ksqrt/krecip can desynchronize demos/network games.
Use it to understand behavior, not as a drop-in replacement.

## Networking and packet provenance

[commercial-game-sources/duke_nukem_3d](https://github.com/commercial-game-sources/duke_nukem_3d),
commit `e75bb067c0d3eba8f716b7781a5c5b6ec93cc2d4`:
`BuildEngine.zip/SRC.ZIP` SHA-256
`a3356a967505baa11337c0916e44986cc835972547fc29b9b9aaa0ab2f919627`.

| Member | SHA-256 | Local consumers |
| --- | --- | --- |
| `MULTI.C` | `1dae938eb772e05e424c0185ef6ea83745ea62ba8bb7528846f3a82a77bf467f` | `src/network/netsend.c`, `sendpacket.c`, `getpkt.c`, `netctrl.c`, `serialin.c` |
| `GAME.C` | `054f06aa497958293fe2224064d25ab752d21fc313c1dd3755ec53999ba3b67d` | `src/fate/receive_packets.c`, `receive_checksums.c`, `receive_parity.c`, `faketimerhandler.c` |

Preserve ordinary-char alias reloads and unsigned wrapping before signed shifts.
History peer -1 uses proven target DS overlays, not separate portable arrays.
`getpkt.c` is included after initialization to retain the shared return; its
local-0xff broadcast path is outside the valid domain because historical `j`
is uninitialized. Keep GS-preservation contracts, packet/ring bounds and truncated
length semantics from the source. Receiver provenance is also recorded under
`work/receive-packets-next/`.

The timer adapts the input loop in GAME.C at line 5408. Fate uses packed
five-byte inputs, a signed tick test after a wrapping addition, and
interrupt-updated clock and key state. For the queued checksum word, store
both bytes at the current index and its successor before advancing by two.
Separate post-increments change instruction order. The client updates the
previous movement fields as it writes them and compares each half of the
button word independently. The timer fixture checks both images.
