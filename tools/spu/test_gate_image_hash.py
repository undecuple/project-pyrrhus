#!/usr/bin/env python3
"""Issue #142: native gates only on the image they were made for (tools/spu/lift_spu.py gate_decision). No game data.

A synthetic WWS job module (header, an entry that calls f1, f1 = `il; il; bi $r0`) in a synthetic "EBOOT" and census,
lifted by the real spu_lifter (lift_spu.main, then gen_spu_register.main) with a synthetic gate table
(KZ2_NATIVE_GATES_TSV): a "continue at" gate on f1 (0x4040) hopping to 0x4044, which only the gate's seed makes a
function. Controls:
  (a) the image the table's #image-sha256 line names: the gate line and the 0x4044 seed are there, exit 0, no "off" line;
  (b) one byte changed: no gate line, no 0x4044 function (the seed is dropped too), one "native gates off" line naming
      the job, the expected and found sha256, exit 0; spu_workloads.c marks the slot off for kz2_native_jobs.c;
  (b2) no #image-sha256 line for the image: the same, "no recorded sha256";
  (c) the matching image but the continue function missing (an address no lift makes a function): still the hard error;
  (c2) the matching image but the gate address not a function: still the hard error;
  (d) lifted(): a dispatch stub's head alone is not a lifted function (it needs its function-table row);
  (e) the real re/spu/native_gates.tsv: every image with gate rows has one 64-hex #image-sha256 line, every slot one image.
Needs the patched toolkit (${KZ2_OUT:-work}/ps3recomp-patched, tools/ps3recomp-patched.sh); SKIP without it, except (d)/(e).

    nix develop .#re --command tools/sandbox.sh -- python3 tools/spu/test_gate_image_hash.py
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
PT = os.path.join(ROOT, os.environ.get("KZ2_OUT", "work"), "ps3recomp-patched")
NAME = "job_00000100"
OFF = 0x100


def ri16(op, imm, rt):
    return (op << 23) | ((imm & 0xFFFF) << 7) | rt


def image():
    """A job module at LS 0x4000: header (+0x10 entry 0x30, +0x14 footprint, +0x20 0xC0DEC0DE, +0x28 base 0x4000,
    +0x2C flags 5), entry 0x4030 `brsl $0, 0x4040; stop; nop; nop`, f1 0x4040 `il $3, 1; il $4, 2; bi $0`, padding."""
    hdr = bytearray(0x30)
    for i in range(4):
        struct.pack_into(">I", hdr, 4 * i, (0x21 << 25) | (i << 7) | 3)      # ila $3, i
    body = [ri16(0x066, (0x4040 - 0x4030) >> 2, 0), 0x00000000, 0x40200000, 0x40200000,
            ri16(0x081, 1, 3), ri16(0x081, 2, 4), (0x1A8 << 21) | (0 << 7), 0x40200000]
    code = b"".join(struct.pack(">I", w) for w in body)
    img = bytearray(hdr + code + bytes(0x40))
    struct.pack_into(">4I", img, 0x10, 0x30, len(img), 0, 0x10)
    struct.pack_into(">4I", img, 0x20, 0xC0DEC0DE, 0, 0x4000, 5)
    return bytes(img)


def run(tmp, img, rows, hashes):
    """Write the synthetic EBOOT, census and gate table under tmp; lift + register in a child. -> (rc, output)."""
    eb = os.path.join(tmp, "eboot.bin")
    open(eb, "wb").write(bytes(OFF) + img)
    tsv = os.path.join(tmp, "census.tsv")
    open(tsv, "w").write(f"kind\tfile_offset\tsize\treg_name\njob\t0x{OFF:08x}\t{len(img)}\tTest.Job\n")
    gates = os.path.join(tmp, "gates.tsv")
    with open(gates, "w") as f:
        f.write("# image\taddr\tslot\tjob\tenv\twhat\tcont\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
        for n, h in hashes:
            f.write(f"#image-sha256\t{n}\t{h}\n")
    out = os.path.join(tmp, "out")
    drv = ("import sys; sys.path.insert(0, %r); import kz2ver; kz2ver.EBOOT = %r; kz2ver.TSV = %r\n"
           "import lift_spu, gen_spu_register\n"
           "sys.argv = ['lift_spu.py', '--ps3recomp', %r, '--out', %r, '-j', '2']\n"
           "rc = lift_spu.main()\n"
           "if rc: sys.exit(rc)\n"
           "sys.argv = ['gen_spu_register.py', '--lift', %r]\n"
           "sys.exit(gen_spu_register.main())\n") % (HERE, eb, tsv, PT, out, out)
    env = dict(os.environ, KZ2_NATIVE_GATES_TSV=gates, KZ2_EBOOT_VER="129")
    p = subprocess.run([sys.executable, "-c", drv], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr, out


def src(out):
    p = os.path.join(out, "lift", NAME, "spu_recomp.c")
    return open(p).read() if os.path.exists(p) else ""


def workloads(out):
    p = os.path.join(out, "lift", "spu_workloads.c")
    return open(p).read() if os.path.exists(p) else ""


FAILS = []


def check(what, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + what + ("" if cond else f": {detail[-600:]}"))
    if not cond:
        FAILS.append(what)


def synthetic():
    img = image()
    h = hashlib.sha256(img).hexdigest()
    row = [NAME, "0x4040", "7", "Test.Job", "KZ2_NATIVE_JOB_TEST", "synthetic continue-at gate", "0x4044"]
    f44 = f"SPU_ABI void {NAME}_spu_func_00004044(spu_context* ctx) {{"
    with tempfile.TemporaryDirectory(prefix="kz2-gatehash-") as t:
        rc, log, out = run(t, img, [row], [(NAME, h)])
        s = src(out)
        check("(a) matching image: exit 0", rc == 0, log)
        check("(a) matching image: gate line hops to 0x4044",
              "native gate 7: Test.Job 0x4040" in s and "SPU_HOP(ctx, 0x4044, " in s, log)
        check("(a) matching image: 0x4044 seeded as a function", f44 in s, log)
        check("(a) matching image: no off line", "native gates off" not in log, log)
        check("(a) spu_workloads.c: no slot off", "g_kz2_native_gate_off[128] = { 0 };" in workloads(out), log)
    bad = bytearray(img)
    bad[0x42] ^= 0x04                                     # f1's first `il` immediate (1 -> 9)
    bad = bytes(bad)
    for tag, hashes, why in (("(b)", [(NAME, h)], f"expected sha256 {h[:16]}"),
                             ("(b2)", [], "no recorded sha256 (re/spu/native_gates.tsv)")):
        with tempfile.TemporaryDirectory(prefix="kz2-gatehash-") as t:
            rc, log, out = run(t, bad, [row], hashes)
            s = src(out)
            line = [l for l in log.splitlines() if l.startswith("native gates off for")]
            want = (f"native gates off for {NAME} (Test.Job): {why}, found {hashlib.sha256(bad).hexdigest()[:16]}; this "
                    "image differs from the KZ2 1.29 image its native code was made for, so it runs its translated SPU "
                    "code (correct, slower)")
            check(f"{tag} changed image: exit 0", rc == 0, log)
            check(f"{tag} changed image: exactly the one off line", line == [want], "\n".join(line) or log)
            check(f"{tag} changed image: no gate line", s != "" and "native gate" not in s, log)
            check(f"{tag} changed image: no 0x4044 seed", s != "" and f44 not in s, log)
            check(f"{tag} spu_workloads.c marks slot 7 off", "g_kz2_native_gate_off[128] = { [7] = 1 };" in workloads(out),
                  workloads(out)[-400:])
    for tag, r, msg in (("(c)", row[:6] + ["0x9000"], f"native gate: continue address 0x9000 of {NAME} 0x4040 is no lifted function"),
                        ("(c2)", [NAME, "0x4038"] + row[2:6], f"native gate: no lifted function {NAME} 0x4038")):
        with tempfile.TemporaryDirectory(prefix="kz2-gatehash-") as t:
            rc, log, out = run(t, img, [r], [(NAME, h)])
            check(f"{tag} matching image, missing function: hard error", rc != 0 and msg in log, log)


def unit():
    import lift_spu
    fn = f"{NAME}_spu_func_00004044"
    stub = f"SPU_ABI void {fn}(spu_context* ctx) {{\n    ctx->pc = 0x4044u; g_spu_trampoline_fn = spu_indirect_branch; return;\n}}\n"
    real = stub + f'    {{ 0x00004044u, {fn}, "{fn}" }},\n'
    check("(d) a dispatch stub is no lifted function", not lift_spu.lifted(stub, NAME, 0x4044))
    check("(d) head + table row is a lifted function", lift_spu.lifted(real, NAME, 0x4044))
    tsv = os.path.join(ROOT, "re", "spu", "native_gates.tsv")
    want, jobs = {}, {}
    slots, dup = {}, []
    for l in open(tsv):
        f = l.rstrip("\n").split("\t")
        if f[0] == "#image-sha256":
            dup += [f[1]] if f[1] in want else []
            want[f[1]] = f[2] if len(f) > 2 else ""
        elif not l.startswith("#") and l.strip():
            jobs[f[0]] = 1
            if slots.setdefault(int(f[2]), f[0]) != f[0]:
                dup.append(f"slot {f[2]}")
    miss = sorted(set(jobs) - set(want))
    badh = sorted(n for n, x in want.items() if len(x) != 64 or any(c not in "0123456789abcdef" for c in x))
    check("(e) native_gates.tsv: every gated image has a #image-sha256 line", not miss, str(miss))
    check("(e) native_gates.tsv: hashes are 64 lower-case hex, one per image, every slot one image",
          not badh and not dup, str(badh + dup))
    import re
    odd = sorted(n for n in jobs if not re.fullmatch(r"(job|elf|pm)_[0-9a-f]{8}", n))
    check("(e) native_gates.tsv: gated images are job/elf/pm images (the kinds lift_spu.py hash-checks)", not odd, str(odd))
    check("(e) native_gates.tsv: no hash line without gate rows", not sorted(set(want) - set(jobs)),
          str(sorted(set(want) - set(jobs))))


if __name__ == "__main__":
    unit()
    if os.path.isfile(os.path.join(PT, "tools", "spu_lifter.py")):
        synthetic()
    else:
        print(f"SKIP (a)-(c2): no patched toolkit at {PT} (tools/ps3recomp-patched.sh)")
    print(("FAIL test_gate_image_hash: " + ", ".join(FAILS)) if FAILS else "PASS test_gate_image_hash")
    sys.exit(1 if FAILS else 0)
