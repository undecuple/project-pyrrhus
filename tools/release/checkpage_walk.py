#!/usr/bin/env python3
"""Draft check-page walk. Generate and verify synthetic results on the host.

    python3 -B tools/release/checkpage_walk.py /tmp/kz2-checkpage-walk

The output directory must be new. For the deferred Proton walk, stage this
script as the test installer's install_check.py and point KZ2_CHECKPAGE_RESULT
at one generated .txt file. See the check-page report for the walk steps.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys


def replay(result_file):
    source = Path(os.environ["KZ2_CHECKPAGE_RESULT"])
    target = Path(result_file)
    with source.open(encoding="utf-8") as f:
        status = f.readline().rstrip()
    exit_code = {"status=ok": 0, "status=warn": 1, "status=wrong": 2}[status]
    # Keep RunHelper's result-file handshake, including the final rename.
    part = target.with_name(target.name + ".part")
    shutil.copyfile(source, part)
    part.replace(target)
    return exit_code


def generate(directory):
    import install_check as ic
    from input_check_fixtures import make_dump, make_update, write_elf
    from test_install_check import table

    def disc(parent, **kwargs):
        path = make_dump(parent, **kwargs)
        with (Path(path) / "PS3_GAME" / "USRDIR" / "EBOOT.BIN").open("r+b") as f:
            f.truncate(ic.fc.DISC_EBOOT_BIN_SIZE)
        return path

    directory.mkdir()
    os.chdir(directory)
    results = Path("results")
    results.mkdir()
    dump = disc("us")
    update = make_update("us")
    elf = os.path.join(update, "USRDIR", "EBOOT.elf")
    hashes = table(".", elf)
    other_version = disc("disc-warn", version="01.02")
    wrong_game = disc("disc-wrong", title_id="BLUS12345")
    old = make_update("update-warn", app_ver="01.27")
    eu = make_update("update-wrong", title_id="BCES00081")
    self_bin = os.path.join(update, "USRDIR", "EBOOT.BIN")
    unknown_elf = os.path.join("unknown", "EBOOT.elf")
    write_elf(unknown_elf, os.stat(elf).st_size)
    with open(unknown_elf, "r+b") as f:
        f.seek(64)
        f.write(b"x")

    cpu = ("ok", "the CPU has AVX and FMA3")
    gpu = ("ok", "a Direct3D 12 graphics device (feature level 11_0) is present")
    cpu_warn = ("warn", "the CPU has AVX, but FMA3 cannot be confirmed here; the game checks it when it starts "
                        "and says so if it is missing")
    cpu_wrong = ("wrong", "the CPU has no AVX")
    good = dict(dump=dump, update=update, eboot=elf, root="Install", hashes=hashes, min_psarc=1024,
                system={"cpu": cpu, "gpu": gpu})
    # One changed input per case. These anchors check the rendered wording independently of the formatter.
    baseline = {
        "disc": f"[OK] Disc dump: {dump}: the US disc (BCUS98116), tested.",
        "update": f"[OK] 1.29 update: {update}: the 1.29 update of BCUS98116.",
        "eboot": f"[OK] Decrypted EBOOT: {elf}: known build, Killzone 2 1.29 (BCUS98116, US).",
        "folder": "[OK] Install folder: Install: outside OneDrive, no tests folder, paths stay under 260 characters.",
        "system": "[OK] CPU and graphics: The CPU has AVX and FMA3; "
                  "a Direct3D 12 graphics device (feature level 11_0) is present.",
    }
    missing = os.path.join("missing", "EBOOT.elf")
    cases = [
        ("disc", "warn", dict(dump=other_version), f"[WARN] Disc dump: May still work: {other_version} is"),
        ("disc", "missing", dict(dump=""), "[FIX] Disc dump: No disc dump was given."),
        ("disc", "wrong", dict(dump=wrong_game), f"[FIX] Disc dump: Wrong game: the disc dump at {wrong_game}"),
        ("update", "warn", dict(update=old), f"[WARN] 1.29 update: The update at {old} is 1.27 of BCUS98116."),
        ("update", "missing", dict(update=""), "[FIX] 1.29 update: No update folder was given."),
        ("update", "wrong", dict(update=eu), f"[FIX] 1.29 update: The update at {eu} is 1.29 of BCES00081."),
        ("eboot", "warn", dict(eboot=unknown_elf),
         f"[WARN] Decrypted EBOOT: Unknown build, may still work: EBOOT.elf at {unknown_elf}"),
        ("eboot", "missing", dict(eboot=missing), f"[FIX] Decrypted EBOOT: No EBOOT.elf at {missing}."),
        ("eboot", "wrong", dict(eboot=self_bin),
         f"[FIX] Decrypted EBOOT: EBOOT.BIN at {self_bin} is still encrypted (SELF)."),
        ("folder", "warn", dict(root="Instáll"), "[WARN] Install folder: May still work: Instáll:"),
        ("folder", "missing", dict(root=""), "[FIX] Install folder: No install folder was given."),
        ("folder", "wrong", dict(root="Install["), "[FIX] Install folder: The install folder Install[:"),
        ("system", "warn", dict(system={"cpu": cpu_warn, "gpu": gpu}),
         "[WARN] CPU and graphics: May still work: The CPU has AVX, but FMA3 cannot be confirmed here"),
        ("system", "wrong", dict(system={"cpu": cpu_wrong, "gpu": gpu}),
         "[FIX] CPU and graphics: The CPU has no AVX;"),
    ]
    footers = {
        "ok": "Everything is ready: the build can start.",
        "warn": "Nothing here stops the build, but the items marked WARN may still work, or may not. "
                "The build starts only if you choose to continue past them.",
        "wrong": "Fix the items marked FIX, then check again. The build does not start until they are fixed.",
    }

    def check_case(name, changes, expected, status):
        slots = ic.run(**(good | changes))
        result = results / (name + ".txt")
        ic.write_result(str(result), slots)
        lines = result.read_text(encoding="utf-8").splitlines()
        if lines[0] != f"status={status}" or lines[6] != f"CHECK-RESULT state={status}":
            raise SystemExit(f"{name}: expected overall state {status}, got {lines[:7]}")
        if lines[-1] != "LINE " + footers[status]:
            raise SystemExit(f"{name}: unexpected footer {lines[-1]!r}")
        for i, (slot, (state, screen)) in enumerate(expected.items()):
            wire, memo = lines[1 + i], lines[9 + i]
            if not wire.startswith(f'CHECK slot={slot} state={state} reason="') or not memo.startswith("LINE " + screen):
                raise SystemExit(f"{name}: expected {slot}/{state} and {screen!r}, got {wire!r} and {memo!r}")
        print(f"{name}: {status}")

    all_ok = {slot: ("ok", line) for slot, line in baseline.items()}
    check_case("all-ok", {}, all_ok, "ok")
    for slot, state, changes, screen in cases:
        status = "warn" if state == "warn" else "wrong"
        check_case(f"{slot}-{state}", changes, all_ok | {slot: (state, screen)}, status)
    check_case("warn-and-fix", {"eboot": missing, "root": "Instáll"},
               all_ok | {"eboot": ("missing", f"[FIX] Decrypted EBOOT: No EBOOT.elf at {missing}."),
                         "folder": ("warn", "[WARN] Install folder: May still work: Instáll:")}, "wrong")


def main():
    if "--result-file" in sys.argv:
        return replay(sys.argv[sys.argv.index("--result-file") + 1])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new scratch directory for synthetic fixtures and result files")
    generate(parser.parse_args().directory.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
