#!/usr/bin/env python3
"""Get the update from Sony: Killzone 2's glue around the shared update fetch (update_fetch.py).

The setup's check page (installer/kz2.iss), the launcher's first-run console and the portable zip's console
(firstrun.py --interactive) offer it when the check finds no usable update (U0, U1 or U3). Everything that goes online
or starts a program is in update_fetch.py, vendored unchanged from Project Helghast (Project Helghast, the Killzone 3 PC
port, same author, MIT; it holds KZ2's own table row, GAMES["kz2"], and runs with no sibling module): it reads Sony's update list for the disc's title id over HTTPS (Sony's own root pinned), downloads the
packages it names from Sony's package server (plain http; resumes a partial file), checks each one's size and SHA-1
against the list, the package's own SHA-1 trailer, its header size and its title id, and has the player's RPCS3 install
them one at a time in order (`rpcs3 --headless --installpkg PKG`), refusing anything without consent=True. This file
adds only what is Killzone 2's own:
  - the offer the player reads first, with the exact packages, sizes, servers and folder (from
    firstrun_check.UPDATE_PACKAGES, the one table of the packages; public/docs/GETTING-FILES.md lists the same rows and
    test_update_fetch.py compares the two), shown before anything is contacted;
  - a second check of each downloaded package against that table (name's version, exact size): a mismatch is refused
    and the file deleted, even when Sony's list agrees with it;
  - the result judged by the files, never by RPCS3's exit code: after the shared module's own KZ2 check (its
    update_ok: EBOOT.BIN, added_data_ps3.psarc, a non-empty patch_data_ps3, APP_VER 01.29), first-run's own update
    checks (firstrun_check.check_update: U1 says APP_VER 01.29, U2 USRDIR/EBOOT.BIN, U3 the update's data);
  - the packages deleted after a good install when the player agrees (clean);
  - the wizard's result file (key=value lines, rpcs3_import._write) and a redacted log (logs/update-fetch.log; every
    line through update_fetch.redact, so a path keeps only its last part and no Windows user name is written).
The shared table's KZ2 row (ids, tested serial, versions, size, cap) is checked against firstrun_check's tables by
test_update_fetch.py (G1d), not patched here.
No keys, no game files, no third-party servers: the only hosts are update_fetch.SONY_HOSTS. RPCS3 is never installed
here: without one the packages are only downloaded, and the player is told so before saying yes.

    update_get.py offer (--disc D | --rpcs3 DIR|auto) --root R --out F
        status=ok|none, tid=, rpcs3=, line=<the offer, one per line> | reason=<why there is nothing to offer>
    update_get.py run (--disc D | --rpcs3 DIR|auto) --root R [--rpcs3 DIR] --yes [--yes-install] --out F
        status=ok|manual|fail, reason=..., update=<the installed update folder>, pkg=<downloaded file>
    update_get.py clean (--disc D | --tid ID) --root R --out F
        status=ok, freed=<bytes>: deletes the downloaded packages (and any partial file) of that title id
Exit 0 = ok, 1 = not done (the result file says why), 3 = unexpected error (status=error).
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import firstrun_check as FC  # noqa: E402
import update_fetch as U  # noqa: E402  (shared, vendored unchanged)

GAME = "kz2"
LIST_HOST = "a0.ww.np.dl.playstation.net"
PKG_HOST = "b0.ww.np.dl.playstation.net"
LOG_NAME = "update-fetch.log"

TEXT = {
    # RPCS3 steps are named, never spelt out as menu paths (rpcs3_import.py's rule): "(see its documentation)"
    "no_rpcs3": ("No RPCS3 was found, so the packages are only downloaded and checked; this project does not install "
                 "RPCS3. Install them yourself in RPCS3 (see its documentation) or on a PS3: {first} first, then "
                 "{then}."),
    "not_started": ("The packages are downloaded and checked; RPCS3 was not started. Install them in RPCS3 (see its "
                    "documentation): {first} first, then {then}."),
    "table": ("The downloaded package {got} does not match the package this release knows for {tid} ({want}). It was "
              "deleted. Nothing was installed."),
    "check_failed": ("RPCS3 ran, but the update folder {path} does not pass the first-run check: {why}. Install the "
                     "packages by hand in RPCS3 (see its documentation), 1.28 first, then 1.29."),
    "no_offer": "There is nothing to download for this disc: {why}",
}


def packages(tid):
    """[(version, file name, size)] of a title id's update in install order (firstrun_check.UPDATE_PACKAGES), or []."""
    return list(FC.UPDATE_PACKAGES.get(tid) or ())


