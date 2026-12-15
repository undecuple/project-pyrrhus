#!/usr/bin/env python3
"""Host test: "Get the update from Sony" (release rounds 122-123): the shared update fetch and Killzone 2's glue.

Part 1, the shared module (update_fetch.py; vendored unchanged from Project Helghast, Project Helghast, MIT, same author):
the vendored files equal the snapshot (SHA-256 of each body without the two header lines); the module in our tree runs
on its own inline process rules, path rule and RESULT lines (no rpcs3_proc, pathrules or firstrun_result here); then
the shared test (update_fetch_shared_tests.py, vendored unchanged from KZ3's test_update_fetch.py) runs the module-only
way, its case M1: copied with update_fetch.py alone into an empty folder and run there with `python3 -I` (fake HTTP and
TLS servers on 127.0.0.1, synthetic PKGs, a fake rpcs3, the KZ2 table row N1-N5, the inline fallbacks, its mutants).

Part 2, KZ2's glue (update_get.py, firstrun.py update_fetch_offer, the payload, the setup and the docs), against a local mock of Sony's two servers (the shared test's Srv) and a fake rpcs3 that writes an
update folder like RPCS3 would (PARAM.SFO, USRDIR/EBOOT.BIN, added_data_ps3.psarc, patch_data_ps3/): good, truncated
then resumed, wrong size, wrong SHA-1, bad trailer, a package this release does not know (table), server error and
server down, RPCS3 missing or not started, 1.29 installed without 1.28's data, APP_VER left at 01.28, the clean-up, the
wizard's command line, the console's default no, redaction, and the package table against GETTING-FILES.md.
Never the real network or the real RPCS3; no game data.

    python3 tools/release/test_update_fetch.py          (exit 0 = PASS, 1 = FAIL)
"""
import contextlib
import hashlib
import http.server
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

FAILS = []


def check(cond, what):
    if not cond:
        FAILS.append(what)
        print("FAIL", what)


# ------------------------------------------------------------------------------------------- part 1: shared module
VENDORED = {   # body SHA-256 (the file without lines 2-3) = KZ3's file at that commit (work/kz3-import/kz3-<commit>)
    "update_fetch.py": ("56ac2c56c2a90e116f9d6e593ee298466185efe6d66c673f26445328e437f95c", b"80ae851d"),
    "update_fetch_shared_tests.py": ("229bc64baa87e28b43719045f57b026e804977bb91dbf3f3027b2b1241d8ccf1", b"0cecda66"),  # its test_update_fetch.py
}
# An earlier change's glue for the 0e27bd9b module; the 80ae851d module carries these itself, so they must not come back
GONE = ("rpcs3_proc.py", "pathrules.py", "firstrun_result.py")


def vendored_cases():
    for name, (want, commit) in VENDORED.items():
        lines = open(os.path.join(HERE, name), "rb").read().split(b"\n")
        body = b"\n".join(lines[:1] + lines[3:])
        check(hashlib.sha256(body).hexdigest() == want and (b"From KZ3 " + commit + b" tools/release/" in lines[1]   # the public export writes KZ3 commit ids as the project
                    or b"From Project Helghast tools/release/" in lines[1])
              and b"MIT" in lines[1] and b"same author" in lines[1], f"V1 {name} is the shared file unchanged, with its source line")
    check(not [n for n in GONE if os.path.exists(os.path.join(HERE, n))], "V2 no sibling glue: the module runs on its own")
    import update_fetch as U
    check(type(U.D).__name__ == "SimpleNamespace", "V3 in our tree the module uses its inline process rules")


def module_only_case():
    """M1 the shared test the module-only way: an empty folder holding only update_fetch.py and the shared test (under
    its own name, test_update_fetch.py), run there with -I (no sys.path from here, no user site). Not nested, so its
    mutants run too; exit 77 = everything passed but its TLS cases were skipped (no openssl)."""
    import subprocess
    with tempfile.TemporaryDirectory(prefix="kz2-uf-m1-") as t:
        shutil.copy(os.path.join(HERE, "update_fetch.py"), os.path.join(t, "update_fetch.py"))
        shutil.copy(os.path.join(HERE, "update_fetch_shared_tests.py"), os.path.join(t, "test_update_fetch.py"))
        env = {k: v for k, v in os.environ.items() if k != "UF_NESTED"}
        r = subprocess.run([sys.executable, "-I", os.path.join(t, "test_update_fetch.py")], capture_output=True,
                           text=True, env=env, timeout=900, cwd=t)
        out = r.stdout.splitlines()
        alive = [ln for ln in out if ln.startswith("mutant ALIVE")]     # (its mutants' own FAIL lines are expected)
        check(r.returncode in (0, 77) and out and out[-1] == "test_update_fetch: PASS" and not alive,
              f"M1 shared test, module-only: rc {r.returncode} {out[-3:]} {alive} {r.stderr[-300:]}")
        caught = sum(1 for ln in out if ln.startswith("mutant caught:"))
        check(caught >= 12, f"M1b the shared mutants ran and were caught ({caught})")
        if r.returncode == 77:
            print("note: shared TLS cases skipped (openssl missing)")


