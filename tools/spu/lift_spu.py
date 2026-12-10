#!/usr/bin/env python3
"""Lift Killzone 2's SPU programs with ps3recomp's spu_lifter: the WWS job-manager policy module, the WWS job modules
and the SPU ELFs. From Project Helghast tools/spu/lift_spu.py (kz3ver -> kz2ver; inputs from the re-data census).

    lift_spu.py --ps3recomp work/spu/ps3recomp-patched --out work/spu/spu [-j N] [--only NAME,...]
                [--kinds pm,job,elf[,plugin]]

Run it through tools/spu/lift_spu.sh (sandboxed, patched ps3recomp copy). Input (read-only): the EBOOT of
KZ2_EBOOT_VER (129 default: work/bin/EBOOT-129.elf; 101: the disc EBOOT) and re/wws_jobs_v<VER>.tsv (
23 ELFs, 36 job modules, 1 PM, by file offset). Every image is carved from the EBOOT.

Job modules are raw local-store images, not ELF. Header (KZ3's notes, the same in KZ2: 36/36 have 0xC0DEC0DE at +0x20):
  +0x00 four `ila` (a 16-byte signature)   +0x10 entry offset   +0x14 LS footprint (code+data+bss)
  +0x18, +0x1C two more sizes              +0x20 0xC0DEC0DE     +0x24 ?   +0x28 LS base (0x4000 or 0)
  +0x2C flags (5 / 0x80000005)             +0x30 first instruction
KZ2's census offsets are the true module starts (no -0xC as KZ3's jobmods.py). The initialised image is
min(footprint, distance to the next image of any kind): Anim.Skinning's footprint runs over the policy module (1.29 0xD90C00 +
0xCA00 > PM 0xD92C80). Each module is wrapped as a one-segment SPU ELF at its LS base (0x4000 when the header says 0)
with entry base+entry_off and lifted with --auto-functions plus the extra seeds of ps3recomp's lift_jobmods.py.

The six Amadeus audio plugin modules are job-module images too, but Snd.Amadeus streams the one it needs to LS 0x8400
and runs it there, never from the job code buffer. Only when asked (--kinds with "plugin", or KZ2_LIFT_PLUGINS=1 for
the default kinds, e.g. in the release first run), each is lifted a second time wrapped at that address (kind
"plugin", plg_<file offset>, PLUGIN_BASE below); gen_spu_register.py registers those lifts as verified regions, used
with KZ2_AMADEUS_PLUGINS=1 at run time. Without them the build is the same as before. A plugin lift that fails, or
whose code end cannot be found, is left out with a warning (its spu_recomp.c renamed to spu_recomp.c.failed so the
port build skips it); the other images are not affected.

Output: <out>/lift/<name>/spu_recomp.{c,h} + lift.log, <out>/spu_lift.json, <out>/eboot_ver.

Native gates (re/spu/native_gates.tsv) go only into an image whose bytes hash to its `#image-sha256` line there (issue
#142): another image (an EBOOT that differs from 1.29 there) gets none of its gates or continue seeds, runs its
translated code and prints one "native gates off for ..." line; exit status unchanged. On a matching image a missing
gate or continue function is still an error.
"""
import argparse, hashlib, json, os, struct, sys, io, contextlib, traceback
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kz2ver  # noqa: E402

# Images without section headers whose code/rodata boundary was found by hand (name -> LS address).
CODE_END = {}
# SPURS policy module: raw LS image the SPURS kernel loads at LS 0xA00 and enters at 0xA00 (cellSpursModuleEntry).
# 0xA2C is its interrupt handler (the entry stores `bra 0xA2C` at LS 0; nothing branches there).
PM_BASE = 0xA00
AMADEUS_PLUGIN_LSA = 0x8400   # where the Amadeus job loads its plugin modules (see job_modules)
PM_SEEDS = [0xA2C]
# Amadeus audio plugin modules: Snd.Amadeus (job_00e22100 in 1.29, code at LS 0x4000-0x78D0) GETs a plugin to
# LS 0x8400 and calls into it there. Seen with SPU_DUMP_OVL=<dir>,0x8400 at a Corinth River checkpoint of 1.29:
# EA 0x00E4BB00, 0x00E30F00 and 0x00E2FF00.
# ASSUMPTION: the other three plugins load at 0x8400 too. A plugin that loads anywhere else keeps running as before
# (interpreted): a verified region only matches a GET to the address it was lifted for.
PLUGIN_BASE = 0x8400
PLUGIN_MARK = "Amadeus audio plugin module"   # reg_name of the plugin rows in re/wws_jobs_v<VER>.tsv
# Function starts the SPU interpreter was entered at in play (SPU_INTERP_HIST=1) that the seed scans below do not
# find, by the census fp_span of the plugin (the same in 1.01 and 1.29). LS addresses with the plugin at PLUGIN_BASE.
PLUGIN_SEEDS = {"0x56918C1DEB0C0805": [0xA7B4, 0xAC14, 0xAC94, 0xAE10, 0xBAE8, 0xC12C, 0xC22C, 0xC37C, 0xC400,
                                       0xC888, 0xCA68]}