def work_dir(root, tid):
    """Where update_fetch.fetch() puts a title's packages inside the install folder: <root>/update-fetch/<tid>."""
    return os.path.join(os.path.abspath(root), U.WORK_SUB, tid)


def mib(n):
    """Bytes as decimal megabytes (110,143,872 bytes = 110 MB)."""
    return f"{n / 1e6:,.0f} MB"


def rpcs3_root(hint):
    """The player's RPCS3 folder that holds a program to start: the folder they named, else the first one the shared
    locator finds (rpcs3_import.detect); '' when there is none."""
    import rpcs3_import as RI
    if hint and hint != "auto":
        return hint if U.rpcs3_exe(hint) else ""
    for c in RI.detect(None):
        if U.rpcs3_exe(c["root"]):
            return c["root"]
    return ""


def disc_of(disc, rpcs3):
    """The disc dump to take the title id from: the one given, else the one the player's RPCS3 lists (rpcs3_import)."""
    if disc:
        return disc
    if not rpcs3:
        return ""
    import rpcs3_import as RI
    try:
        return RI.resolve(rpcs3, allow_outside=True).get("dump") or ""
    except Exception:      # any RPCS3 reading problem is "no disc"; the check page says what RPCS3 lacks
        return ""


def offer_lines(tid, root, rpcs3):
    """The question shown before anything is contacted: what is downloaded, from where, how big, where it is kept and
    what happens next. tid must be in UPDATE_PACKAGES (plan() refuses the others first)."""
    p = packages(tid)
    g = FC.REGIONS[tid]
    total = sum(s for _v, _n, s in p)
    lines = [f"Killzone 2's update for your disc ({tid}, {g['region']}) can be downloaded from Sony's own servers.",
             "  What: " + ", then ".join(f"{v} ({n}, {s:,} bytes)" for v, n, s in p) +
             f"; {total:,} bytes ({mib(total)}) in all.",
             f"  From: Sony's update list for {tid} (https://{LIST_HOST}/tpl/np/{tid}/{tid}-ver.xml), then the package "
             f"server it names ({PKG_HOST}). No other server.",
             "  Checked: each package's size and SHA-1 against Sony's list and this release's own table, and the "
             "package's own checksum and title id. A package that fails is deleted.",
             f"  Kept in: {work_dir(root, tid)} (you can delete them after the install).",
             "  Sent: your disc's title id, inside the address. Nothing else about you or your computer, apart from "
             "what every web request carries, such as your IP address."]
    if rpcs3:
        lines.append(f"  Then: your RPCS3 ({os.path.join(rpcs3, os.path.basename(U.rpcs3_exe(rpcs3)))}) installs "
                     f"{p[0][0]}, then {p[1][0]}, without a window, after a second question. RPCS3 must be closed.")
    else:
        lines.append("  Then: " + TEXT["no_rpcs3"].format(first=p[0][1], then=p[1][1]))
    if not g["tested"]:
        lines.append(f"  {FC.disc_label(tid)} is accepted but untested (tested: the US disc, BCUS98116).")
    lines.append("Nothing is contacted unless you say yes.")
    return lines


INSTALL_QUESTION = "Start your RPCS3 now to install them, one after the other ({first} first)?"


def _table_check(tid, pkgs):
    """Each downloaded package against UPDATE_PACKAGES: same count, same version in the same order, the exact size.
    -> None or the reason (and the files are deleted)."""
    want = packages(tid)
    bad = ""
    if len(pkgs) != len(want):
        bad = f"{len(pkgs)} package(s)"
    for path, (ver, name, size) in zip(pkgs, want):
        got = os.path.getsize(path) if os.path.isfile(path) else -1
        if bad or got != size or not os.path.basename(path).endswith(f"_0{ver}.pkg"):
            bad = bad or f"{os.path.basename(path)}, {got:,} bytes"
            want_t = f"{name}, {size:,} bytes"
            for q in pkgs:
                try:
                    os.remove(q)
                except OSError:
                    pass
            return TEXT["table"].format(got=bad, tid=tid, want=want_t)
    return None