# ------------------------------------------------------------------------------------------------ part 2: KZ2 glue
FAKE_KZ2 = r'''
import json, os, struct, sys
here = os.path.dirname(os.path.abspath(__file__))
mode = open(os.path.join(here, "mode.txt"), encoding="utf-8").read().strip()
pkg = sys.argv[-1]
with open(os.path.join(here, "calls.jsonl"), "a", encoding="utf-8") as f:
    f.write(json.dumps({"argv": sys.argv, "pkg": os.path.basename(pkg)}) + "\n")
upd = open(os.path.join(here, "update_dir.txt"), encoding="utf-8").read()
def sfo(**kv):
    keys, data, ents = b"", b"", b""
    for k, v in kv.items():
        raw = v.encode() + b"\0"; mx = max(len(raw), 8)
        ents += struct.pack("<HHIII", len(keys), 0x0204, len(raw), mx, len(data))
        keys += k.encode() + b"\0"; data += raw.ljust(mx, b"\0")
    kt = 20 + len(ents)
    return b"\0PSF" + struct.pack("<IIII", 0x101, kt, kt + len(keys), len(kv)) + ents + keys + data
def put(rel, b):
    p = os.path.join(upd, *rel.split("/")); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
ver = "01.28" if "_01.28" in pkg else "01.29"
tid = "BCES00081" if mode == "otherregion" else os.path.basename(pkg).split("_")[0]
if mode == "nothing" or (mode == "only129" and ver == "01.28") or (mode == "stop128" and ver == "01.29"):
    sys.exit(0)
put("PARAM.SFO", sfo(TITLE_ID=tid, APP_VER=ver, CATEGORY="GD", VERSION="01.00"))
put("USRDIR/EBOOT.BIN", b"SCE\0" + b"x" * 60)
if ver == "01.28":
    put("USRDIR/added_data_ps3.psarc", b"PSAR" + b"\0" * 60)
    put("USRDIR/patch_data_ps3/a.pspatch", b"x")
sys.exit(0)
'''


class Err500:
    """A server that answers every request with HTTP 500."""

    def __init__(self):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_error(500)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.lists = f"http://127.0.0.1:{self.httpd.server_address[1]}" + "/tpl/np/{tid}/{tid}-ver.xml"

    def stop(self):
        self.httpd.shutdown()