def keep_seeds(name, seeds, lo, hi, ce, dropped):
    """Seeds inside [lo, ce or hi); the rest are recorded in `dropped` (name -> [hex])."""
    end = ce or hi
    ok = [s for s in seeds if lo <= s < end and not s & 3]
    bad = [hex(s) for s in seeds if s not in ok]
    if bad:
        dropped[name] = bad
    return ok


def census():
    d = open(kz2ver.EBOOT, "rb").read()
    return d, kz2ver.rows()


def audio_elfs(rows):
    """File offsets of ELFs that wrap a job module (the Snd payloads: job start within 0x200 after the ELF)."""
    elfs = [r["file_offset"] for r in rows if r["kind"] == "elf"]
    return {e for e in elfs for r in rows if r["kind"] == "job" and 0 < r["file_offset"] - e < 0x200}


def job_modules(d, rows):
    """Carve the job modules. Returns [(name, raw_bytes, base, entry_off, meta)]."""
    starts = sorted(r["file_offset"] for r in rows)
    aud = audio_elfs(rows)
    out = []
    for r in rows:
        if r["kind"] != "job":
            continue
        s = r["file_offset"]
        assert d[s + 0x20:s + 0x24] == b"\xc0\xde\xc0\xde", hex(s)
        ent, foot, w3, w4 = struct.unpack(">4I", d[s + 0x10:s + 0x20])
        w9, base, flags = struct.unpack(">3I", d[s + 0x24:s + 0x30])
        nxt = min([x for x in starts if x > s] or [s + foot])
        n = min(foot, nxt - s)
        raw = d[s:s + n]
        inside = any(0 < s - e < 0x200 for e in aud)
        meta = dict(file_offset=s, entry_off=ent, footprint=foot, w3=w3, w4=w4, w9=w9, hdr_base=base,
                    flags=flags, inside_elf=inside, reg_name=r.get("reg_name", ""), fp_span=r.get("fp_span", ""))
        # The Amadeus audio plugin modules (header base 0, flags bit 31) are loaded by the Amadeus job at LS 0x8400,
        # not 0x4000: every [spu-ovl-map] line for them in first-mission runs (images 229, 230, 235, wid 6
        # jm_amadeus) says "-> LS 0x08400". Lifted at 0x4000 their code was never used and Amadeus ran them in the SPU
        # interpreter, 25-30 M steps/s and 13 % of all process samples on an Apple M4 Pro. Lifted where they run, the
        # runtime's resident-code check (memcmp of the lifted bytes at the load address) still decides per load.
        # Opt-in (KZ2_SPU_AMADEUS_PLUGINS=1, set by tools/lift-kz2-macos.py) until the x86 lift is checked with it.
        if not base and flags & 0x80000000 and os.environ.get("KZ2_SPU_AMADEUS_PLUGINS") == "1":
            ls = AMADEUS_PLUGIN_LSA
        else:
            ls = base or 0x4000
        out.append((r["name"], raw, ls, ent, meta))
    return out


def policy_modules(d, rows):
    """Carve the SPURS policy module(s). Returns [(name, raw_bytes, seeds)]."""
    return [(r["name"], d[r["file_offset"]:r["file_offset"] + r["size"]], PM_SEEDS) for r in rows if r["kind"] == "pm"]


def elf_code_end(elf):
    """End of code for SDK-built ELFs: the start of .rodata when it lies inside the executable segment."""
    from find_spu_functions import parse_elf
    p = parse_elf(elf)
    for sh in p["shs"]:
        if sh["name"] == ".rodata" and sh["addr"]:
            return sh["addr"]
    return 0


# SPU branch opcodes (9-bit, ISA "Branch Instructions"): relative ones add I16<<2 to the pc, absolute ones are I16<<2.
REL_BRANCH = {0x066, 0x064, 0x042, 0x040, 0x046, 0x044}  # brsl br brnz brz brhnz brhz
ABS_BRANCH = {0x062, 0x060}                            # brasl bra


def exec_segments(elf):
    """Executable PT_LOAD segments of an SPU ELF: [(file_off, vaddr, filesz)] in program-header order."""
    phoff, = struct.unpack(">I", elf[0x1C:0x20])
    n, = struct.unpack(">H", elf[0x2C:0x2E])
    out = []
    for i in range(n):
        t, o, v, _pa, fs, _ms, fl, _al = struct.unpack(">8I", elf[phoff + 32 * i:phoff + 32 * i + 32])
        if t == 1 and fl & 1:
            out.append((o, v, fs))
    return out


