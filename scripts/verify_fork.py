import subprocess, re, sys

ORIG = "C:/Users/braid/AppData/Local/hermes/cache/scratch/fop"
FORK = "C:/Users/braid/AppData/Local/hermes/cache/scratch/fop-src/FolderOpenPatch-main/build/libs/folder-open-patch-1.0.3+26.4.jar"
CLASSES = [
    "dev.folderopenpatch.client.FolderOpenPatchClient",
    "dev.folderopenpatch.client.SafeFolderOpener",
    "dev.folderopenpatch.client.mixin.Blaze3DOpenPathMixin",
    "dev.folderopenpatch.client.mixin.Blaze3DOpenUriMixin",
    "dev.folderopenpatch.client.mixin.PackSelectionScreenMixin",
    "dev.folderopenpatch.client.mixin.SdlOpenUrlMixin",
]

def dump(cp, cls):
    out = subprocess.run(["javap", "-v", "-p", "-cp", cp, cls],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    utf8 = sorted(set(re.findall(r"= Utf8\s+(.*)", out)))
    members = sorted(set(re.findall(r"^\s{2}(?:public|private|protected|static|final).*?;\s*$", out, re.M)))
    return utf8, members

ok = True
for c in CLASSES:
    u1, m1 = dump(ORIG, c)
    u2, m2 = dump(FORK, c)
    only_orig = sorted(set(u1) - set(u2))
    only_fork = sorted(set(u2) - set(u1))
    md = sorted(set(m1) ^ set(m2))
    if only_orig or only_fork or md:
        ok = False
        print(f"[DIFF] {c}")
        for s in only_orig: print("   orig-only:", s)
        for s in only_fork: print("   fork-only:", s)
        for s in md: print("   member diff:", s)
    else:
        print(f"[SAME] {c}  (utf8={len(u1)}, members={len(m1)})")
print("RESULT:", "identical" if ok else "differences found")
