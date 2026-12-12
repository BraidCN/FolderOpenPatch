#!/usr/bin/env python3
"""Manual build for Folder Open Patch (bypasses Fabric Loom).

Loom 1.17.21 fails on MC 26.4 because Mojang switched LWJGL to the
private fork coordinate `3.4.3-mojang`, which Loom's version parser
cannot parse ("NumberFormatException: For input string: \"3-mojang\"").
26.x is unobfuscated, so a plain javac + zip build produces the same
jar Loom would, without touching the game jar's LWJGL metadata.

Usage:
  python scripts/build_manual.py \
      --mc <client.jar> --lwjgl-sdl <lwjgl-sdl.jar> \
      --loader <fabric-loader.jar> --mixin <sponge-mixin.jar> --slf4j <slf4j-api.jar>

All jars except the Minecraft client can be fetched from
https://maven.fabricmc.net/ (fabric-loader, sponge-mixin) and
https://repo1.maven.org/ (slf4j-api).
"""

import argparse
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def prop(name: str) -> str:
    text = (ROOT / "gradle.properties").read_text(encoding="utf-8")
    m = re.search(rf"^{re.escape(name)}\s*=\s*(.+)$", text, re.MULTILINE)
    if not m:
        raise SystemExit(f"missing {name} in gradle.properties")
    return m.group(1).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", required=True, help="Minecraft client jar (unobfuscated)")
    ap.add_argument("--lwjgl-sdl", required=True, help="lwjgl-sdl jar matching the game")
    ap.add_argument("--loader", required=True, help="fabric-loader jar")
    ap.add_argument("--mixin", required=True, help="sponge-mixin jar")
    ap.add_argument("--slf4j", required=True, help="slf4j-api jar")
    ap.add_argument("--javac", default="javac")
    args = ap.parse_args()

    version = prop("mod_version")
    classpath = ";".join(
        str(Path(p).resolve())
        for p in (args.mc, args.lwjgl_sdl, args.loader, args.mixin, args.slf4j)
    )

    build = ROOT / "build"
    classes = build / "classes"
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)

    sources = sorted(str(p) for p in (ROOT / "src/client/java").rglob("*.java"))
    if not sources:
        raise SystemExit("no sources found under src/client/java")
    cmd = [args.javac, "--release", "25", "-g", "-encoding", "UTF-8", "-cp", classpath,
           "-d", str(classes), *sources]
    print(f"[build] javac {len(sources)} source file(s)")
    subprocess.run(cmd, check=True)

    jar_path = build / "libs" / f"folder-open-patch-{version}.jar"
    jar_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(jar_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\nCreated-By: manual build\r\n\r\n")
        for p in sorted(classes.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(classes).as_posix())
        res_main = ROOT / "src/main/resources"
        for p in sorted(res_main.rglob("*")):
            if p.is_file():
                arc = p.relative_to(res_main).as_posix()
                data = p.read_bytes()
                if arc == "fabric.mod.json":
                    data = data.replace(b"${version}", version.encode())
                z.writestr(arc, data)
        res_client = ROOT / "src/client/resources"
        for p in sorted(res_client.rglob("*")):
            if p.is_file():
                z.writestr(p.relative_to(res_client).as_posix(), p.read_bytes())
        z.writestr("LICENSE_folder-open-patch", (ROOT / "LICENSE").read_bytes())

    size = jar_path.stat().st_size
    print(f"[build] wrote {jar_path} ({size} bytes)")


if __name__ == "__main__":
    main()
