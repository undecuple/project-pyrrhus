#!/usr/bin/env python3
"""The check page before the build: every input's state on one page, before any build step starts.

Install stage (c) (2026-12-03). Five slots, each ok, missing, wrong or warn ("may still work"):
  disc    the disc dump (folder or decrypted ISO)          update  the same region's 1.29 update
  eboot   the decrypted 1.29 EBOOT.elf                     folder  the install folder
  system  the CPU (AVX and FMA3) and a Direct3D 12 graphics device (feature level 11_0)
Each slot that is not ok names the file or folder, the exact reason and what the player must bring. The build starts
only when every slot is ok, or when the player explicitly continues past items marked "may still work" (the setup's
check page: a tick box; the portable zip's console: a question; firstrun.py --accept-warnings).

Reuse:
  - the input checks are firstrun_check.collect (D, I, U, E, H, O, P codes) without the archive hash (A1 reads 6.5 GiB;
    it still runs as the build's first step), and its per-input reason lines;
  - the EBOOT verdicts (encrypted SELF, named by its SHA-256 when it is a known Killzone 2 EBOOT.BIN; not a PS3
    program; wrong version; known build; "Unknown build, may still work") follow Ratchet & Clank PC port's
    tools/release/catalog.py check_eboot (our sibling project, same author, MIT; read and adapted, not copied);
  - the RPCS3 route reads the player's RPCS3 through rpcs3_import.resolve, which uses rpcs3_locate.py (the shared
    locator of the Killzone 3 PC port, Project Helghast, same author, MIT).
No decryption, no keys, no decryption tools named. Status text says what is tested (the US disc BCUS98116 with its
1.29 update) and what is accepted but untested (the European, Asian and Japanese discs). Standard library only.

Machine-readable lines (for the RecompLauncher hub's prepare stage), one per slot, then one result line:
    CHECK slot=<disc|update|eboot|folder|system> state=<ok|missing|wrong|warn> reason="<text>"
    CHECK-RESULT state=<ok|warn|wrong>
The page the player reads (--page) is drawn from the same data.

    install_check.py [--dump P] [--update P] [--eboot P] [--rpcs3 DIR|auto] [--root DIR] [--manifest F]
                     [--toolkit-cmake F] [--page] [--json] [--result-file F]
Exit 0 = every slot ok, 1 = only "may still work" items, 2 = something to fix.
--result-file F: the setup's helper contract (written whole, renamed into place last): status=<ok|warn|wrong>, the
CHECK lines, then the page as "LINE <text>" lines.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import firstrun_check as fc  # noqa: E402

SLOTS = ("disc", "update", "eboot", "folder", "system")
LABELS = {"disc": "Disc dump", "update": "1.29 update", "eboot": "Decrypted EBOOT", "folder": "Install folder",
          "system": "CPU and graphics"}
STATES = ("ok", "missing", "wrong", "warn")
MARK = {"ok": "OK", "warn": "WARN", "wrong": "FIX", "missing": "FIX"}
NEED_EBOOT = "The setup needs EBOOT.elf decrypted from your own 1.29 update."
NEED_DISC = ("The setup needs a decrypted dump of your own Killzone 2 disc: the folder that holds PS3_GAME, or a "
             "decrypted .iso file.")
TESTED_LINE = ("Tested: the US disc (BCUS98116) with its 1.29 update. Accepted but untested: the European "
               "(BCES00081), Asian (BCAS20066) and Japanese (BCJS30032) discs, each with its own region's 1.29 update.")

# Windows' classic path limit: MAX_PATH is 260 including the closing NUL, so 259 characters.
PATH_LIMIT = 259
# The deepest files an install writes below its folder besides the payload's own files (manifest.json): the EDAT
# cache (port/patches/5002: build/cache/edat/<36-character content id>/<name>.dec.key, written via ".part") and FIOS's
# disk cache (port/kz2/kz2_cache_root.h: vfs/cache/<title id>/fios/cache.idx). ASSUMPTION: an EDAT name of at most
# 48 characters (no EDAT file of the game was looked at; the content id length is fixed).
CACHE_DEEPEST = ("build/cache/edat/" + "C" * 36 + "/" + "N" * 48 + ".dec.key.part",
                 "vfs/cache/BCUS98116/fios/cache.idx")
# rc patch 2179's problem: ps3recomp's CMakeLists.txt filters its source lists with EXCLUDE REGEX "/tests/" on
# absolute paths, so a toolkit under any folder named "tests" loses every HLE and runtime source and the build fails
# at link. Our series does not carry 2179 yet (a runtime-lane item); the check reads the toolkit's
# CMakeLists.txt when it can, so it stops flagging the folder once the filter is relative.
TESTS_FILTER = re.compile(r'EXCLUDE REGEX "/tests/')


# ------------------------------------------------------------------------------------------------------- inputs
def _ver(app_ver):
    """'01.29' -> '1.29'."""
    m = re.fullmatch(r"0*(\d+)\.(\d+)", app_ver or "")
    return f"{m.group(1)}.{m.group(2)}" if m else (app_ver or "?")


def self_build(path, hashes=None):
    """An encrypted EBOOT.BIN named by its SHA-256 against the EBOOT table's self_sha256 (rc's check_eboot does the
    same with its catalogue): -> 'Killzone 2 1.29 (BCUS98116, US)' or ''."""
    try:
        if os.path.getsize(path) > (64 << 20):
            return ""
        sha = fc.file_sha256(path)
        rows = fc.load_eboot_entries(hashes or fc.HASHES_FILE)
    except (OSError, ValueError):
        return ""
    hit = next((x for x in rows if x.get("self_sha256") == sha), None)
    return fc.build_name(hit["version"], hit["title_id"], hit["region"]) if hit else ""


def _codes(r, letters):
    return [c for c in r.checks if c["code"][:1] in letters]


def _reason_line(r, label):
    return next((ln for ln in r.facts.get("reasons", []) if ln.startswith(label + " failed")), "")


def disc_slot(r, dump):
    cs = _codes(r, ("D", "I", "A"))
    fails = [c for c in cs if c["level"] == "FAIL"]
    disc = r.facts.get("disc") or {}
    tid = disc.get("TITLE_ID")
    if fails:
        if any(c["code"] == "I1" for c in fails):
            return "wrong", f"The ISO at {dump} is encrypted. {NEED_DISC}"
        if any(c["code"] == "D0" and "not found" in c["message"] for c in fails):
            return "missing", f"No disc dump at {dump}. {NEED_DISC}"
        if tid and tid not in fc.REGIONS:
            name = disc.get("TITLE") or "another game"
            return "wrong", (f"Wrong game: the disc dump at {dump} is {name} ({tid}), not Killzone 2. "
                             f"{NEED_DISC} Accepted discs: {fc.ACCEPTED_TEXT}.")
        line = _reason_line(r, fc.INPUT_LABELS["disc"]) or "; ".join(c["message"] for c in fails)
        return "wrong", line
    warns = [c["message"] for c in cs if c["level"] == "WARN"]
    where = fc.disc_label(tid) if tid in fc.REGIONS else tid or "?"
    if warns:
        return "warn", f"May still work: {dump} is {where}. " + " ".join(w.rstrip(".") + "." for w in warns)
    return "ok", f"{dump}: {where}, tested."


def update_slot(r, update, dump):
    cs = _codes(r, ("U",))
    upd = r.facts.get("update") or {}
    disc = (r.facts.get("disc") or {}).get("TITLE_ID") or fc.update_id(r, dump)
    uid, ver = upd.get("TITLE_ID"), upd.get("APP_VER")
    if uid and ver and disc in fc.REGIONS and uid != disc and upd.get("CATEGORY") != "DG":
        pk = fc.packages_text(disc)   # the disc's two packages (2026-12-09)
        return "wrong", (f"The update at {update} is {_ver(ver)} of {uid}. The setup needs 1.29 for the same region "
                         f"as your disc ({disc})." + (f" For {disc}, {pk}." if pk else ""))
    fails = [c for c in cs if c["level"] == "FAIL"]
    if disc not in fc.REGIONS:   # the disc is not Killzone 2 (its own slot says so): no region to compare with yet
        fails = [c for c in fails if "differs from the disc's" not in c["message"]]
    if fails:
        if any(c["code"] == "U0" for c in fails):
            return "missing", (f"No update folder at {update}. The setup needs the installed 1.29 update of your "
                               f"disc's region (dev_hdd0{os.sep}game{os.sep}{disc}): 1.28, then 1.29, installed into "
                               "the same folder.")
        return "wrong", _reason_line(r, fc.INPUT_LABELS["update"]) or "; ".join(c["message"] for c in fails)
    if ver and ver != fc.UPDATE_APP_VER:   # untested, not refused (maintainer review of an earlier change)
        p = fc.UPDATE_PACKAGES.get(disc if disc in fc.UPDATE_PACKAGES else uid)
        more = (f" Install the 1.29 package {p[1][1]} ({p[1][2]:,} bytes) on top of it, into the same folder."
                if ver == fc.PREVIOUS_APP_VER and p else "")
        return "warn", (f"The update at {update} is {_ver(ver)} of {uid}. The port is built and tested for 1.29; "
                        "other versions are untested and may fail." + more)
    warns = [c["message"] for c in cs if c["level"] == "WARN"]
    if warns:
        return "warn", f"May still work: {update}: " + " ".join(w.rstrip(".") + "." for w in warns)
    return "ok", f"{update}: the 1.29 update of {uid}."


def eboot_slot(r, elf, hashes=None):
    cs = _codes(r, ("E", "H"))
    fails = [c for c in cs if c["level"] == "FAIL"]
    name = os.path.basename(elf) or "EBOOT.elf"
    if fails:
        msg = fails[0]["message"]
        if msg.startswith("no decrypted EBOOT"):
            return "missing", f"No {name} at {elf}. {NEED_EBOOT}"
        if msg.startswith(fc.ENCRYPTED_EBOOT_TEXT):
            known = self_build(elf, hashes)
            what = f" It is the encrypted EBOOT.BIN of {known}." if known else ""
            return "wrong", f"{name} at {elf} is still encrypted (SELF).{what} {NEED_EBOOT}"
        if msg.startswith("This file is not a PS3 executable"):
            return "wrong", f"{name} at {elf} is not a PS3 program (not a PowerPC ELF). {NEED_EBOOT}"
        return "wrong", f"{name} at {elf}: " + " ".join(c["message"].rstrip(".") + "." for c in fails)
    warns = [c for c in cs if c["level"] == "WARN"]
    if warns:
        ver = (r.facts.get("eboot_elf") or {}).get("version")
        if any(c["code"] == "H1" and ("matches no known" in c["message"] or "contents differ" in c["message"]
                                      or "not identified" in c["message"]) for c in warns) or not ver:
            sha = (r.facts.get("eboot_elf") or {}).get("sha256")
            off = (" " + fc.NATIVE_OFF_TEXT.format(ver="1.29", sha=sha)) if sha and any(   # GitHub #142
                c["code"] == "H1" and "slower translated code" in c["message"] for c in warns) else ""
            return "warn", (f"Unknown build, may still work: {name} at {elf} matches none of the Killzone 2 builds "
                            f"the port knows.{off} If the build or the game fails, make EBOOT.elf again from your own "
                            "1.29 update.")
        return "warn", f"May still work: {name} at {elf}: " + " ".join(c["message"].rstrip(".") + "." for c in warns)
    m = (r.facts.get("eboot_elf") or {}).get("match") or {}
    what = fc.build_name("1.29", m.get("title_id")) if m.get("title_id") else "Killzone 2 1.29"
    return "ok", f"{elf}: known build, {what}."


# ------------------------------------------------------------------------------------------------- the folder
def tests_filter_applies(toolkit_cmake=None):
    """True while the toolkit filters absolute source paths with "/tests/" (rc patch 2179 not in our series). An
    unreadable or absent file counts as True: the toolkit this release ships has the filter (checked by the test)."""
    for p in [toolkit_cmake] if toolkit_cmake else []:
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                return bool(TESTS_FILTER.search(f.read()))
        except OSError:
            pass
    return True


def deepest_rel(manifest=None):
    """The longest path an install writes below its folder: the payload's own files (manifest.json "files") and the
    caches (CACHE_DEEPEST). -> (relative path, its length)."""
    rels = list(CACHE_DEEPEST)
    if manifest:
        try:
            with open(manifest, encoding="utf-8") as f:
                rels += [e["path"] for e in json.load(f).get("files", []) if isinstance(e, dict) and e.get("path")]
        except (OSError, ValueError):
            pass
    rel = max(rels, key=len)
    return rel, len(rel)


def folder_slot(r, root, manifest=None, toolkit_cmake=None):
    if not root:
        return "missing", "No install folder was given. Choose an empty folder outside OneDrive (the default is fine)."
    bad = [c for c in r.checks if c["code"] in ("O1", "P1") and c["level"] == "FAIL"]
    if any(c["code"] == "O1" for c in bad):
        return "wrong", (f"OneDrive folder: the install folder {root} is inside OneDrive, which locks the build's "
                         "files while it syncs them. Choose a folder outside OneDrive (the default is fine).")
    if bad:
        return "wrong", f"The install folder {root}: " + bad[0]["message"]
    parts = [p for p in re.split(r"[\\/]+", root) if p]
    if "tests" in parts and tests_filter_applies(toolkit_cmake):
        return "wrong", (f"The install folder {root} is under a folder named \"tests\". The build's toolkit leaves "
                         "out every source file with a tests folder on its path, so the build would fail. Choose a "
                         "folder with no folder named tests on its path.")
    rel, n = deepest_rel(manifest)
    total = len(root.rstrip("\\/")) + 1 + n
    if total > PATH_LIMIT:
        most = PATH_LIMIT - 1 - n
        return "wrong", (f"The install folder {root} is {len(root.rstrip(chr(92) + '/'))} characters long. Its "
                         f"deepest file ({os.sep.join(rel.split('/')[:3])}{os.sep}...) would have a path of {total} "
                         f"characters, over Windows' {PATH_LIMIT + 1}-character limit. Choose a folder of at most "
                         f"{most} characters.")
    warns = [c["message"] for c in r.checks if c["code"] == "P2" and c["level"] == "WARN"]
    if warns:
        return "warn", f"May still work: {root}: " + warns[0]
    return "ok", f"{root}: outside OneDrive, no tests folder, paths stay under {PATH_LIMIT + 1} characters."


# ------------------------------------------------------------------------------------------------- the system
PF_AVX, PF_AVX2 = 39, 40          # IsProcessorFeaturePresent (winnt.h); Windows has no FMA3 flag
D3D_FEATURE_LEVEL_11_0 = 0xB000
IID_ID3D12DEVICE = (0x189819F1, 0x1DB6, 0x4B57, bytes((0xBE, 0x54, 0x18, 0x21, 0x33, 0x9B, 0x85, 0xF7)))


def cpu_state():
    """-> (state, text). Windows: AVX2 implies FMA3 on every CPU that has it; AVX without AVX2 cannot confirm FMA3
    (Sandy and Ivy Bridge lack it, Piledriver has it): warn, the game's own start check (kz2_cpu_check.c) decides.
    Linux: /proc/cpuinfo flags avx and fma."""
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            avx, avx2 = bool(k.IsProcessorFeaturePresent(PF_AVX)), bool(k.IsProcessorFeaturePresent(PF_AVX2))
        except (OSError, AttributeError):
            return "warn", "the CPU's features could not be read here; the game checks AVX and FMA3 when it starts"
        if avx2:
            return "ok", "the CPU has AVX and FMA3"
        if avx:
            return "warn", ("the CPU has AVX, but FMA3 cannot be confirmed here; the game checks it when it starts "
                            "and says so if it is missing")
        return "wrong", "the CPU has no AVX"
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
            flags = next((ln.split(":", 1)[1].split() for ln in f if ln.startswith("flags")), [])
    except OSError:
        flags = []
    if not flags:
        return "warn", "the CPU's features could not be read here; the game checks AVX and FMA3 when it starts"
    miss = [n for n, f in (("AVX", "avx"), ("FMA3", "fma")) if f not in flags]
    return ("wrong", "the CPU has no " + " and no ".join(miss)) if miss else ("ok", "the CPU has AVX and FMA3")


def gpu_state():
    """-> (state, text). Windows: D3D12CreateDevice(default adapter, feature level 11_0, ID3D12Device, NULL) returns
    S_FALSE when a device could be made and creates none (the D3D12 documentation's capability test). Elsewhere: not
    checked here."""
    if os.name != "nt":   # the port runs only on Windows (or a Windows Python under Proton): a Linux run is a host tool
        return "ok", "the graphics device is checked on Windows only (the game needs Direct3D 12)"
    import ctypes

    class GUID(ctypes.Structure):
        _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]
    try:
        dll = ctypes.WinDLL("d3d12.dll")
    except OSError:
        return "wrong", "Windows has no Direct3D 12 (d3d12.dll is missing); the game needs Windows 10 or 11"
    a, b, c, d = IID_ID3D12DEVICE
    iid = GUID(a, b, c, (ctypes.c_ubyte * 8)(*d))
    try:
        hr = dll.D3D12CreateDevice(None, D3D_FEATURE_LEVEL_11_0, ctypes.byref(iid), None) & 0xFFFFFFFF
    except (OSError, AttributeError) as e:
        return "warn", f"the graphics device could not be checked ({e}); the game needs Direct3D 12"
    if hr in (0, 1):
        return "ok", "a Direct3D 12 graphics device (feature level 11_0) is present"
    return "wrong", (f"no Direct3D 12 graphics device with feature level 11_0 was found (0x{hr:08X}); update the "
                     "graphics driver, or use a graphics card that supports Direct3D 12")


def system_slot(system=None):
    """system: {"cpu": (state, text), "gpu": (state, text)} to use instead of the real checks (tests)."""
    got = system or {"cpu": cpu_state(), "gpu": gpu_state()}
    parts = [got["cpu"], got["gpu"]]
    order = {"ok": 0, "warn": 1, "wrong": 2}
    state = max((s for s, _ in parts), key=order.get)
    text = "; ".join(t for _, t in parts) + "."
    text = text[0].upper() + text[1:]
    if state == "wrong":
        text += (" The port needs a CPU with AVX and FMA3 (Intel Haswell, 2013, AMD Piledriver, 2012, or newer) and a "
                 "Direct3D 12 graphics card.")
    elif state == "warn":
        text = "May still work: " + text
    return state, text


# -------------------------------------------------------------------------------------------------- the page
def run(dump="", update="", eboot="", root="", rpcs3="", manifest=None, toolkit_cmake=None, system=None,
        hashes=None, min_psarc=None):
    """-> [{"slot", "state", "reason"}] for SLOTS, in order."""
    out = {}
    if rpcs3 and not (dump and update and eboot):
        import rpcs3_import
        if rpcs3 == "auto":   # the setup's RPCS3 page left empty: the first RPCS3 found in the usual places
            found = rpcs3_import.detect()
            rpcs3 = found[0]["root"] if found else ""
        res = rpcs3_import.resolve(rpcs3) if rpcs3 else {"status": "not_found", "dump": "", "update": "", "eboot": "",
                                                          "problems": [{"text": "No RPCS3 install was found"}]}
        if res["status"] == "approval":
            note = (f"Your RPCS3 at {rpcs3} keeps its games outside its folder; the setup asks before it reads them "
                    "and checks them before the build.")
            for k in ("disc", "update", "eboot"):
                out[k] = ("warn", "May still work: " + note)
        dump, update, eboot = dump or res["dump"], update or res["update"], eboot or res["eboot"]
        note = "; ".join(p["text"] for p in res.get("problems", []))
        if res["status"] != "approval" and dump and not update:
            out["update"] = ("missing", f"Your RPCS3 has no usable 1.29 update for this disc ({note or 'none found'})."
                             " The setup needs the installed 1.29 update of your disc's region.")
        if res["status"] != "approval" and update and not eboot:
            out["eboot"] = ("missing", f"Your RPCS3's update folder {update} has no decrypted EBOOT.elf "
                            f"({note or 'none found'}). {NEED_EBOOT}")
        if res["status"] == "not_found" and not dump:
            out["disc"] = ("missing", "; ".join(p["text"] for p in res["problems"]) + ". " + NEED_DISC)
    r, dump_r, update_r, elf = fc.collect(dump or "", update or None, eboot or None, root or None, None,
                                          min_psarc or fc.MIN_PSARC_BYTES, hashes=hashes or fc.HASHES_FILE,
                                          skip_archive_hash=True)
    if "disc" not in out:
        out["disc"] = ("missing", "No disc dump was given. " + NEED_DISC) if not dump else disc_slot(r, dump_r)
    if "update" not in out:
        out["update"] = (("missing", "No update folder was given. The setup needs the installed 1.29 update of your "
                          "disc's region.") if not update else update_slot(r, update_r, dump_r))
    if "eboot" not in out:
        out["eboot"] = eboot_slot(r, elf, hashes)
    online = [c for c in r.checks if c["code"] == "O2" and c["level"] == "FAIL"]
    for c in online:   # an online-only OneDrive file: the slot whose path it names
        for k, p in (("eboot", elf), ("update", update_r), ("disc", dump_r)):
            if p and p in c["message"]:
                out[k] = ("wrong", c["message"])
                break
    out["folder"] = folder_slot(r, root, manifest, toolkit_cmake)
    out["system"] = system_slot(system)
    return [{"slot": k, "state": out[k][0], "reason": out[k][1]} for k in SLOTS]


def overall(slots):
    states = {s["state"] for s in slots}
    return "wrong" if states & {"wrong", "missing"} else "warn" if "warn" in states else "ok"


def check_lines(slots):
    def q(t):
        return t.replace("\\", "\\\\").replace('"', '\\"')
    return [f'CHECK slot={s["slot"]} state={s["state"]} reason="{q(s["reason"])}"' for s in slots] + \
        [f"CHECK-RESULT state={overall(slots)}"]


def page(slots):
    lines = ["Checking your files before the build.", ""]
    for s in slots:
        lines.append(f"[{MARK[s['state']]}] {LABELS[s['slot']]}: {s['reason']}")
    lines += ["", TESTED_LINE, ""]
    st = overall(slots)
    if st == "ok":
        lines.append("Everything is ready: the build can start.")
    elif st == "warn":
        lines.append("Nothing here stops the build, but the items marked WARN may still work, or may not. The build "
                     "starts only if you choose to continue past them.")
    else:
        lines.append("Fix the items marked FIX, then check again. The build does not start until they are fixed.")
    return lines


def write_result(path, slots):
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\r\n" if os.name == "nt" else "\n") as f:
        f.write(f"status={overall(slots)}\n")
        f.writelines(ln + "\n" for ln in check_lines(slots))
        f.writelines(f"LINE {ln}\n" for ln in page(slots))
    os.replace(tmp, path)


def default_manifest():
    for d in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))):
        p = os.path.join(d, "manifest.json")
        if os.path.isfile(p):
            return p
    return None


def default_toolkit_cmake(root=""):
    for p in ([os.path.join(root, "ps3recomp", "CMakeLists.txt")] if root else []) + [
            os.path.join(os.path.dirname(os.path.dirname(HERE)), "ps3recomp", "CMakeLists.txt"),
            os.path.join(os.path.dirname(os.path.dirname(HERE)), "work", "ps3recomp-patched", "CMakeLists.txt")]:
        if os.path.isfile(p):
            return p
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("dump", "update", "eboot", "rpcs3", "root"):
        ap.add_argument("--" + k, default="")
    ap.add_argument("--manifest", default=None, help="the payload's manifest.json (default: found near this script)")
    ap.add_argument("--toolkit-cmake", default=None, help="the toolkit's CMakeLists.txt (the tests-folder filter)")
    ap.add_argument("--page", action="store_true", help="also print the page the player reads")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--result-file", default="")
    a = ap.parse_args(argv)
    try:
        slots = run(a.dump, a.update, a.eboot, a.root, a.rpcs3, a.manifest or default_manifest(),
                    a.toolkit_cmake or default_toolkit_cmake(a.root))
    except Exception as e:   # the setup's helper contract: always a result
        slots = [{"slot": k, "state": "warn", "reason": f"May still work: not checked, the check could not run ({e}); "
                  "the build's first step checks the files again."} for k in SLOTS]
    if a.result_file:
        write_result(a.result_file, slots)
    if a.json:
        print(json.dumps({"state": overall(slots), "slots": slots}, indent=1))
    else:
        print("\n".join(check_lines(slots)))
        if a.page:
            print("\n".join(page(slots)))
    return {"ok": 0, "warn": 1}.get(overall(slots), 2)


if __name__ == "__main__":
    sys.exit(main())
