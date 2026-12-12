"""Build an isolated OMF to LE witness. Never execute the linked images."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "tools/inputs"
LINKER = "a0f1162b3e68a80bdee2cf6d10db9b33235fb1f074146e3d0a08f928f4a1685c"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build(linker):
    hashes = {name: digest for digest, name in
              (line.split() for line in (ROOT / "tools/inputs.sha256").read_text().splitlines()
               if line.strip() and not line.startswith("#"))}
    require(hashlib.sha256(linker.read_bytes()).hexdigest() == LINKER, "Expected DOS WLINK 10.5")
    for name in ("dosbox/DOSBox.exe", "nasm/nasm.exe", "watcom/binw/wcc386.exe", "watcom/binw/w32run.exe"):
        require(hashlib.sha256((INPUTS / name).read_bytes()).hexdigest() == hashes[name], name)
    (ROOT / "work").mkdir(exist_ok=True)
    d = Path(tempfile.mkdtemp(prefix="wlink-", dir=ROOT / "work"))
    print(d, flush=True)
    shutil.copyfile(linker, d / "wlink.exe")
    for tool in ("wcc386.exe", "w32run.exe"):
        shutil.copyfile(INPUTS / "watcom/binw" / tool, d / tool)
    shutil.copyfile(ROOT / "src/engine/krand.c", d / "krand.c")
    commands = ["@echo off", "set WATCOM=C:\\", "wcc386 krand.c /4r /s /or /bt=dos /fo=krand.obj > cc.log",
                "if errorlevel 1 goto end"]
    for name, prefix in (("base", ""), ("shift", "guard dd 2\n")):
        (d / "seed.asm").write_text("segment _DATA public align=4 class=DATA use32\n"
                                    "global _randomseed\n" + prefix + "_randomseed dd 1\n", encoding="ascii")
        subprocess.run([INPUTS / "nasm/nasm.exe", "-f", "obj", "seed.asm", "-o", name + ".obj"],
                       cwd=d, check=True)
        (d / "seed.asm").rename(d / (name + ".asm"))
        (d / (name + ".lnk")).write_text(
            f"format os2 le\noption map={name}.map\noption nodefaultlibs\noption start=krand_\n"
            f"name {name}.exe\nfile krand.obj,{name}.obj\n", encoding="ascii")
        commands.extend([f"wlink @{name}.lnk > {name}.log", "if errorlevel 1 goto end"])
    (d / "run.bat").write_text("\n".join(commands + ["echo PASS > done.txt", ":end", ""]), encoding="ascii")
    config = d / "run.conf"
    config.write_text("[sdl]\nfullscreen=false\noutput=surface\n[dosbox]\nmemsize=31\n"
                      "[cpu]\ncore=dynamic\ncycles=max\n[mixer]\nnosound=true\n[midi]\nmpu401=none\n"
                      f'[autoexec]\nmount c "{d}"\nc:\ncall run.bat\nexit\n', encoding="ascii")
    if os.name == "nt":
        for process in ("DOSBox.exe", "dosbox-staging.exe"):
            active = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq " + process, "/FO", "CSV"])
            require(b'"' + process.lower().encode() + b'"' not in active.lower(), "DOSBox is active")
    subprocess.run([INPUTS / "dosbox/DOSBox.exe", "-conf", config, "-noconsole"], cwd=d,
                   env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=True, timeout=90)
    require((d / "done.txt").read_text().strip() == "PASS", "Inspect compiler and linker logs")
    return d


def verify(d, rekit):
    def extract(name):
        rows = json.loads(subprocess.check_output([sys.executable, rekit, "relocs", d / name]))
        (d / (name + ".json")).write_text(json.dumps(rows, indent=2))
        return rows

    obj = extract("krand.obj")
    require(len(obj) == 2 and all(row["target"].get("external") == "_randomseed"
                                  and row["kind"] == "OMF:9" and row["width"] == 4
                                  and not row["relative"] for row in obj), "Unexpected compiler references")
    sites = sorted(row["site"] for row in obj)
    require(len(set(sites)) == 2, "Duplicate OMF site")
    for name, displacement in (("base", 0), ("shift", 4)):
        rows = extract(name + ".exe")
        require(sorted(row["object_offset"] for row in rows) == sites, "Unexpected LE sites")
        require(all(row["kind"] == "LE:7" and row["object"] == 1 and row["width"] == 4
                    and row["target"] == {"object": 2, "offset": displacement} for row in rows),
                "LE targets did not follow _randomseed")
        print(name, sites, rows[0]["target"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("linker", type=Path)
    parser.add_argument("rekit", type=Path)
    args = parser.parse_args()
    verify(build(args.linker), args.rekit)