def glue_cases():
    import firstrun as FR
    import firstrun_check as FC
    import update_fetch as U
    import update_fetch_shared_tests as S
    import update_get as G
    from test_firstrun_check import make_dump
    US = "BCUS98116"
    real_table = dict(FC.UPDATE_PACKAGES)
    tmp = tempfile.mkdtemp(prefix="kz2-upd-")
    srv = S.Srv()
    try:
        k128, _ = S.make_pkg(US, body_len=5000, seed=5)
        k129, _ = S.make_pkg(US, body_len=3000, seed=7)
        # the table with the synthetic packages' sizes (the real ones are 93,569,456 and 16,574,416 bytes)
        FC.UPDATE_PACKAGES[US] = (("1.28", real_table[US][0][1], len(k128)), ("1.29", real_table[US][1][1], len(k129)))
        srv.add_list(US, [("01.28", "k128.pkg", k128, None, None), ("01.29", "k129.pkg", k129, None, None)])
        kw = dict(lists=srv.lists, allow_http=True, hosts=("127.0.0.1",), timeout=3)
        root = os.path.join(tmp, "Project Pyrrhus ü")
        disc = make_dump(os.path.join(tmp, "disc"))
        rp = os.path.join(tmp, "RPCS3 dir")
        os.makedirs(rp)
        open(os.path.join(rp, "rpcs3.exe"), "w").close()
        fake = os.path.join(rp, "fake.py")
        open(fake, "w", encoding="utf-8").write(FAKE_KZ2)
        upd = U.update_dir_of(rp, US)
        open(os.path.join(rp, "update_dir.txt"), "w", encoding="utf-8").write(upd)
        pre = [sys.executable, fake]

        def mode(m):
            open(os.path.join(rp, "mode.txt"), "w").write(m)
            shutil.rmtree(upd, ignore_errors=True)
            try:
                os.remove(os.path.join(rp, "calls.jsonl"))
            except OSError:
                pass

        def calls():
            try:
                return [json.loads(x)["pkg"] for x in open(os.path.join(rp, "calls.jsonl"), encoding="utf-8")]
            except OSError:
                return []

        # G1 the offer: packages, sizes, total, both servers, the folder, the RPCS3 step; no request made by it
        FC.UPDATE_PACKAGES[US] = real_table[US]
        lines = G.offer_lines(US, root, rp)
        t = "\n".join(lines)
        check(all(x in t for x in (real_table[US][0][1], real_table[US][1][1], "93,569,456 bytes", "16,574,416 bytes",
                                   "110,143,872 bytes", "https://a0.ww.np.dl.playstation.net/tpl/np/BCUS98116/BCUS98116-ver.xml",
                                   "b0.ww.np.dl.playstation.net", os.path.join(root, "update-fetch", US),
                                   "Nothing is contacted unless you say yes", "1.28, then 1.29"))
              and t.index("A0128") < t.index("A0129") and not srv.reqs, f"G1 the offer names what, where, how big {t}")
        t2 = "\n".join(G.offer_lines(US, root, ""))
        check("No RPCS3 was found" in t2 and "does not install RPCS3" in t2, "G1b without RPCS3 the offer says so first")
        t3 = "\n".join(G.offer_lines("BCAS20066", root, rp))
        check("324,046,608 bytes" in t3 and "BCAS20066" in t3 and "untested" in t3, "G1c the Asian disc: its own packages, untested")
        # G1d the shared table's KZ2 row against our own tables (it is written out in the shared module, not patched)
        g = U.GAMES["kz2"]
        check(set(g["ids"]) == set(FC.TITLE_IDS) == set(FC.UPDATE_PACKAGES) and g["tested"] == FC.TITLE_ID
              and [k for k, v in FC.REGIONS.items() if v["tested"]] == [FC.TITLE_ID]
              and all(g["versions"] == ["0" + v for v, _n, _s in p] for p in real_table.values())
              and g["max_bytes"] == max(s for p in real_table.values() for _v, _n, s in p) == 324_046_608
              and g["approx_mb"] == round(sum(s for _v, _n, s in real_table[US]) / 1e6) == 110
              and g["update_ok"]["sfo"] == {"APP_VER": "0" + FC.UPDATE_PACKAGES[US][-1][0]},
              f"G1d the shared KZ2 row equals firstrun_check (ids, tested, versions, cap, size, APP_VER) {g}")
        FC.UPDATE_PACKAGES[US] = (("1.28", real_table[US][0][1], len(k128)), ("1.29", real_table[US][1][1], len(k129)))

        # G2 no yes: no request, no process
        mode("good")
        r = G.run(disc, root, rp, False, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "no_consent" and not srv.reqs and not calls(), "G2 no yes: nothing contacted or started")

        # G3 good: both downloaded, installed 1.28 then 1.29, U1-U3 pass on the result
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(r["ok"] and r["update"] == upd and calls() == ["BCUS98116_01.28.pkg", "BCUS98116_01.29.pkg"],
              f"G3 good: installed in order and checked {r['code']} {r['reasons']} {calls()}")
        check(all(os.path.dirname(p) == G.work_dir(root, US) for p in r["pkgs"]), "G3b packages kept in <install>/update-fetch/<id>")
        ok, why = G.judge(upd, US)
        check(ok, f"G3c first-run's U1-U3 pass on the installed folder {why}")
        # G3d downloaded again only when missing (only the list is read)
        n = len(srv.reqs)
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(r["ok"] and len(srv.reqs) == n + 1, "G3d verified packages are not downloaded again")

        # G4 truncated: the first download is cut; the next run resumes with a Range request
        G.clean(root, US)
        srv.mode["cut_once"] = True
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "download_failed" and "continues where it stopped" in r["reasons"][0],
              f"G4a a cut download: plain message {r['code']}")
        srv.reqs.clear()
        mode("good")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(r["ok"] and any(rg and rg != "bytes=0-" for _p, rg in srv.reqs), f"G4b resumed with Range and installed {r['code']}")

        # G5 wrong size in Sony's list (more than the file) and a package this release does not know (table)
        G.clean(root, US)
        srv.add_list(US, [("01.28", "k128.pkg", k128, None, len(k128) + 7), ("01.29", "k129.pkg", k129, None, None)])
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] in ("download_failed", "wrong_size") and not calls()[2:], f"G5a wrong size refused {r['code']}")
        srv.add_list(US, [("01.28", "k128.pkg", k128, None, None), ("01.29", "k129.pkg", k129, None, None)])
        G.clean(root, US)
        FC.UPDATE_PACKAGES[US] = (("1.28", real_table[US][0][1], len(k128) + 1), ("1.29", real_table[US][1][1], len(k129)))
        mode("good")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "table" and "does not match the package this release knows" in r["reasons"][0]
              and not calls() and not [n for n in os.listdir(G.work_dir(root, US)) if n.endswith(".pkg")],
              f"G5b a package the table does not know: refused, deleted, nothing installed {r['code']}")
        FC.UPDATE_PACKAGES[US] = (("1.28", real_table[US][0][1], len(k128)), ("1.29", real_table[US][1][1], len(k129)))

        # G6 wrong SHA-1 in the list, and a package whose own trailer is wrong
        G.clean(root, US)
        srv.add_list(US, [("01.28", "k128.pkg", k128, "0" * 40, None), ("01.29", "k129.pkg", k129, None, None)])
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "wrong_sha1" and "removed" in r["reasons"][0], f"G6a wrong SHA-1 refused {r['code']}")
        bad, _ = S.make_pkg(US, body_len=5000, seed=5, bad_trailer=True)
        srv.add_list(US, [("01.28", "k128.pkg", bad, None, None), ("01.29", "k129.pkg", k129, None, None)])
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "wrong_trailer" and not calls(), f"G6b bad trailer refused {r['code']}")
        srv.add_list(US, [("01.28", "k128.pkg", k128, None, None), ("01.29", "k129.pkg", k129, None, None)])

        # G7 server error (HTTP 500) and server down
        e5 = Err500()
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **dict(kw, lists=e5.lists))
        e5.stop()
        check(not r["ok"] and r["code"] == "list_unreachable" and "HTTP 500" in r["reasons"][0], f"G7a server error {r['reasons']}")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **dict(kw, lists="http://127.0.0.1:9/tpl/np/{tid}/{tid}-ver.xml"))
        check(not r["ok"] and r["code"] == "list_unreachable" and "Check your internet connection" in r["reasons"][0], "G7b server down")

        # G8 RPCS3 leaves 1.29 without 1.28's data, or stops at 1.28: refused by the files, not the exit code
        mode("only129")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "not_installed" and "added_data_ps3.psarc" in r["reasons"][0], f"G8a 1.29 without data {r['code']}")
        mode("stop128")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "not_installed" and "APP_VER is 01.28, not 01.29" in r["reasons"][0]
              and "in the order listed" in r["reasons"][0],
              f"G8b APP_VER left at 01.28: the shared KZ2 check refuses it {r['code']} {r['reasons']}")
        # G8c first-run's U1-U3 still judge what the shared check lets through (an update folder of another region)
        mode("otherregion")
        r = G.run(disc, root, rp, True, True, argv_prefix=pre, **kw)
        check(not r["ok"] and r["code"] == "check_failed" and "1.28 first" in r["reasons"][0],
              f"G8c the shared check passes, first-run's U1-U3 refuse it {r['code']} {r['reasons']}")

        # G9 no RPCS3, or RPCS3 not started: downloaded and checked, the player is told what to do
        r = G.run(disc, root, "", True, True, **kw)
        check(r["code"] == "manual" and "No RPCS3 was found" in r["reasons"][0] and len(r["pkgs"]) == 2, "G9a no RPCS3: download only, said")
        mode("good")
        r = G.run(disc, root, rp, True, False, argv_prefix=pre, **kw)
        check(r["code"] == "manual" and "RPCS3 was not started" in r["reasons"][0] and not calls(), "G9b second question's no: RPCS3 not started")

        # G10 clean: only this title's package files
        keep = os.path.join(G.work_dir(root, US), "rpcs3-output", "rpcs3-install-1.txt")
        os.makedirs(os.path.dirname(keep), exist_ok=True)
        open(keep, "w").write("x")
        open(os.path.join(G.work_dir(root, US), "BCUS98116_01.28.pkg.part"), "wb").write(b"x" * 10)
        freed = G.clean(root, US)
        left = sorted(os.listdir(G.work_dir(root, US)))
        check(freed == len(k128) + len(k129) + 10 and left == ["rpcs3-output"] and os.path.isfile(keep),
              f"G10 clean deletes the packages only ({freed}, {left})")

        # G11 the wizard's command line: offer (no request), run, clean, an unknown disc, an error
        res = os.path.join(tmp, "out.txt")
        srv.reqs.clear()
        FC.UPDATE_PACKAGES[US] = real_table[US]
        rc = G.main(["offer", "--disc", disc, "--root", root, "--rpcs3", rp, "--out", res])
        txt = open(res, encoding="utf-8-sig").read()
        check(rc == 0 and txt.startswith("status=ok") and "line=Killzone 2's update for your disc (BCUS98116, US)" in txt
              and "install=Start your RPCS3 now" in txt and "clean=Delete the downloaded packages" in txt and not srv.reqs,
              f"G11a offer: the lines, no request {txt[:200]}")
        other = make_dump(os.path.join(tmp, "other"), title_id="BLUS30001")
        rc = G.main(["offer", "--disc", other, "--root", root, "--out", res])
        txt = open(res, encoding="utf-8-sig").read()
        check(rc == 1 and "status=none" in txt and "reason=" in txt, "G11b another game's disc: nothing offered")
        FC.UPDATE_PACKAGES[US] = (("1.28", real_table[US][0][1], len(k128)), ("1.29", real_table[US][1][1], len(k129)))
        rc = G.main(["run", "--disc", disc, "--root", root, "--out", res])
        txt = open(res, encoding="utf-8-sig").read()
        check(rc == 1 and "status=fail" in txt and "code=no_consent" in txt, "G11c run without --yes: nothing done")
        orig = G._main
        G._main = lambda argv=None: (_ for _ in ()).throw(RuntimeError("x"))
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                rc = G.main(["run", "--root", root, "--out", res])
        finally:
            G._main = orig
        check(rc == 3 and "status=error" in open(res, encoding="utf-8-sig").read(), "G11d an exception still writes status=error")
        rc = G.main(["clean", "--tid", US, "--root", root, "--out", res])
        check(rc == 0 and "status=ok" in open(res, encoding="utf-8-sig").read(), "G11e clean from the command line")

        # G12 the log: redacted (no folder names, so no Windows user name), written to <install>/logs
        G.write_log(root, ['rpcs3 install: start "C:\\Users\\Example User\\RPCS3\\rpcs3.exe" "--installpkg" '
                           '"C:\\Users\\Example User\\Games\\BCUS98116_01.28.pkg"'])
        lg = open(os.path.join(root, "logs", G.LOG_NAME), encoding="utf-8").read()
        check("Example" not in lg and "Users" not in lg and '"<path>\\rpcs3.exe"' in lg and "BCUS98116_01.28.pkg" in lg,
              f"G12 log redacted by write_log itself {lg[-200:]}")
        red = U.redact("/srv/example/x.pkg and C:/Users/a b/c.txt, https://a0.ww.np.dl.playstation.net/tpl/np/X/X-ver.xml "
                       "\\\\srv\\share\\me\\f.txt")
        check(red == "<path>\\x.pkg and <path>\\c.txt, https://a0.ww.np.dl.playstation.net/tpl/np/X/X-ver.xml <path>\\f.txt",
              f"G12b the shared path rule keeps only last parts (drive, POSIX, UNC), not URLs {red!r}")

        # G13 the console: the default answer is no (nothing contacted); y, y, y installs and cleans
        srv.reqs.clear()
        mode("good")
        G.clean(root, US)
        say = []
        got = FR.update_fetch_offer(root, disc, {"root": rp}, lambda q: "", say.append, [])
        check(got == "" and not srv.reqs and any("b0.ww.np.dl.playstation.net" in x for x in say), "G13a console: Enter = no, nothing contacted")
        real_install = U.install
        U.install = lambda *a, **k: real_install(*a, **dict(k, argv_prefix=pre))
        real_fetch = U.fetch
        U.fetch = lambda *a, **k: real_fetch(*a, **dict(k, **kw))
        try:
            answers = iter(["y", "y", "y"])
            say = []
            got = FR.update_fetch_offer(root, disc, rp, lambda q: next(answers), say.append, notes := [])
        finally:
            U.install, U.fetch = real_install, real_fetch
        check(got == upd and calls() == ["BCUS98116_01.28.pkg", "BCUS98116_01.29.pkg"] and any("Deleted" in x for x in say)
              and not [n for n in os.listdir(G.work_dir(root, US)) if n.endswith(".pkg")], f"G13b console yes: installed, cleaned {say[-4:]}")
        src = open(os.path.join(HERE, "firstrun.py"), encoding="utf-8").read()
        check(src.count("d = download the update from Sony, ") == 2 and src.count("say(FETCH_HINT)") == 2,
              "G13c the check loop and the RPCS3 step both offer d (the console's hint)")

        # G14 the support bundle never lists the downloads or RPCS3's output
        import support as SP
        data = os.path.join(tmp, "data")
        os.makedirs(data, exist_ok=True)
        cand = SP.candidates(root, data)
        check(not any("update-fetch" in p or "rpcs3-output" in p for _n, p in cand), "G14 support bundle: no download files")
    finally:
        srv.stop()
        FC.UPDATE_PACKAGES.clear()
        FC.UPDATE_PACKAGES.update(real_table)
        shutil.rmtree(tmp, ignore_errors=True)


