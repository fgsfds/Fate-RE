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


# Data bytes before the seed and code bytes before krand_.
CASES = (("base", 0, 0), ("shift", 4, 0), ("narrow", 65532, 0),
         ("wide", 65536, 0), ("cross", 0, 4092), ("reverse", 0, 4092))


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
    for name, data_bytes, code_bytes in CASES:
        text = "segment _DATA public align=4 class=DATA use32\n"
        if data_bytes:
            text += f"guard times {data_bytes // 4} dd 2\n"
        text += "global _randomseed\n_randomseed dd 1\n"
        if code_bytes:
            padding = f"segment _TEXT public align=4 class=CODE use32\ntimes {code_bytes} nop\n"
            text = text + padding if name == "reverse" else padding + text
        (d / "seed.asm").write_text(text, encoding="ascii")
        objects = f"{name}.obj,krand.obj" if code_bytes else f"krand.obj,{name}.obj"
        subprocess.run([INPUTS / "nasm/nasm.exe", "-f", "obj", "seed.asm", "-o", name + ".obj"],
                       cwd=d, check=True)
        (d / "seed.asm").rename(d / (name + ".asm"))
        (d / (name + ".lnk")).write_text(
            f"format os2 le\noption map={name}.map\noption nodefaultlibs\noption start=krand_\n"
            f"name {name}.exe\nfile {objects}\n", encoding="ascii")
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
    for name, displacement, code_bytes in CASES:
        rows = extract(name + ".exe")
        code, data = (2, 1) if name == "reverse" else (1, 2)
        first_page = int(name == "reverse")
        expected = []
        for site in sites:
            position = code_bytes + site
            for page in range(position // 4096, (position + 3) // 4096 + 1):
                expected.append((position, page + first_page, position - page * 4096))
        actual = [(row["object_offset"], row["page"], row["page_offset"]) for row in rows]
        require(actual == sorted(expected, key=lambda item: item[1]), f"{name} page records {actual}")
        width = 4 if displacement >= 65536 else 2
        require(all(row["kind"] == "LE:7" and row["object"] == code and row["width"] == 4
                    and row["target_width"] == width and row["flags"] == (16 if width == 4 else 0)
                    and row["target"] == {"object": data, "offset": displacement} for row in rows),
                f"{name} incorrect LE target or encoding")
        print(name, actual, rows[0]["target"], "target width", width)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("linker", type=Path)
    parser.add_argument("rekit", type=Path)
    args = parser.parse_args()
    verify(build(args.linker), args.rekit)