def cross_segment_targets(elf, segs, k):
    """Branch targets in exec segment k reached from the other exec segments (function entries the lift of
    segment k alone cannot see). Example: elf_00fd7280 `brsl` at 0x2324C into .text_init 0x3CC08."""
    _o, v, fs = segs[k]
    tg = set()
    for j, (so, sv, sf) in enumerate(segs):
        if j == k:
            continue
        for a in range(0, sf - 3, 4):
            w, = struct.unpack(">I", elf[so + a:so + a + 4])
            op9, i16 = w >> 23, (w >> 7) & 0xFFFF
            i16 -= 0x10000 if i16 & 0x8000 else 0
            if op9 in REL_BRANCH:
                t = (sv + a + (i16 << 2)) & 0x3FFFF
            elif op9 in ABS_BRANCH:
                t = (i16 << 2) & 0x3FFFF
            else:
                continue
            if v <= t < v + fs:
                tg.add(t)
    return sorted(tg)


def _after_return(elf, so, sv, t):
    """True when LS address t (in the segment at file offset so / vaddr sv) follows `bi`/`br`/`bra`, optionally
    padded by one `nop`/`lnop`: where a function that nothing branches to directly starts."""
    def word(a):
        return struct.unpack(">I", elf[so + a - sv:so + a - sv + 4])[0] if a - sv >= 0 else 0
    # Skip alignment padding: `nop`/`lnop`, and zero words, up to 32 of them. job_011e1180's 0xCA80,
    # called through a pointer from 0x86D4 about a thousand times a second in the level, follows 16 zero bytes.
    a = t - 4
    p = word(a)
    n = 0
    while (p >> 21 in (0x001, 0x201) or p == 0) and a - 4 >= sv and n < 32:
        a -= 4
        p = word(a)
        n += 1
    return p >> 21 == 0x1A8 or p >> 23 in (0x064, 0x060)  # bi / br / bra


def pointer_targets(elf, segs, k, end=0):
    """Function entries in exec segment k whose address some exec segment builds with `ila` (function pointers:
    the .text_init segments fill vtables with main-segment entries, and the main segment builds pointers to the
    .text_init fill functions, e.g. elf_00f89300 0x3158 `ila $r9,0x3C188`). Only addresses below the code end that
    follow a return/branch count, so `ila` of .rodata strings and of mid-function labels is not seeded."""
    so, v, fs = segs[k]
    end = end or v + fs
    tg = set()
    for (o, _sv, sf) in segs:
        for a in range(0, sf - 3, 4):
            w, = struct.unpack(">I", elf[o + a:o + a + 4])
            if w >> 25 != 0x21:  # ila
                continue
            t = (w >> 7) & 0x3FFFF
            if v + 4 <= t < end and not t & 3 and _after_return(elf, so, v, t):
                tg.add(t)
    return sorted(tg)


def load_segments(elf):
    """All PT_LOAD segments of an SPU ELF (code and data): [(file_off, vaddr, filesz)]."""
    phoff, = struct.unpack(">I", elf[0x1C:0x20])
    n, = struct.unpack(">H", elf[0x2C:0x2E])
    out = []
    for i in range(n):
        t, o, v, _pa, fs, _ms, _fl, _al = struct.unpack(">8I", elf[phoff + 32 * i:phoff + 32 * i + 32])
        if t == 1 and fs:
            out.append((o, v, fs))
    return out


def table_targets(blobs, code, end):
    """Function entries reached only through a pointer TABLE in data: a 4-aligned 32-bit word anywhere
    in the image whose value is a code address below `end` that follows a return/branch (`_after_return`).
    Example: job_011f4800 (WWS overlay image 260) keeps 0x14E88 at LS 0x1FA58; nothing branches to 0x14E88 or
    builds it with `ila`, so the lift had no function there and every call through the table ran interpreted.
    blobs: [(bytes, vaddr)] to scan; code: (bytes, vaddr) of the segment the targets must lie in."""
    cb, cv = code
    tg = set()
    for (b, bv) in blobs:
        for a in range(0, len(b) - 3, 4):
            t, = struct.unpack(">I", b[a:a + 4])
            if cv + 4 <= t < end and not t & 3 and _after_return(cb, 0, cv, t):
                tg.add(t)
    return sorted(tg)


def ila_targets(code, end):
    """`ila` immediates in a raw module that land on a function start (same filter as pointer_targets)."""
    cb, cv = code
    tg = set()
    for a in range(0, len(cb) - 3, 4):
        w, = struct.unpack(">I", cb[a:a + 4])
        if w >> 25 == 0x21:
            t = (w >> 7) & 0x3FFFF
            if cv + 4 <= t < end and not t & 3 and _after_return(cb, 0, cv, t):
                tg.add(t)
    return sorted(tg)


TERMINATORS = {"br", "bra", "bi", "iret", "stop", "stopd"}


def reachable(insns, lifter, starts):
    """Addresses reachable from the function starts by fall-through and direct branches.

    A `.word` that is reachable sits in the straight-line path of something the lifter treats as code
    (a real gap, or a bogus function start); an unreachable one follows a terminator and is data."""
    by = {i.addr: i for i in insns}
    seen, work = set(), [s for s in starts if s in by]
    while work:
        a = work.pop()
        while a in by and a not in seen:
            seen.add(a)
            i = by[a]
            t = lifter._branch_target(i)
            if t is not None and t not in seen:
                work.append(t)
            if i.mnemonic in TERMINATORS or i.mnemonic == ".word":
                break
            a += 4
    return seen