def table_cases():
    """G15: the one package table (firstrun_check.UPDATE_PACKAGES) against GETTING-FILES.md's table, both ways."""
    import firstrun_check as FC
    import public_layout
    page = open(public_layout.public_path(REPO, "docs/GETTING-FILES.md"), encoding="utf-8").read()
    rows = [ln for ln in page.splitlines() if re.match(r"\| [A-Za-z]+ \| (BC[A-Z]{2}\d{5}) \|", ln) and ".pkg" in ln]
    ids = [re.match(r"\| [A-Za-z]+ \| (BC[A-Z]{2}\d{5}) \|", ln).group(1) for ln in rows]
    check(sorted(ids) == sorted(FC.UPDATE_PACKAGES) and len(ids) == len(set(ids)), f"G15a one row per title id {ids}")
    for ln, tid in zip(rows, ids):
        cells = [c.strip() for c in ln.strip("|").split("|")]
        want = FC.UPDATE_PACKAGES.get(tid, ())
        got = []
        for i in (2, 4):
            m = re.fullmatch(r"\[`([^`]+)`\]\((http://b0\.ww\.np\.dl\.playstation\.net/tppkg/np/" + tid +
                             r"/[^)]+/([^/)]+))\)", cells[i])
            size = int(cells[i + 1].replace(" bytes", "").replace(",", "")) if cells[i + 1].endswith(" bytes") else -1
            got.append((m.group(1), m.group(3), size) if m else None)
        check(got == [(n, n, s) for _v, n, s in want], f"G15b {tid}: names, Sony links and sizes equal the table {got}")
    priv = open(public_layout.public_path(REPO, "docs/PRIVACY.md"), encoding="utf-8").read()
    check("a0.ww.np.dl.playstation.net" in priv and "b0.ww.np.dl.playstation.net" in priv and "1.28" in priv,
          "G15c PRIVACY.md names the download and both Sony hosts")
    check("Get the update from Sony" in page, "G15d GETTING-FILES.md describes the download")