def judge(upd, tid):
    """The installed update folder through first-run's own checks (U1 APP_VER 01.29, U2, U3). -> (ok, why)."""
    r = FC.Report()
    try:
        FC.check_update(r, upd, tid)
    except OSError as e:
        return False, type(e).__name__
    bad = [c for c in r.checks if c["code"] in ("U1", "U2", "U3") and c["level"] != "OK"]
    return (not bad), "; ".join(c["message"] for c in bad)


def run(disc, root, rpcs3="", yes=False, yes_install=False, log=None, install_timeout=U.INSTALL_TIMEOUT,
        argv_prefix=(), **kw):
    """The chain: title id from the disc, fetch (only with yes), the table check, RPCS3's install (only with
    yes_install and an RPCS3), first-run's update checks. -> {"ok", "code", "reasons", "pkgs", "update", "log"}.
    kw: update_fetch test hooks (lists, allow_http, hosts, timeout)."""
    log = [] if log is None else log
    tid = U.disc_title_id(disc) if disc else ""
    out = {"ok": False, "code": "", "reasons": [], "pkgs": [], "update": "", "log": log, "tid": tid}
    f = U.fetch(GAME, tid, root, consent=yes is True, **kw)
    log.extend(f.get("log", []))
    if not f["ok"]:
        return dict(out, code=f["code"], reasons=[f["text"]] if f.get("text") else [])
    bad = _table_check(tid, f["pkgs"])
    if bad:
        log.append("update fetch: table mismatch")
        return dict(out, code="table", reasons=[bad])
    out["pkgs"] = f["pkgs"]
    exe = U.rpcs3_exe(rpcs3)
    p = packages(tid)
    if not exe:
        return dict(out, code="manual", reasons=[TEXT["no_rpcs3"].format(first=p[0][1], then=p[1][1])])
    if yes_install is not True:      # downloaded, but RPCS3 not started (the second question's no)
        return dict(out, code="manual", reasons=[TEXT["not_started"].format(first=p[0][1], then=p[1][1])])
    upd = U.update_dir_of(rpcs3, tid)
    r = U.install(GAME, exe, f["pkgs"], upd, consent=yes_install is True, timeout=install_timeout,
                  argv_prefix=argv_prefix)
    log.extend(r["log"])
    if not r["ok"]:
        return dict(out, code=r["code"], reasons=[r["text"]] if r["text"] else [])
    ok, why = judge(upd, tid)
    if not ok:
        log.append("update fetch: first-run update check failed")
        return dict(out, code="check_failed", reasons=[TEXT["check_failed"].format(path=upd, why=why)])
    log.append("update fetch: update folder passes U1-U3")
    return dict(out, ok=True, code="ok", update=upd)


def clean(root, tid):
    """Delete the downloaded packages (and partial files) of tid; the folder goes when it is left empty. -> bytes freed.
    Only <root>/update-fetch/<tid>/<tid>_*.pkg[.part] files are touched (the names fetch() gives them)."""
    d = work_dir(root, tid)
    freed = 0
    try:
        names = os.listdir(d)
    except OSError:
        return 0
    for n in names:
        p = os.path.join(d, n)
        if n.startswith(tid + "_") and (n.endswith(".pkg") or n.endswith(".pkg.part")) and os.path.isfile(p) \
                and not os.path.islink(p):
            try:
                s = os.path.getsize(p)
                os.remove(p)
                freed += s
            except OSError:
                pass
    for sub in (d, os.path.dirname(d)):
        try:
            os.rmdir(sub)      # only when empty (RPCS3's output notes stay until the uninstall)
        except OSError:
            pass
    return freed


def write_log(root, lines):
    """Append the redacted lines to <root>/logs/update-fetch.log (update_fetch.redact: a path becomes
    <path>\\<its last part>)."""
    try:
        d = os.path.join(root, "logs")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, LOG_NAME), "a", encoding="utf-8") as f:
            for ln in lines:
                f.write(U.redact(ln) + "\n")
    except OSError:
        pass