def data_refs(insns):
    """LS addresses the code loads from or builds as pointers: lqa/lqr/stqa/stqr targets and `ila` values."""
    refs = set()
    for i in insns:
        if i.mnemonic in ("lqa", "lqr", "stqa", "stqr", "ila"):
            tok = i.operands.split(",")[-1].strip()
            if tok.startswith("0x"):
                refs.add(int(tok, 16) & ~0xF)
    return sorted(refs)


def debase_includes(sub):
    """Rewrite the lifter's `#include "../../runtime/spu/X.h"` to `#include "X.h"` (resolved with
    -I<ps3recomp>/runtime/spu), so the lifted tree builds from any directory (same as ps3recomp's
    build_spu_workloads.py)."""
    import re
    for fn in ("spu_recomp.c", "spu_recomp.h"):
        p = os.path.join(sub, fn)
        if os.path.exists(p):
            t = open(p).read()
            n = re.sub(r'#include\s+"(?:\.\./)+runtime/spu/([A-Za-z0-9_]+\.h)"', r'#include "\1"', t)
            if n != t:
                open(p, "w").write(n)


def gate_table():
    """Issue #117 (KZ3 #65): the native gate table's path; a missing table stops the lift. Both readers below used to
    skip it silently, so the 0.1.13 installer (which did not ship it) lifted every image with no gate and no native SPU
    kernel ran."""
    # KZ2_NATIVE_GATES_TSV replaces the table for tests only (tools/spu/test_gate_image_hash.py)
    tsv = os.environ.get("KZ2_NATIVE_GATES_TSV") or os.path.join(ROOT, "re", "spu", "native_gates.tsv")
    if not os.path.isfile(tsv):
        raise SystemExit(f"native gate table missing: {tsv}")
    return tsv


def image_sha256(b):
    """SHA-256 (hex) of the bytes an image is lifted from (a job module's carved local-store image, an ELF, the PM)."""
    return hashlib.sha256(b).hexdigest()


def gate_images():
    """Issue #142: the image each native gate was made for. re/spu/native_gates.tsv carries one comment line per image
    with gate rows, `#image-sha256<TAB><image><TAB><sha256 of its carved bytes>`; every other reader of the table skips
    `#` lines. -> ({image: sha256}, {image: job name of its first gate row})."""
    want, jobs = {}, {}
    for line in open(gate_table()):
        f = line.rstrip("\n").split("\t")
        if f[0] == "#image-sha256" and len(f) >= 3:
            want[f[1].strip()] = f[2].strip().lower()
        elif not line.startswith("#") and len(f) >= 4 and line.strip():
            jobs.setdefault(f[0], f[3])
    return want, jobs


def gate_decision(name, raw, want, jobs):
    """Issue #142: may this image take its native gates? -> (on, line). An image with gate rows takes them only when
    its bytes are the ones the native code was made for (KZ2 1.29, the sha256 recorded per image); otherwise none of
    its gates and none of its "continue at" seeds are used and the image runs its translated code (correct, slower).
    `line` is the one line printed for a skipped image (None otherwise). Never an error: an EBOOT that differs from
    the 1.29 one (another dump, a patched file) still builds. An image without gate rows: (True, None), nothing to do."""
    if name not in jobs:
        return True, None
    have = image_sha256(raw)
    exp = want.get(name)
    if exp == have:
        return True, None
    why = f"expected sha256 {exp[:16]}" if exp else "no recorded sha256 (re/spu/native_gates.tsv)"
    return False, (f"native gates off for {name} ({jobs[name]}): {why}, found {have[:16]}; this image differs from the "
                   f"KZ2 1.29 image its native code was made for, so it runs its translated SPU code (correct, slower)")


def gate_slots(name):
    """The gate slots (column 3) of this image's rows in the gate table."""
    out = []
    for line in open(gate_table()):
        f = line.rstrip("\n").split("\t")
        if not line.startswith("#") and len(f) >= 3 and f[0] == name:
            out.append(int(f[2]))
    return sorted(set(out))


def gate_cont_seeds(name):
    """An earlier change: the "continue at" addresses of this image's rows in re/spu/native_gates.tsv (column 7) as function
    seeds, so a native block may end where the lifted code has no branch target (VertexJob 0x6918 -> 0x6C1C): the
    lifter splits a function there and the gate line can hop to it."""
    tsv = gate_table()
    out = []
    for line in open(tsv):
        f = line.rstrip("\n").split("\t")
        if line.startswith("#") or len(f) < 7 or f[0] != name or f[6].strip() in ("", "pc"):
            continue
        out.append(int(f[6].strip(), 16))
    return out


