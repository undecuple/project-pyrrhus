#!/usr/bin/env python3
"""Host test for tools/release/install_check.py, the check page before the build (install stage (c)): synthetic
fixtures only (made-up folders, fake SELF and ELF headers, a tiny ISO, a stand-in EBOOT table), no game data, no
network. One fixture per verdict, each changing one thing from a clean set (the negative control, all ok):
encrypted SELF given as the EBOOT (and named when its SHA-256 is a known EBOOT.BIN), a non-PowerPC ELF, an unknown
build ("may still work"), no EBOOT, another game's disc, an update of another version and region, an encrypted ISO,
an install folder in OneDrive, under a folder named tests (and not once the toolkit's filter is relative, as rc
patch 2179 makes it), a path over 260 characters, no AVX; the CHECK line format, the page, the setup's result file
and the exit codes. Exit 0 = PASS.

    python3 tools/release/test_install_check.py
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import firstrun_check as fc  # noqa: E402
import install_check as ic  # noqa: E402
from input_check_fixtures import Checks, make_dump, make_update, write_elf  # noqa: E402
from iso_fixture import build_iso  # noqa: E402
from input_check_fixtures import sfo_bytes  # noqa: E402

check = Checks()
OKSYS = {"cpu": ("ok", "the CPU has AVX and FMA3"), "gpu": ("ok", "a Direct3D 12 graphics device is present")}
LINE = re.compile(r'^CHECK slot=(disc|update|eboot|folder|system) state=(ok|missing|wrong|warn) reason="(?:[^"\\]|\\.)*"$')


def table(tmp, elf, self_sha=""):
    rows = [{"title_id": "BCUS98116", "region": "US", "app_ver": "01.29", "size": os.path.getsize(elf),
             "sha256": fc.file_sha256(elf), "status": "tested", "self_sha256": self_sha}]
    p = os.path.join(tmp, "table.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"entries": rows}, f)
    return p


def slots(**kw):
    base = dict(system=OKSYS, min_psarc=1024)
    base.update(kw)
    return {s["slot"]: s for s in ic.run(**base)}, ic.run(**base)


def main():
    tmp = tempfile.mkdtemp(prefix="kz2-ic-")
    try:
        dump = make_dump(tmp)
        with open(os.path.join(dump, "PS3_GAME", "USRDIR", "EBOOT.BIN"), "r+b") as f:
            f.truncate(fc.DISC_EBOOT_BIN_SIZE)   # the disc EBOOT's own size (D2 warns on another)
        upd = make_update(tmp)
        elf = os.path.join(upd, "USRDIR", "EBOOT.elf")
        tab = table(tmp, elf)
        root = os.path.join(tmp, "Project Pyrrhus")
        good = dict(dump=dump, update=upd, eboot=elf, root=root, hashes=tab)

        # negative control: a clean set is ok everywhere, exit 0
        s, raw = slots(**good)
        check(all(v["state"] == "ok" for v in s.values()) and ic.overall(raw) == "ok",
              "negative control: every slot ok", {k: (v["state"], v["reason"]) for k, v in s.items()})
        lines = ic.check_lines(raw)
        check(all(LINE.match(x) for x in lines[:-1]) and lines[-1] == "CHECK-RESULT state=ok" and len(lines) == 6,
              "CHECK lines: one per slot in the documented format, then CHECK-RESULT", lines)

        # EBOOT: the encrypted EBOOT.BIN picked as the EBOOT
        self_bin = os.path.join(upd, "USRDIR", "EBOOT.BIN")
        s, _ = slots(**dict(good, eboot=self_bin))
        want = f"EBOOT.BIN at {self_bin} is still encrypted (SELF). The setup needs EBOOT.elf decrypted from your own 1.29 update."
        check(s["eboot"]["state"] == "wrong" and s["eboot"]["reason"] == want, "EBOOT: encrypted SELF", s["eboot"])
        tab2 = table(tmp, elf, fc.file_sha256(self_bin))
        s, _ = slots(**dict(good, eboot=self_bin, hashes=tab2))
        check("It is the encrypted EBOOT.BIN of Killzone 2 1.29 (BCUS98116, US)." in s["eboot"]["reason"],
              "EBOOT: a known encrypted EBOOT.BIN is named (rc check_eboot's SELF match)", s["eboot"])
        x86 = os.path.join(tmp, "x86", "EBOOT.elf")
        write_elf(x86, 4096, machine=62)
        s, _ = slots(**dict(good, eboot=x86))
        check(s["eboot"]["state"] == "wrong" and "is not a PS3 program" in s["eboot"]["reason"], "EBOOT: not a PPC ELF",
              s["eboot"])
        unk = os.path.join(tmp, "unk", "EBOOT.elf")
        write_elf(unk, 16_455_144)
        open(unk, "r+b").write(b"\x7fELF\x02\x02\x01" + b"\0" * 11 + b"\0\x15" + b"\0" * 44 + b"x")
        s, raw = slots(**dict(good, eboot=unk))
        check(s["eboot"]["state"] == "warn" and s["eboot"]["reason"].startswith("Unknown build, may still work")
              and ic.overall(raw) == "warn", "EBOOT: unknown build = may still work", s["eboot"])
        # GitHub #142: the unknown build's line names its sha256 and the SPU jobs on translated code (still a warn)
        check(f"Your EBOOT.elf is not the 1.29 build this version was tested with (sha256 {fc.file_sha256(unk)}); the "
              "game will be built; any SPU job whose code differs from the tested build uses its slower translated code (the "
              "first-run log names them)." in s["eboot"]["reason"],
              "EBOOT: unknown build names its sha256 and the translated SPU jobs (#142)", s["eboot"])
        gone = os.path.join(tmp, "nowhere", "EBOOT.elf")
        s, _ = slots(**dict(good, eboot=gone))
        check(s["eboot"]["state"] == "missing" and gone in s["eboot"]["reason"], "EBOOT: missing file named", s["eboot"])

        # disc: another game
        other = make_dump(os.path.join(tmp, "o"), title_id="BLUS12345")
        s, _ = slots(**dict(good, dump=other))
        check(s["disc"]["state"] == "wrong" and s["disc"]["reason"].startswith("Wrong game") and "BLUS12345" in
              s["disc"]["reason"], "disc: wrong game named by its title id", s["disc"])
        # disc: an encrypted ISO
        files = {"PS3_DISC.SFB": b".SFB" + b"\0" * 8, "PS3_GAME/PARAM.SFO": sfo_bytes(tmp),
                 "PS3_GAME/USRDIR/EBOOT.BIN": fc.SELF_MAGIC + b"\0" * 60,
                 "PS3_GAME/USRDIR/data_ps3.psarc": bytes(range(200)) * 30}
        iso = build_iso(os.path.join(tmp, "enc.iso"), files)
        s, _ = slots(**dict(good, dump=iso))
        check(s["disc"]["state"] == "wrong" and s["disc"]["reason"].startswith(f"The ISO at {iso} is encrypted."),
              "disc: encrypted ISO", s["disc"])
        okiso = build_iso(os.path.join(tmp, "kz2.iso"), dict(
            files, **{"PS3_GAME/USRDIR/data_ps3.psarc": fc.PSARC_MAGIC + b"\0" * 6000,
                      "PS3_GAME/USRDIR/EBOOT.BIN": fc.SELF_MAGIC + b"\0" * (fc.DISC_EBOOT_BIN_SIZE - 4)}))
        s, _ = slots(**dict(good, dump=okiso))
        check(s["disc"]["state"] == "ok", "disc: a decrypted ISO is ok", s["disc"])

        # update: another version of another region
        eu = make_update(os.path.join(tmp, "eu"), app_ver="01.27", title_id="BCES00081")
        s, _ = slots(**dict(good, update=eu))
        want = (f"The update at {eu} is 1.27 of BCES00081. The setup needs 1.29 for the same region as your disc (BCUS98116)."
                " For BCUS98116, install 1.28, then 1.29, into the same folder: "
                "UP9000-BCUS98116_00-DKILLZONE2000001-A0128-V0100-PE.pkg (93,569,456 bytes), then "
                "UP9000-BCUS98116_00-DKILLZONE2000001-A0129-V0100-PE.pkg (16,574,416 bytes).")
        check(s["update"]["state"] == "wrong" and s["update"]["reason"] == want, "update: wrong version and region",
              s["update"])
        old = make_update(os.path.join(tmp, "old"), app_ver="01.27")
        s, _ = slots(**dict(good, update=old))
        want = (f"The update at {old} is 1.27 of BCUS98116. The port is built and tested for 1.29; other versions are "
                "untested and may fail.")
        check(s["update"]["state"] == "warn" and s["update"]["reason"] == want, "update: another version = may still work",
              s["update"])
        # 2026-12-09 (two player reports): 1.28 alone is a WARN naming the 1.29 package to install on top; 1.29
        # without the update's data names 1.28 as the likely cause on the check page; 01.27 gets neither (control)
        v128 = make_update(os.path.join(tmp, "v128"), app_ver="01.28")
        s, _ = slots(**dict(good, update=v128))
        check(s["update"]["state"] == "warn" and s["update"]["reason"].endswith(
            "Install the 1.29 package UP9000-BCUS98116_00-DKILLZONE2000001-A0129-V0100-PE.pkg (16,574,416 bytes) on top "
            "of it, into the same folder."), "update: 1.28 alone names the 1.29 package", s["update"])
        check("Install the 1.29 package" not in want, "update: 01.27 gets no 1.29-on-top line (control)")
        no_data = make_update(os.path.join(tmp, "nodata"))
        shutil.rmtree(os.path.join(no_data, "USRDIR", fc.UPDATE_PATCH_DIR))
        s, _ = slots(**dict(good, update=no_data))
        check(s["update"]["state"] == "wrong" and "installed without 1.28 first" in s["update"]["reason"]
              and "UP9000-BCUS98116_00-DKILLZONE2000001-A0128-V0100-PE.pkg (93,569,456 bytes)" in s["update"]["reason"],
              "update: 1.29 without its data names the missing 1.28 on the check page", s["update"])
        s, _ = slots(**dict(good, update=os.path.join(tmp, "no-such-update")))
        check(s["update"]["state"] == "missing" and s["update"]["reason"].endswith(
            "1.28, then 1.29, installed into the same folder."), "update: a missing folder says 1.28, then 1.29",
              s["update"])

        # folder: OneDrive, tests, long path
        od = os.path.join(tmp, "OneDrive")
        os.makedirs(od)
        keep = os.environ.get("OneDrive")
        os.environ["OneDrive"] = od
        try:
            s, _ = slots(**dict(good, root=os.path.join(od, "Project Pyrrhus")))
        finally:
            if keep is None:
                os.environ.pop("OneDrive")
            else:
                os.environ["OneDrive"] = keep
        check(s["folder"]["state"] == "wrong" and s["folder"]["reason"].startswith("OneDrive folder"),
              "folder: inside OneDrive", s["folder"])
        filt = os.path.join(tmp, "abs.cmake")
        open(filt, "w").write('list(FILTER HLE_SOURCES EXCLUDE REGEX "/tests/")\n')
        rel = os.path.join(tmp, "rel.cmake")
        open(rel, "w").write('list(FILTER HLE_SOURCES EXCLUDE REGEX "(^|/)tests/")\n')
        troot = os.path.join(tmp, "tests", "Project Pyrrhus")
        s, _ = slots(**dict(good, root=troot, toolkit_cmake=filt))
        check(s["folder"]["state"] == "wrong" and 'under a folder named "tests"' in s["folder"]["reason"],
              "folder: tests on the path with the absolute filter", s["folder"])
        s, _ = slots(**dict(good, root=troot, toolkit_cmake=rel))
        check(s["folder"]["state"] == "ok", "folder: tests on the path is fine once the filter is relative (2179)",
              s["folder"])
        s, _ = slots(**dict(good, root=os.path.join(tmp, "Tests", "PP"), toolkit_cmake=filt))
        check(s["folder"]["state"] == "ok", "folder: 'Tests' does not match CMake's case-sensitive /tests/", s["folder"])
        long_root = os.path.join(tmp, "a" * 200)
        s, _ = slots(**dict(good, root=long_root))
        check(s["folder"]["state"] == "wrong" and "over Windows' 260-character limit" in s["folder"]["reason"],
              "folder: deepest cache path over 260", s["folder"])
        man = os.path.join(tmp, "manifest.json")
        json.dump({"files": [{"path": "toolchain/" + "x" * 230}]}, open(man, "w"))
        s, _ = slots(**dict(good, manifest=man))
        check(s["folder"]["state"] == "wrong", "folder: a payload file deeper than the cache counts (manifest.json)",
              s["folder"])

        # system
        s, raw = slots(**dict(good, system={"cpu": ("wrong", "the CPU has no FMA3"), "gpu": OKSYS["gpu"]}))
        check(s["system"]["state"] == "wrong" and "AVX and FMA3" in s["system"]["reason"] and ic.overall(raw) == "wrong",
              "system: no FMA3 is wrong", s["system"])

        # page, result file, exit codes
        _, raw = slots(**dict(good, eboot=self_bin))
        pg = ic.page(raw)
        check(any(x.startswith("[FIX] Decrypted EBOOT: EBOOT.BIN at") for x in pg) and ic.TESTED_LINE in pg
              and pg[-1].startswith("Fix the items marked FIX"), "page: FIX line, tested line, what to do", pg)
        rf = os.path.join(tmp, "res.txt")
        ic.write_result(rf, raw)
        txt = open(rf, encoding="utf-8").read().splitlines()
        check(txt[0] == "status=wrong" and any(LINE.match(x) for x in txt) and any(x.startswith("LINE [FIX]") for x in txt)
              and not os.path.exists(rf + ".part"), "result file: status, CHECK lines, page lines", txt[:3])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = ic.main(["--dump", dump, "--update", upd, "--eboot", self_bin, "--root", root, "--page"])
        check(rc == 2 and "CHECK slot=eboot state=wrong" in buf.getvalue(), "exit 2 with something to fix", rc)
        # what our toolkit does today (rc patch 2179 not in the series): informational
        tk = ic.default_toolkit_cmake()
        print(f"note: toolkit {tk or '(not found)'}: tests filter on absolute paths = {ic.tests_filter_applies(tk)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_install_check:", "FAIL" if check.fails else "PASS")
    return 1 if check.fails else 0


if __name__ == "__main__":
    sys.exit(main())
