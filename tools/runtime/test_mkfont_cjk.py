#!/usr/bin/env python3
"""tools/runtime/mkfont_cjk.py's code point set: the CJK face is cut to public character sets only.

  S1  standard_codepoints() equals the set worked out here on its own from the standards: every two-byte code of
      EUC-JP (JIS X 0208), EUC-KR (KS X 1001), GB 2312 and Big5 (lead bytes 0xA1-0xF9) that Python's codecs decode to
      one character, plus U+3000-30FF and U+FF00-FFEF; its size and hash are the script's pins, and
      --print-set prints exactly that set.
  S2  nothing else feeds the cut: main() takes the code points from checked_codepoints() only, the script names no
      list file, game archive or scan, it has no --list option, the old tracked list is gone, and the public export
      carries neither the list nor the scan (tools/runtime/cjk_codepoints.py reads game text).
  S3  a mutant of the set (one code point more) fails the pin check.

No game data, no fontTools, no network.
"""
import ast
import hashlib
import io
import os
import subprocess
import sys
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import mkfont_cjk  # noqa: E402

fails = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def standards():
    want = set()
    for codec, leads, trails in (("euc_jp", range(0xA1, 0xFF), [range(0xA1, 0xFF)]),
                                 ("euc_kr", range(0xA1, 0xFF), [range(0xA1, 0xFF)]),
                                 ("gb2312", range(0xA1, 0xFF), [range(0xA1, 0xFF)]),
                                 ("big5", range(0xA1, 0xFA), [range(0x40, 0x7F), range(0xA1, 0xFF)])):
        for h in leads:
            for tr in trails:
                for t in tr:
                    try:
                        s = bytes([h, t]).decode(codec)
                    except UnicodeDecodeError:
                        continue
                    if len(s) == 1:
                        want.add(ord(s))
    for a, b in ((0x3000, 0x30FF), (0xFF00, 0xFFEF)):
        want.update(range(a, b + 1))
    return want


# S1
got = mkfont_cjk.standard_codepoints()
want = standards()
check(got == want, f"S1 the set equals the standards' set ({len(got)} vs {len(want)} code points)")
check(len(got) == mkfont_cjk.SET_SIZE == 20456, f"S1 the set has SET_SIZE = 20456 code points ({len(got)})")
text = "".join(f"{c:04X}\n" for c in sorted(want))
check(hashlib.sha256(text.encode()).hexdigest() == mkfont_cjk.SET_SHA256, "S1 SET_SHA256 is the hash of the set")
buf = io.StringIO()
with redirect_stdout(buf):
    mkfont_cjk.main(["--print-set"])
check(buf.getvalue() == text, "S1 --print-set prints the set")
check(all(c >= 0x80 for c in got), "S1 no ASCII in the set (the Latin face covers it)")

# S2
src = open(mkfont_cjk.__file__, encoding="utf-8").read()
for bad in ("cjk-codepoints", "cjk_codepoints", "read_list", "--list", "psarc", ".jsp", ".core", "Game/", "USRDIR"):
    check(bad not in src, f"S2 mkfont_cjk.py does not mention {bad!r}")
tree = ast.parse(src)
main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
calls = {n.func.id for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
check("checked_codepoints" in calls, "S2 main() takes the code points from checked_codepoints()")
cps_src = [n for n in ast.walk(main) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "cps"
                                                                           for t in n.targets)]
check(len(cps_src) == 1 and isinstance(cps_src[0].value, ast.Call) and getattr(cps_src[0].value.func, "id", "") ==
      "checked_codepoints", "S2 cps is assigned once, from checked_codepoints()")
std = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "standard_codepoints")
std_calls = {getattr(n.func, "id", getattr(n.func, "attr", "")) for n in ast.walk(std) if isinstance(n, ast.Call)}
check(not ({"open", "listdir", "walk", "scandir", "run", "Popen", "getenv"} & std_calls) and not std.args.args,
      "S2 standard_codepoints() takes no argument and reads no file, folder, process or environment")
check(not os.path.exists(os.path.join(HERE, "cjk-codepoints.txt")), "S2 tools/runtime/cjk-codepoints.txt is gone")
exp = os.path.join(ROOT, "tools", "export-public.sh")
if os.path.isfile(exp):
    e = open(exp, encoding="utf-8").read()
    check("cjk-codepoints.txt" not in e and "tools/runtime/cjk_codepoints.py" not in e and
          "tools/runtime/test_mkfont_cjk.py" in e,
          "S2 the export carries neither the list nor the scan, and carries this test")
build = os.path.join(ROOT, "tools", "build-kz2.sh")
check("cjk-codepoints" not in open(build, encoding="utf-8").read(), "S2 build-kz2.sh names no list")
if os.path.isdir(os.path.join(ROOT, ".git")) or os.path.isfile(os.path.join(ROOT, ".git")):
    r = subprocess.run(["git", "-C", ROOT, "ls-files", "--", "tools/runtime/cjk-codepoints.txt"],
                       capture_output=True, text=True)
    check(r.returncode == 0 and not r.stdout.strip(), "S2 the old list is not tracked")

# S3
real = mkfont_cjk.standard_codepoints
try:
    mkfont_cjk.standard_codepoints = lambda: real() | {0x10FFFF}
    try:
        mkfont_cjk.checked_codepoints()
        caught = False
    except SystemExit:
        caught = True
    check(caught, "S3 a set with one more code point fails the pin check")
finally:
    mkfont_cjk.standard_codepoints = real

print("test_mkfont_cjk: " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
sys.exit(1 if fails else 0)