def payload_cases():
    """G16: the files ship (payload and the setup's helper folder) and the uninstaller removes the download folder."""
    import assemble_payload as ap
    names = ("update_fetch.py", "update_get.py")
    srcs = {r[0] for r in ap.RULES}
    check(all(f"tools/release/{n}" in srcs for n in names), "G16a every module is in the payload")
    iss = open(os.path.join(REPO, "installer", "kz2.iss"), encoding="utf-8").read()
    check(all(f'kz2-setup\\release\\{n}"; DestDir: "{{tmp}}\\vcheck"' in iss for n in names),
          "G16b the setup unpacks them for the check page")
    check(not any(f"tools/release/{n}" in srcs or f"release\\{n}" in iss for n in GONE),
          "G16a2 an earlier change's sibling glue is neither shipped nor unpacked")
    check("Name: \"{app}\\update-fetch\"; Check: OwnedSub('update-fetch')" in iss, "G16c the uninstaller removes update-fetch")
    code = iss[iss.index("[Code]"):]
    fn = code[code.index("function GetUpdateFromSony"):code.index("procedure RunCheckPage")]
    check(fn.count("MB_DEFBUTTON2") == 3 and "--yes-install" in fn and "UpdateFetchRun('run'" in fn
          and fn.index("UpdateFetchRun('offer'") < fn.index("MB_DEFBUTTON2") < fn.index("UpdateFetchRun('run'")
          and "FetchDeclined := True" in fn, "G16d the setup: the offer first, all three questions (download, RPCS3, delete) default to No, a No is kept")
    up = code[code.index("end else if CurPageID = UpdatePage.ID then"):code.index("end else if CurPageID = CheckPage.ID")]
    check(up.index("if not UpdateOK(UpdatePage.Values[0]) then") < up.index("if not UpdateFromSonyOK then")
          < up.index("The 1.29 update was not found"), "G16e the update page offers it only for an unusable folder")
    chk = code[code.index("procedure RunCheckPage"):code.index("procedure CurPageChanged")]
    check("CHECK slot=update state=missing" in chk and "CHECK slot=update state=wrong" in chk
          and "CheckGetUpd.OnClick := @GetUpdateClick" in code, "G16f the check page's button follows the update slot")
    check("not OnlyFetchDir(D)" in code and "FetchMadeDir := RemoveBackslashUnlessRoot(WizardDirValue)" in code,
          "G16g a folder that holds only this run's download is still a new install folder")