def lifted(src, name, addr):
    """True when spu_recomp.c defines `addr` as a lifted function: its head AND its row in the function table. A
    cross-function dispatch stub has the same head but no table row (it only hands the pc to spu_indirect_branch),
    so a gate put in one would never run its native code."""
    fn = f"{name}_spu_func_{addr:08X}"
    return f"SPU_ABI void {fn}(spu_context* ctx) {{\n" in src and f"{{ 0x{addr:08X}u, {fn}, " in src


def native_gates(sub, name):
    """Insert the native gates of re/spu/native_gates.tsv into this image's lifted functions. The gate
    is the first statement of the function: `if (g_kz2_native_gate[slot] && g_kz2_native_gate[slot](ctx))
    SPU_RET(ctx);` (a native implementation that ran the whole subroutine returns 1). An earlier change: a row with a 7th column
    (a hex LS address) is a "continue at" gate for code that is no subroutine: on 1 the gate hops to that address's
    lifted function (`SPU_HOP`, as the lifted code's own branch there would) instead of returning. An earlier change: column 7
    "pc" is a computed continuation (the native code sets ctx->pc; the gate line is `SPU_IB_HOP(ctx, ctx->pc)`, as the
    lifted code's own `bi` would hop). Returns the gates inserted."""
    import re
    tsv = gate_table()
    rows = []
    for line in open(tsv):
        if line.startswith("#") or not line.strip():
            continue
        f = line.rstrip("\n").split("\t")
        if f[0] == name:
            c7 = f[6].strip() if len(f) > 6 else ""
            cont = -1 if c7 == "pc" else int(c7, 16) if c7 else 0
            rows.append((int(f[1], 16), int(f[2]), f[3], cont))
    p = os.path.join(sub, "spu_recomp.c")
    if not rows or not os.path.exists(p):
        return 0
    t = open(p).read()
    n = 0
    for addr, slot, job, cont in rows:
        head = f"SPU_ABI void {name}_spu_func_{addr:08X}(spu_context* ctx) {{\n"
        if not lifted(t, name, addr):
            raise SystemExit(f"native gate: no lifted function {name} 0x{addr:X}")
        then = "SPU_RET(ctx);"
        if cont == -1:   # a computed continuation, the native code leaves ctx->pc at the target
            then = "SPU_IB_HOP(ctx, ctx->pc);"
        elif cont:
            fn = f"{name}_spu_func_{cont:08X}"
            if not lifted(t, name, cont):
                raise SystemExit(f"native gate: continue address 0x{cont:X} of {name} 0x{addr:X} is no lifted function")
            then = f"SPU_HOP(ctx, 0x{cont:X}, {fn});"
        gate = (f"    if (__builtin_expect(g_kz2_native_gate[{slot}] != 0, 0) && g_kz2_native_gate[{slot}](ctx)) "
                f"{then}   /* native gate {slot}: {job} 0x{addr:X} (re/spu/native_gates.tsv) */\n")
        t = t.replace(head, head + gate, 1)
        n += 1
    decl = "extern int (*g_kz2_native_gate[])(spu_context*);   /* native gates: re/spu/native_gates.tsv */\n"
    t = re.sub(r'(#include "spu_helpers.h"\n)', lambda m: m.group(1) + decl, t, count=1)
    open(p, "w").write(t)
    return n


def plugin_code_end(res):
    """The code end of a plugin lift: the start of the first lifted function that decodes to data (.word), when every
    function after it does too or none follows. The plugin images have no section headers, and the seed scans
    (table_targets, ila_targets) can find a "function" in the data after the code (plg_00e3bb00: one at 0x1B018, 10 KB
    past the last real function, 17 of its 67 words undecodable). 0 = none found (nothing to cut)."""
    words = res.get("words") or []
    bad = sorted({w[2] for w in words})
    if not bad:
        return 0
    starts = sorted(s for s, _ in res.get("bounds") or [])
    first = bad[0]
    after = [s for s in starts if s > first]
    return first if all(s in bad for s in after) else 0