def console(root, disc, rpcs3_hint, ask, say, notes):
    """The console's offer (firstrun.py --interactive): the offer, a yes (default no), then the RPCS3 question (default
    no), the chain, then the clean-up question. -> the installed update folder, or '' (declined, not offered, failed)."""
    tid = U.disc_title_id(disc) if disc else ""
    pl = U.plan(GAME, tid)
    if not pl["ok"] or tid not in FC.UPDATE_PACKAGES:
        notes.append("# update fetch: not offered (" + (pl.get("code") or "no table row") + ")")
        return ""
    rp = rpcs3_root(rpcs3_hint)
    say("")
    for ln in offer_lines(tid, root, rp):
        say(ln)

    def yes(q):
        try:
            return ask(f"{q} [y/N] ").strip().lower().startswith("y")
        except (EOFError, StopIteration):
            return False
    if not yes("Download it from Sony now?"):
        notes.append("# update fetch: declined")
        return ""
    yi = bool(rp) and yes(INSTALL_QUESTION.format(first=packages(tid)[0][0]))
    say("Downloading from Sony and checking (a few minutes)...")
    log = []
    r = run(disc, root, rp, True, yi, log)
    write_log(root, log)
    notes.extend(U.redact(x) for x in log)
    for x in r["reasons"]:
        say("  " + x)
    if r["code"] == "manual" or (r["pkgs"] and not yi):
        say("  Downloaded: " + ", ".join(r["pkgs"]))
    if not r["ok"]:
        return ""
    say(f"The update is installed in {r['update']}.")
    if yes(f"Delete the downloaded packages ({mib(sum(s for _v, _n, s in packages(tid)))})?"):
        say(f"  Deleted ({mib(clean(root, tid))}).")
    return r["update"]


def _main(argv=None):
    import rpcs3_import as RI
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("offer", "run", "clean"))
    ap.add_argument("--disc", default="")
    ap.add_argument("--tid", default="")
    ap.add_argument("--rpcs3", default="", help="the player's RPCS3 folder, or auto")
    ap.add_argument("--root", required=True, help="the install folder (the packages go to <root>/update-fetch/<id>)")
    ap.add_argument("--yes", action="store_true", help="the player said yes to the download")
    ap.add_argument("--yes-install", action="store_true", help="the player said yes to starting RPCS3")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rp = rpcs3_root(a.rpcs3) if a.rpcs3 else ""
    disc = disc_of(a.disc, rp or (a.rpcs3 if a.rpcs3 != "auto" else ""))
    if a.cmd == "clean":
        tid = a.tid or U.disc_title_id(disc)
        freed = clean(a.root, tid) if tid in FC.UPDATE_PACKAGES else 0
        RI._write(a.out, [("status", "ok"), ("freed", freed), ("line", f"Deleted ({mib(freed)}).")])
        return 0
    tid = U.disc_title_id(disc) if disc else ""
    if a.cmd == "offer":
        pl = U.plan(GAME, tid)
        if not pl["ok"] or tid not in FC.UPDATE_PACKAGES:
            RI._write(a.out, [("status", "none"), ("reason", TEXT["no_offer"].format(why=pl.get("text") or tid))])
            return 1
        RI._write(a.out, [("status", "ok"), ("tid", tid), ("rpcs3", rp)] +
                  [("line", x) for x in offer_lines(tid, a.root, rp)] +
                  [("install", INSTALL_QUESTION.format(first=packages(tid)[0][0])) if rp else ("install", "")] +
                  [("clean", f"Delete the downloaded packages ({mib(sum(s for _v, _n, s in packages(tid)))})?")])
        return 0
    log = []
    r = run(disc, a.root, rp, a.yes, a.yes_install, log)
    write_log(a.root, log + [f"update fetch: result {r['code']}"])
    status = "ok" if r["ok"] else ("manual" if r["code"] == "manual" else "fail")
    RI._write(a.out, [("status", status), ("code", r["code"]), ("tid", tid), ("update", r["update"])] +
              [("reason", x) for x in r["reasons"]] + [("pkg", p) for p in r["pkgs"]])
    return 0 if r["ok"] else 1


def main(argv=None):
    """_main, but an unexpected error still leaves status=error in --out (the wizard polls for the file)."""
    try:
        return _main(argv)
    except Exception as e:  # noqa: BLE001
        import rpcs3_import as RI
        out = RI._out_arg(sys.argv[1:] if argv is None else list(argv))
        if out:
            try:
                RI._write(out, [("status", "error"), ("reason", "The update download stopped on an unexpected error "
                                 f"({type(e).__name__}). Install the update by hand in RPCS3 instead.")])
            except OSError:
                pass
        import traceback
        traceback.print_exc()
        return 3


if __name__ == "__main__":
    sys.exit(main())