class _Arr:
    """A Pascal dynamic array (0-based) for iss_pascal, which indexes strings 1-based."""

    def __init__(self, items):
        self.items = list(items)

    def __getitem__(self, k):
        return self.items[k + 1]


def pascal_cases():
    """G17: the setup's Pascal itself, run by iss_pascal (not compiled by ISCC here): QArg, OnlyFetchDir and the
    question flow of GetUpdateFromSony with update_get.py's results faked."""
    import iss_pascal
    iss = open(os.path.join(REPO, "installer", "kz2.iss"), encoding="utf-8").read()
    st = {"runs": [], "boxes": [], "answers": [], "results": {}, "log": []}

    def run(cmd, args, caption, limit, ref):
        st["runs"].append((cmd, args))
        ref.set(_Arr(st["results"].get(cmd, [])))
        return cmd in st["results"]

    def box(text, kind, flags):
        st["boxes"].append((text, flags))
        return st["answers"].pop(0) if st["answers"] else 7
    tmp = tempfile.mkdtemp(prefix="kz2-isspas-")

    def host(p):
        return os.path.join(tmp, *[x.replace(":", "") for x in p.replace("/", "\\").split("\\") if x])
    find = {}

    def findfirst(pattern, ref):
        d = host(pattern[:-2])
        if not os.path.isdir(d):
            return False
        find["l"] = [iss_pascal.Record(Name=n, Attributes=0) for n in [".", ".."] + sorted(os.listdir(d))]
        ref.set(find["l"].pop(0))
        return True

    def findnext(ref):
        if not find.get("l"):
            return False
        ref.set(find["l"].pop(0))
        return True
    b = {"UpdateFetchRun": (run, (4,)), "UpdateFetchSource": (lambda: "--disc \"D:\\\\\" --rpcs3 auto", ()),
         "MsgBox": (box, ()), "Log": (st["log"].append, ()), "GetArrayLength": (lambda a: len(a.items), ()),
         "Pos": (lambda a, s: s.find(a) + 1, ()), "Copy": (lambda s, i, n: s[i - 1:i - 1 + n], ()), "Length": (len, ()),
         "WizardDirValue": (lambda: "C:\\Games\\Pyrrhus", ()),
         "RemoveBackslashUnlessRoot": (lambda p: p.rstrip("\\") if len(p.rstrip("\\")) > 2 else p, ()),
         "AddBackslash": (lambda p: p if p.endswith("\\") else p + "\\", ()),
         "CompareText": (lambda a, c: (a.lower() > c.lower()) - (a.lower() < c.lower()), ()),
         "FindFirst": (findfirst, (1,)), "FindNext": (findnext, (0,)), "FindClose": (lambda r: None, (0,))}
    g = {"FetchDeclined": False, "FetchMadeDir": "", "IDYES": 6, "IDNO": 7, "mbConfirmation": 1, "mbError": 2,
         "MB_YESNO": 4, "MB_OK": 0, "MB_DEFBUTTON2": 256, "MaxInt": 2 ** 31 - 1}
    prog = iss_pascal.Program(iss, ["QArg", "FetchKV", "GetUpdateFromSony", "OnlyFetchDir"], b, g)
    check(prog.call("QArg", "D:\\") == '"D:\\\\"' and prog.call("QArg", "C:\\a b") == '"C:\\a b"'
          and prog.call("QArg", "E:\\x\\\\") == '"E:\\x\\\\\\\\"', "G17a QArg doubles trailing backslashes only")
    offer = ["status=ok", "tid=BCUS98116", "rpcs3=R", "line=Killzone 2's update", "line=  What: two",
             "install=Start your RPCS3 now?", "clean=Delete the downloaded packages (105 MB)?"]
    # a No to the offer: nothing run after it, remembered
    st["results"] = {"offer": offer}
    st["answers"] = [7]
    r = prog.call("GetUpdateFromSony")
    check(r == "" and [c for c, _a in st["runs"]] == ["offer"] and prog.glob["fetchdeclined"] is True
          and st["boxes"][0][1] == 4 | 256 and "Killzone 2's update\r\n  What: two" in st["boxes"][0][0],
          f"G17b the offer box defaults to No; a No runs nothing more {st['runs']}")
    st["runs"].clear()
    check(prog.call("GetUpdateFromSony") == "" and not st["runs"], "G17c after a No the offer is not shown again")
    # yes, then No to starting RPCS3: run without --yes-install
    prog.glob["fetchdeclined"] = False
    st.update(runs=[], boxes=[], answers=[6, 7])
    st["results"] = {"offer": offer, "run": ["status=manual", "code=manual", "reason=The packages are downloaded"]}
    r = prog.call("GetUpdateFromSony")
    check(r == "" and st["runs"][1] == ("run", "--disc \"D:\\\\\" --rpcs3 auto --yes") and st["boxes"][1][1] == 4 | 256
          and st["boxes"][-1][0] == "The packages are downloaded" and prog.glob["fetchmadedir"] == "C:\\Games\\Pyrrhus",
          f"G17d yes + no: download only, the reason shown {st['runs']} {st['boxes'][-1]}")
    # yes, yes, then yes to the clean-up: run with --yes-install, clean, the folder returned
    st.update(runs=[], boxes=[], answers=[6, 6, 6])
    st["results"] = {"offer": offer, "run": ["status=ok", "code=ok", "update=R\\dev_hdd0\\game\\BCUS98116"],
                     "clean": ["status=ok"]}
    r = prog.call("GetUpdateFromSony")
    check(r == "R\\dev_hdd0\\game\\BCUS98116" and [c for c, _a in st["runs"]] == ["offer", "run", "clean"]
          and st["runs"][1][1].endswith("--yes --yes-install"), f"G17e yes, yes, clean {st['runs']}")
    # the offer helper says there is nothing to offer: no box at all
    st.update(runs=[], boxes=[], answers=[])
    st["results"] = {"offer": ["status=none", "reason=x"]}
    check(prog.call("GetUpdateFromSony") == "" and not st["boxes"], "G17f nothing to offer: no question")
    # OnlyFetchDir: only the folder this run downloaded into, holding update-fetch alone
    os.makedirs(host("C:\\Games\\Pyrrhus\\update-fetch"))
    check(prog.call("OnlyFetchDir", "C:\\Games\\Pyrrhus") is True, "G17g the download folder alone counts as new")
    open(host("C:\\Games\\Pyrrhus\\other.txt"), "w").close()
    check(prog.call("OnlyFetchDir", "C:\\Games\\Pyrrhus") is False, "G17h any other file: not ours")
    os.remove(host("C:\\Games\\Pyrrhus\\other.txt"))
    check(prog.call("OnlyFetchDir", "C:\\Games\\Else") is False, "G17i another folder than this run's: not ours")
    prog.glob["fetchmadedir"] = ""
    check(prog.call("OnlyFetchDir", "C:\\Games\\Pyrrhus") is False, "G17j no download in this run: not ours")
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    vendored_cases()
    module_only_case()
    glue_cases()
    table_cases()
    payload_cases()
    pascal_cases()
    print("test_update_fetch:", f"FAIL ({len(FAILS)})" if FAILS else "PASS")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