def lift_one(job):
    """Run spu_lifter.main() in-process for one image and collect what it lifted."""
    name, kind, elf_path, argv_extra, meta, pt, outdir = job
    sys.path.insert(0, os.path.join(pt, "tools"))
    import spu_lifter
    hist, words, inst = {}, [], {}
    orig_lift, orig_init = spu_lifter.SPULifter.lift_function, spu_lifter.SPULifter.__init__

    def init(self, *a, **k):
        orig_init(self, *a, **k)
        inst["l"] = self

    def lift(self, insns, start, end):
        if "reach" not in inst:
            inst["reach"] = reachable(insns, self, starts_of[0])
            inst["refs"] = data_refs(insns)
        for i in insns:
            if start <= i.addr < end:
                hist[i.mnemonic] = hist.get(i.mnemonic, 0) + 1
                if i.mnemonic == ".word":
                    words.append((i.addr, i.raw, start, i.addr in inst["reach"],
                                  any(r <= i.addr < r + 0x200 for r in inst["refs"])))
        return orig_lift(self, insns, start, end)

    starts_of = [None]
    orig_cbr = spu_lifter.compute_bi_r0_jumps

    def cbr(insns, bounds):  # called once by main() with the final function bounds
        starts_of[0] = sorted(s for s, _ in bounds)
        inst["bounds"] = sorted([s, e] for s, e in bounds)
        return orig_cbr(insns, bounds)

    spu_lifter.compute_bi_r0_jumps = cbr
    spu_lifter.SPULifter.lift_function, spu_lifter.SPULifter.__init__ = lift, init
    sub = os.path.join(outdir, "lift", name)
    os.makedirs(sub, exist_ok=True)
    sys.argv = ["spu_lifter.py", "--auto-functions", elf_path, "--symbol-prefix", f"{name}_", "-o", sub] + argv_extra
    buf = io.StringIO()
    ok = True
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            spu_lifter.main()
    except BaseException:
        ok = False
        buf.write(traceback.format_exc())
    debase_includes(sub)
    if not ok and kind == "plugin":   # left out of the build (gen_spu_register.py skips the row with a warning)
        src = os.path.join(sub, "spu_recomp.c")
        if os.path.exists(src):
            os.replace(src, src + ".failed")
    if ok and meta.get("gates_off"):
        buf.write(f"native gates: none ({meta['gates_off']})\n")   # issue #142: not the 1.29 image
    elif ok:
        gates = native_gates(sub, name)
        if gates:
            buf.write(f"native gates: {gates}\n")
    open(os.path.join(sub, "lift.log"), "w").write(" ".join(sys.argv[1:]) + "\n" + buf.getvalue())
    l = inst.get("l")
    res = dict(name=name, kind=kind, ok=ok, argv=argv_extra, **meta)
    if kind == "plugin":   # the lifted functions' byte ranges: what gen_spu_register.py has the runtime verify
        res["bounds"] = inst.get("bounds", [])
    if l is not None:
        res.update(functions=len(l.functions), unsupported=dict(l.unsupported),
                   insns=sum(hist.values()), hist=hist,
                   words=[list(w) for w in words])
    for line in buf.getvalue().splitlines():
        if line.startswith("Text segment:"):
            res["text"] = line
        if line.startswith("Function coverage:"):
            res["coverage"] = line
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ps3recomp", required=True, help="patched ps3recomp copy (tools/ inside)")
    ap.add_argument("--out", required=True)
    ap.add_argument("-j", type=int, default=os.cpu_count())
    ap.add_argument("--only", default="", help="comma list of image names")
    # KZ2_LIFT_PLUGINS=1 adds "plugin" to the default kinds (the Amadeus plugin lifts behind KZ2_AMADEUS_PLUGINS=1;
    # off by default: without it no player's first run lifts or builds them).
    dk = "pm,job,elf" + (",plugin" if os.environ.get("KZ2_LIFT_PLUGINS") == "1" else "")
    ap.add_argument("--kinds", default=dk,
                    help="comma list of image kinds to lift (pm, job, elf; plugin only when asked)")
    ap.add_argument("--no-code-end", action="store_true", help="ELF: do not stop at .rodata (audit baseline)")
    a = ap.parse_args()
    pt = os.path.abspath(a.ps3recomp)
    out = os.path.abspath(a.out)
    sys.path.insert(0, os.path.join(pt, "tools"))
    from wrap_spu_elf import wrap
    from lift_jobmods import manual_link_targets, switch_table_targets

    # Extra entries seen in the SPU interpreter at run time (re/spu_entry_seeds_v<VER>.tsv: name, lsa, evidence),
    # in place of KZ3's RPCS3 coverage seeds (re/data/spu_coverage_seeds.tsv). Opt-in (KZ2_SPU_ENTRY_SEEDS=1, set by
    # tools/lift-kz2-macos.py) until the x86 lift is checked with them: they add lifted functions on every host.
    cov = {}
    seeds_tsv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "re", f"spu_entry_seeds_v{kz2ver.VER}.tsv")
    if os.environ.get("KZ2_SPU_ENTRY_SEEDS") == "1" and os.path.exists(seeds_tsv):
        for line in open(seeds_tsv):
            if not line.strip() or line.startswith("#"):
                continue
            f = line.rstrip("\n").split("\t")
            cov.setdefault(f[0], []).append(int(f[1], 16))
    kinds = set(a.kinds.split(","))
    d, rows = census()
    want, gjobs = gate_images()   # issue #142: each image's gates only on the bytes they were made for

    def gates_for(name, b, meta):
        """Record the image's sha256 and, when it is not the image its gates were made for, switch them off."""
        on, line = gate_decision(name, b, want, gjobs)
        meta["sha256"] = image_sha256(b)
        if not on:
            meta["gates_off"] = line
            meta["gates_off_slots"] = gate_slots(name)
        return on
    AUDIO_ELFS = audio_elfs(rows)
    dropped = {}
    jobs = []
    tmp = os.path.join(out, "elf_in")
    os.makedirs(tmp, exist_ok=True)
    for r in rows:
        if r["kind"] != "elf":
            continue
        off = r["file_offset"]
        elf = d[off:off + r["size"]]
        p = os.path.join(tmp, f"spu_{off:08x}.elf")
        open(p, "wb").write(elf)
        extra = []
        ce = 0 if a.no_code_end else (elf_code_end(elf) or CODE_END.get(f"elf_{off:08x}", 0))
        if ce:
            extra += ["--code-end", hex(ce)]
        meta = dict(file_offset=off, size=len(elf), code_end=ce, wraps_jobmod=off in AUDIO_ELFS)
        gates_for(f"elf_{off:08x}", elf, meta)
        # The extra segments call back into the main one (elf_00f89300 .text_init 0x3C264 `brsl` -> 0x154A8, a
        # function nothing in the main segment calls directly): seed those entries too.
        segs = exec_segments(elf)
        back = cross_segment_targets(elf, segs, 0) if len(segs) > 1 else []
        back = sorted(set(back) | set(pointer_targets(elf, segs, 0, ce)))
        if segs and f"elf_{off:08x}" in cov:
            _o, v0, f0 = segs[0]
            back = sorted(set(back) | set(keep_seeds(f"elf_{off:08x}", cov[f"elf_{off:08x}"], v0, v0 + f0, ce, dropped)))
        if segs:
            so0, sv0, sf0 = segs[0]
            blobs = [(elf[o:o + f], v) for (o, v, f) in load_segments(elf)]
            back = sorted(set(back) | set(table_targets(blobs, (elf[so0:so0 + sf0], sv0), ce or sv0 + sf0)))
        if back:
            extra += ["--extra-funcs", ",".join(hex(x) for x in back)]
            meta["seeds"] = [hex(x) for x in back]
        jobs.append((f"elf_{off:08x}", "elf", p, extra, meta, pt, out))
        # ps3recomp's find_spu_functions.pick_text lifts only the FIRST executable PT_LOAD. The four Tt* images
        # carry a second one (.text_init past .bss, e.g. elf_00fd7280 0x3CA00..0x3CCE0) that the main segment
        # calls; lift each extra segment on its own and register it under the parent's image id
        # (gen_spu_register.py, kind "elfseg").
        for k in range(1, len(segs)):
            so, sv, sf = segs[k]
            sp = os.path.join(tmp, f"elf_{off:08x}_x{sv:05x}.elf")
            open(sp, "wb").write(wrap(elf[so:so + sf], base=sv, entry=sv))
            seeds = sorted(set(cross_segment_targets(elf, segs, k)) | set(pointer_targets(elf, segs, k)))
            smeta = dict(file_offset=off, size=sf, base=sv, parent=f"elf_{off:08x}", seeds=[hex(x) for x in seeds])
            sx = ["--extra-funcs", ",".join(hex(x) for x in seeds)] if seeds else []
            jobs.append((f"elf_{off:08x}_x{sv:05x}", "elfseg", sp, sx, smeta, pt, out))
    elf_ce = {j[4]["file_offset"]: j[4]["code_end"] for j in jobs if j[1] == "elf"}
    for name, raw, base, ent, meta in job_modules(d, rows):
        p = os.path.join(tmp, name + ".elf")
        open(p, "wb").write(wrap(raw, base=base, entry=base + ent))
        seeds = [base + 0x30] + manual_link_targets(raw, base) + switch_table_targets(raw, base)
        # Entries reached only through data pointer tables or `ila`-built pointers.
        jce = meta.get("code_end") or 0
        wrapper0 = [e for e in AUDIO_ELFS if 0 < meta["file_offset"] - e < 0x200]
        if wrapper0 and elf_ce.get(wrapper0[0]) and not a.no_code_end:
            jce = elf_ce[wrapper0[0]]
        jend = jce or base + len(raw)
        seeds += table_targets([(raw, base)], (raw, base), jend) + ila_targets((raw, base), jend)
        seeds += keep_seeds(name, cov.get(name, []), base, base + len(raw), jce, dropped)
        meta = dict(meta, size=len(raw), base=base)
        if gates_for(name, raw, meta):
            seeds += gate_cont_seeds(name)   # issue #142: an image whose gates are off gets none of their seeds either
        seeds = sorted({s for s in seeds if base <= s < base + len(raw)})
        extra = ["--extra-funcs", ",".join(hex(s) for s in seeds)]
        # A module that is also the payload of an audio ELF gets that ELF's .rodata boundary (same LS addresses).
        wrapper = [e for e in AUDIO_ELFS if 0 < meta["file_offset"] - e < 0x200]
        if wrapper and elf_ce.get(wrapper[0]) and not a.no_code_end:
            extra += ["--code-end", hex(elf_ce[wrapper[0]])]
            meta["code_end"] = elf_ce[wrapper[0]]
        jobs.append((name, "job", p, extra, meta, pt, out))
        # Not when KZ2_SPU_AMADEUS_PLUGINS=1 already lifted this image at PLUGIN_BASE (job_modules; registered by its
        # header signature, patch 7043): that path is kept as it is, without a second lift of the same code.
        if PLUGIN_MARK in meta.get("reg_name", "") and base != PLUGIN_BASE:
            # The same image again, at the address Snd.Amadeus runs it from. No --code-end: only the functions'
            # own byte ranges are registered, and they are compared with local store before they are dispatched.
            pb, pname = PLUGIN_BASE, f"plg_{meta['file_offset']:08x}"
            pp = os.path.join(tmp, pname + ".elf")
            open(pp, "wb").write(wrap(raw, base=pb, entry=pb + ent))
            pend = pb + len(raw)
            ps = [pb + 0x30] + manual_link_targets(raw, pb) + switch_table_targets(raw, pb)
            ps += table_targets([(raw, pb)], (raw, pb), pend) + ila_targets((raw, pb), pend)
            ps += PLUGIN_SEEDS.get(meta.get("fp_span", ""), [])
            # the job branch's other two seed sources, under the plugin's own name (its rows in
            # re/spu/native_gates.tsv would be at LS 0x8400 addresses; the job's own rows are at 0x4000)
            ps += keep_seeds(pname, cov.get(pname, []), pb, pend, 0, dropped)
            ps += gate_cont_seeds(pname)
            ps = sorted({s for s in ps if pb <= s < pend and not s & 3})
            pmeta = dict(meta, base=pb, job=name)
            pmeta.pop("code_end", None)   # an LS address of the 0x4000 lift
            jobs.append((pname, "plugin", pp, ["--extra-funcs", ",".join(hex(s) for s in ps)], pmeta, pt, out))
    for name, raw, seeds in policy_modules(d, rows):
        p = os.path.join(tmp, name + ".elf")
        open(p, "wb").write(wrap(raw, base=PM_BASE, entry=PM_BASE))
        meta = dict(file_offset=int(name[3:], 16), size=len(raw), base=PM_BASE, entry_off=0)
        gates_for(name, raw, meta)
        jobs.append((name, "pm", p, ["--extra-funcs", ",".join(hex(x) for x in seeds)], meta, pt, out))
    jobs = [j for j in jobs if j[1].replace("elfseg", "elf") in kinds]
    if a.only:
        keep = set(a.only.split(","))
        jobs = [j for j in jobs if j[0] in keep]

    for j in jobs:   # issue #142: one line per image whose native gates are off (never an error)
        if j[4].get("gates_off"):
            print(j[4]["gates_off"])
    with ProcessPoolExecutor(max_workers=a.j) as ex:
        results = list(ex.map(lift_one, jobs))
        # Plugins whose lift decoded data as code: lift again with --code-end there (seeds past it dropped).
        again = []
        for k, r in enumerate(results):
            ce = plugin_code_end(r) if r["kind"] == "plugin" and r["ok"] else 0
            if ce:
                j = next(j for j in jobs if j[0] == r["name"])
                seeds = [int(x, 16) for x in j[3][1].split(",") if x and int(x, 16) < ce]
                again.append((k, (j[0], j[1], j[2], ["--extra-funcs", ",".join(hex(s) for s in seeds),
                                                     "--code-end", hex(ce)], dict(j[4], code_end=ce), j[5], j[6])))
        for (k, _), r in zip(again, ex.map(lift_one, [j for _, j in again])):
            print(f"{r['name']}: data decoded as code from 0x{r['code_end']:X}: lifted again with --code-end")
            results[k] = r
    lj = os.path.join(out, "spu_lift.json")
    n_now = len(results)
    if a.only and os.path.exists(lj):
        # an earlier change: --only re-lifts some images; the others' rows stay (gen_spu_register.py registers every
        # image in spu_lift.json: replacing the file with the selected rows unregistered the rest)
        mine = {r["name"] for r in results}
        results += [r for r in json.load(open(lj)) if r["name"] not in mine]
    results.sort(key=lambda r: (r["kind"], r["file_offset"]))
    json.dump(results, open(lj, "w"), indent=1)
    open(os.path.join(out, "eboot_ver"), "w").write(kz2ver.VER + "\n")
    bad = [r["name"] for r in results if not r["ok"] and r["kind"] != "plugin"]
    for r in results:
        if not r["ok"] and r["kind"] == "plugin":
            print(f"warning: plugin lift {r['name']} failed: left out (the plugin runs interpreted); see its lift.log")
    tot_f = sum(r.get("functions", 0) for r in results)
    tot_u = {}
    for r in results:
        for k, v in r.get("unsupported", {}).items():
            tot_u[k] = tot_u.get(k, 0) + v
    print(f"coverage seeds: {sum(len(v) for v in cov.values())} rows, dropped (outside code) {dropped}")
    print(f"images {len(results)} ({n_now} lifted now)  failed {len(bad)} {bad}")
    print(f"functions {tot_f}  instructions {sum(r.get('insns', 0) for r in results)}")
    print("unsupported:", ", ".join(f"{k} {v}" for k, v in sorted(tot_u.items(), key=lambda kv: -kv[1])) or "none")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
