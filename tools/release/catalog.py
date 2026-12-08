#!/usr/bin/env python3
# Adapted from Qwark's Awakening (the Ratchet & Clank PC port), tools/release/catalog.py at 643eee7c.
# RPCS3 search paths adapted there from Project Helghast (the Killzone 3 PC port), tools/release/rpcs3_locate.py.
# Copyright (c) 2026 undecuple. MIT License (see public/LICENSE).
"""Read-only player-file scan for Project Pyrrhus, using the shared game catalogue.

    catalog.py scan FOLDER [FOLDER ...] [--rpcs3 FOLDER]... [--find-rpcs3] [--depth N] [--json]

The scan returns disc, update, EBOOT and save paths per title, with sources and alternatives.
The installer preflight still validates the selected paths. Package detection reads header metadata only.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import struct
import sys
from collections import deque
from itertools import chain

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(HERE, "..", "..", "data", "titles", "catalog.json")
SECTOR = 2048
DEFAULT_DEPTH = 6
SFO_KEYS = ("TITLE_ID", "APP_VER", "VERSION", "CATEGORY", "TITLE")
SLOTS = ("disc", "update", "eboot", "saves")
# PARAM.SFO categories a folder may be: disc game (DG), installed game (HG), game update (GD); None = no CATEGORY key.
FOLDER_CATEGORIES = ("DG", "HG", "GD", None)


def load(path=None):
    with open(path or CATALOG_PATH, encoding="utf-8") as f:
        return json.load(f)


def _untested_ids(entry):
    """Title IDs of releases the port recognises but has never been built or run with: the entry's optional
    "untested_title_ids" (same shape as "title_ids": {"disc": {region: [ids]}, "digital": {...}})."""
    return [i for m in (entry.get("untested_title_ids") or {}).values() for v in m.values() for i in v]


def _tested_ids(entry):
    return [i for m in entry["title_ids"].values() for v in m.values() for i in v]


def _flat_ids(entry):
    """Every title ID the entry recognises: the tested ones, then the untested ones."""
    return _tested_ids(entry) + _untested_ids(entry)


def read_param_sfo(data):
    """PARAM.SFO bytes -> dict of all entries (str or int). Raises ValueError when it is not a PARAM.SFO."""
    if len(data) < 20 or data[:4] != b"\0PSF":
        raise ValueError("not a PARAM.SFO")
    _ver, kt, dt, n = struct.unpack_from("<IIII", data, 4)
    if 20 + 16 * n > len(data) or kt > len(data) or dt > len(data):
        raise ValueError("PARAM.SFO is truncated")
    out = {}
    for i in range(n):
        ko, fmt, ln, _mx, do = struct.unpack_from("<HHIII", data, 20 + 16 * i)
        ke = data.find(b"\0", kt + ko)
        key = data[kt + ko:ke if ke >= 0 else len(data)].decode("ascii", "replace")
        raw = data[dt + do:dt + do + ln]
        if fmt == 0x0404:
            out[key] = struct.unpack_from("<I", raw[:4].ljust(4, b"\0"))[0]
        else:
            out[key] = raw.split(b"\0", 1)[0].decode("utf-8", "replace")
    return out


def _pick(sfo):
    return {k: sfo[k] if isinstance(sfo.get(k), str) else None for k in SFO_KEYS}


def sfo_from_folder(path, allowed=None):
    """A disc folder (PS3_GAME/PARAM.SFO), a PS3_GAME folder or a PSN folder (PARAM.SFO) -> (kind, sfo dict, root)
    or None. kind is 'disc' or 'psn'."""
    for rel, kind in ((("PS3_GAME", "PARAM.SFO"), "disc"), (("PARAM.SFO",), "psn")):
        p = _ci_path(path, rel, allowed)
        if p and os.path.isfile(p):
            try:
                with open(p, "rb") as f:
                    return kind, _pick(read_param_sfo(f.read(1 << 20))), p
            except (OSError, ValueError):
                return None
    return None


def folder_gap(root, allowed=None):
    """What a game or update folder lacks to be usable -> text or None. A folder holding only PARAM.SFO (a copy that
    stopped early, or only the metadata) must not pass: the game's files are USRDIR/EBOOT.BIN and what sits beside it.
    ASSUMPTION: every installed game and update folder carries USRDIR/EBOOT.BIN (RPCS3 installs and discs do)."""
    usr = _ci_path(root, ("USRDIR",), allowed)
    if not usr or not os.path.isdir(usr):
        return "USRDIR"
    eboot = _ci_path(usr, ("EBOOT.BIN",), allowed)
    if not eboot or not os.path.isfile(eboot):
        return "USRDIR/EBOOT.BIN"
    return None


def update_gap(root, allowed=None):
    gap = folder_gap(root, allowed)
    if gap:
        return gap
    for name, present in (("added_data_ps3.psarc", os.path.isfile), ("patch_data_ps3", os.path.isdir)):
        path = _ci_path(root, ("USRDIR", name), allowed)
        if not path or not present(path):
            return f"USRDIR/{name}"
    return None


def _ci_path(base, parts, allowed=None):
    cur = base
    if allowed and not allowed(cur):
        return None
    for part in parts:
        try:
            names = os.listdir(cur)
        except OSError:
            return None
        hit = part if part in names else next((n for n in names if n.lower() == part.lower()), None)
        if hit is None:
            return None
        cur = os.path.join(cur, hit)
        if allowed and not allowed(cur):
            return None
    return cur


# ------------------------------------------------------------------------------------------------ ISO 9660
class IsoError(Exception):
    pass


def _b32(b, o):
    return struct.unpack_from("<I", b, o)[0]


class Iso:
    """Read-only ISO9660 reader; the Joliet tree is used when it exists."""

    def __init__(self, path):
        self.path = path
        self.f = open(path, "rb")
        try:
            self.f.seek(0, os.SEEK_END)
            self.size = self.f.tell()
            self._clear_regions = self._region_table()
            self._open()
            self.encrypted = bool(self._clear_regions) and not self._payload_is_clear()
        except BaseException:
            self.f.close()
            raise

    def close(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def _raw(self, off, n):
        if off < 0 or n < 0 or off + n > self.size:
            raise IsoError("the image is truncated")
        self.f.seek(off)
        b = self.f.read(n)
        if len(b) != n:
            raise IsoError("the image is truncated")
        return b

    def _region_table(self):
        """PS3 raw images start with clear-region pairs. Decrypted images can retain this table."""
        if self.size < SECTOR:
            return ()
        h = self._raw(0, SECTOR)
        n = struct.unpack_from(">I", h, 0)[0]
        if not 1 <= n <= 200 or 8 + 8 * n > SECTOR:
            return ()
        v = [struct.unpack_from(">I", h, 8 + 4 * i)[0] for i in range(2 * n)]
        if v[0] != 0 or not all(a <= b for a, b in zip(v, v[1:])) or v[-1] <= 16:
            return ()
        return tuple(zip(v[::2], v[1::2]))

    def _payload_is_clear(self):
        """A clear SELF in a nominally encrypted sector identifies an in-place-decrypted image."""
        eboot = self.lookup("PS3_GAME/USRDIR/EBOOT.BIN")
        if eboot is None or eboot[0] or not eboot[1]:
            return False
        lba = eboot[1][0][0]
        if any(start <= lba <= end for start, end in self._clear_regions):
            return False
        magic = self._raw(lba * SECTOR, 4)
        return magic in (b"SCE\0", b"\x7fELF")

    def _open(self):
        pvd = jol = None
        for sec in range(16, 40):
            if (sec + 1) * SECTOR > self.size:
                break
            d = self._raw(sec * SECTOR, SECTOR)
            if d[1:6] != b"CD001" or d[0] == 255:
                break
            if d[0] == 1 and pvd is None:
                pvd = d
            elif d[0] == 2 and d[88:91] in (b"%/@", b"%/C", b"%/E") and jol is None:
                jol = d
        if pvd is None:
            raise IsoError("not an ISO image")
        self.joliet = jol is not None
        vd = jol if jol is not None else pvd
        self.root = (_b32(vd, 158), _b32(vd, 166))

    def _dir(self, lba, size):
        if size > 16 << 20:
            raise IsoError("ISO directory is too large")
        data = self._raw(lba * SECTOR, size)
        out, p, pend = [], 0, None
        while p < size:
            ln = data[p]
            if ln == 0:
                p = (p // SECTOR + 1) * SECTOR
                continue
            if ln < 34 or p + ln > size:
                raise IsoError("a directory record is damaged")
            flags, nl = data[p + 25], data[p + 32]
            raw = data[p + 33:p + 33 + nl]
            elba, esize = _b32(data, p + 2), _b32(data, p + 10)
            p += ln
            if raw in (b"\0", b"\1"):
                continue
            name = raw.decode("utf-16-be", "replace") if self.joliet else raw.decode("latin-1")
            name = re.sub(r";\d+$", "", name)
            if name.endswith(".") and len(name) > 1:
                name = name[:-1]
            if pend and pend[0] == name:
                pend[2].append((elba, esize))
                ext = pend
            else:
                ext = (name, bool(flags & 2), [(elba, esize)])
            if flags & 0x80:                       # more extents of this file follow
                pend = ext
                continue
            pend = None
            out.append(ext)
        return out

    def lookup(self, path):
        """-> (is_dir, [(lba, size) extents]) or None."""
        cur = (True, [self.root])
        for part in [p for p in path.replace("\\", "/").split("/") if p]:
            if not cur[0]:
                return None
            for name, isdir, ext in self._dir(*cur[1][0]):
                if name.lower() == part.lower():
                    cur = (isdir, ext)
                    break
            else:
                return None
        return cur

    def read(self, path, limit=1 << 20):
        e = self.lookup(path)
        if e is None or e[0]:
            return None
        buf = b""
        for lba, size in e[1]:
            buf += self._raw(lba * SECTOR, min(size, limit - len(buf)))
            if len(buf) >= limit:
                break
        return buf


def _item_from_iso(path):
    """Read a disc image's catalogue metadata and look for the expected program entry."""
    try:
        with Iso(path) as iso:
            data = iso.read("PS3_GAME/PARAM.SFO")
            if data is None:
                return None
            eboot = iso.lookup("PS3_GAME/USRDIR/EBOOT.BIN")
            sfo = _pick(read_param_sfo(data))
            return {"kind": "iso", "path": path, "title_id": sfo["TITLE_ID"], "version": sfo["APP_VER"],
                    "sfo": sfo, "encrypted": iso.encrypted,
                    "gap": None if eboot and not eboot[0] else "USRDIR/EBOOT.BIN"}
    except (IsoError, OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ PKG
def pkg_header(path):
    """Clear header fields of a PS3 PKG -> {content_id, title_id, content_type, version} or None. No decryption.
    Header: magic 7F 'PKG', content id string at 0x30 (36 bytes, embeds the title ID at 7..16), metadata offset at
    0x08 (u32 BE), count at 0x0C, size at 0x10; metadata entry id 2 holds the content type. The update version is
    not in the clear header: ASSUMPTION it is taken from the 'A0120' token of the usual file name, else None."""
    try:
        with open(path, "rb") as f:
            h = f.read(0x80)
            if len(h) < 0x54 or h[:4] != b"\x7fPKG":
                return None
            cid = h[0x30:0x54].split(b"\0", 1)[0].decode("ascii", "replace")
            ctype = None
            moff, mcount = struct.unpack_from(">II", h, 8)
            if 0 < moff < (1 << 20) and mcount < 64:
                f.seek(moff)
                m = f.read(512)
                p = 0
                for _ in range(mcount):
                    if p + 8 > len(m):
                        break
                    mid, ml = struct.unpack_from(">II", m, p)
                    if mid == 2 and ml >= 4 and p + 12 <= len(m):
                        ctype = struct.unpack_from(">I", m, p + 8)[0]
                    p += 8 + ml
    except OSError:
        return None
    mt = re.search(r"-([A-Z]{4}\d{5})_", cid)
    tid = mt.group(1) if mt else (re.search(r"([A-Z]{4}\d{5})", cid) or [None, None])[1]
    mv = re.search(r"-A(\d\d)(\d\d)-", os.path.basename(path))
    return {"content_id": cid, "title_id": tid, "content_type": ctype,
            "version": f"{mv.group(1)}.{mv.group(2)}" if mv else None}


def _elf_ok(path):
    try:
        with open(path, "rb") as f:
            h = f.read(20)
    except OSError:
        return False
    return len(h) == 20 and h[:4] == b"\x7fELF" and h[4] == 2 and h[5] == 2 and struct.unpack_from(">H", h, 18)[0] == 21


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _self_ok(path):
    """True for an encrypted PS3 executable (SELF: magic 'SCE\\0')."""
    try:
        with open(path, "rb") as f:
            return f.read(4) == b"SCE\0"
    except OSError:
        return False


def segment_sha256(path):
    """SHA-256 over every PT_LOAD of a 64-bit big-endian ELF, in program-header order: p_vaddr, p_filesz, p_memsz (8
    bytes each, big-endian) then the p_filesz bytes at p_offset; a PT_LOAD with p_filesz and p_memsz both 0 is skipped. Nothing else is hashed, so another decrypter's file
    layout gives the same value (the format shared with the other PS3 ports; catalog.json `eboots_format`). ELF64
    program header: p_type +0, p_offset +8, p_vaddr +16, p_filesz +32, p_memsz +40. None when unreadable."""
    try:
        with open(path, "rb") as f:
            hd = f.read(64)
            if len(hd) < 64 or hd[:4] != b"\x7fELF" or hd[4] != 2 or hd[5] != 2:
                return None
            phoff = struct.unpack_from(">Q", hd, 0x20)[0]
            phentsize, phnum = struct.unpack_from(">HH", hd, 0x36)
            if phentsize < 56:
                return None
            h = hashlib.sha256()
            for i in range(phnum):
                f.seek(phoff + i * phentsize)
                ph = f.read(56)
                if len(ph) < 56:
                    return None
                if struct.unpack_from(">I", ph, 0)[0] != 1:
                    continue
                off, vaddr = struct.unpack_from(">QQ", ph, 8)
                filesz, memsz = struct.unpack_from(">QQ", ph, 32)
                if not filesz and not memsz:
                    continue   # an empty PT_LOAD is not hashed (the format shared with the other PS3 ports)
                h.update(struct.pack(">QQQ", vaddr, filesz, memsz))
                f.seek(off)
                left = filesz
                while left:
                    blk = f.read(min(left, 1 << 20))
                    if not blk:
                        return None
                    h.update(blk)
                    left -= len(blk)
            return h.hexdigest()
    except (OSError, OverflowError, struct.error):
        return None


# ------------------------------------------------------------------------------------------------ EBOOT check
# Which build is the player's EBOOT? Known builds: catalog.json `eboots` (hashes
# and sizes of the maintainer's own copies). A decrypted file's whole-file hash may depend on the program that made
# it (only one was used for the table), so a miss is never called "modified": with the segment hash also missing it
# is "Unknown build, may still work" (wording agreed with the other ports). Player text: no paths, no how-to.
DOCS_HINT = "RPCS3's documentation is a good place to start."


def eboot_index(cat):
    """[(catalogue entry, eboots record)] over every entry and child of the catalogue."""
    out = []
    for e in cat["games"]:
        for g in [e] + list(e.get("children", [])):
            out += [(g, r) for r in g.get("eboots", []) if isinstance(r, dict)]
    return out


def _lc(rec, key):
    return str(rec.get(key) or "").strip().lower()


def _where(rec):
    """'disc BCUS98127, disc version 02.00' / 'update 01.20 (BCUS98124)' / 'PSN game NPUA80646' for a record.
    disc_version is the disc's PARAM.SFO VERSION; it is named "disc version" so it never reads as a contradiction
    of the APP_VER ("app version") that firstrun_check's D1 line shows for the same disc (ToD: 02.00 vs 01.00)."""
    tid, media = rec.get("title_id") or "?", rec.get("media")
    if media == "update":
        return f"update {rec.get('app_ver') or '?'} ({tid})"
    if media == "digital":
        return f"PSN game {tid}" + (f", version {rec['app_ver']}" if rec.get("app_ver") else "")
    if media == "digital-patched":
        return f"PSN game {tid} with update {rec.get('app_ver') or '?'}"
    v = rec.get("disc_version")
    return f"disc {tid}" + (f", disc version {v}" if v else "")


DIGITAL_MEDIA = ("digital", "digital-patched")     # eboots[].media of a PSN (digital) copy's program


def check_eboot(entry, path, known=(), title_id=None, sha=None):
    """The player's EBOOT for `entry` -> {level ok|warn|fail, tag, message, sha256, size, match?} or None (no file).
    `known`: eboot_index() of the catalogue (default: the entry's own records); `title_id`: the title ID of the
    player's game files (disc, ISO, PSN game), for the region note; `sha`: the file's SHA-256 when already known."""
    if not path:
        return None
    known = list(known) or [(entry, r) for r in entry.get("eboots", [])]
    title = entry["title"]

    def res(level, tag, msg, **kw):
        d = {"level": level, "tag": tag, "message": msg}
        d.update(kw)
        return d
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(20)
        sha = sha or _sha256(path)
    except OSError:
        return res("fail", "Not readable", "This file cannot be read. Check that it is still there and choose it again.")
    if head[:4] == b"SCE\0":
        hit = [(g, r) for g, r in known if _lc(r, "self_sha256") == sha]
        mine = [(g, r) for g, r in hit if g["id"] == entry["id"]]
        if mine:
            r = mine[0][1]
            return res("fail", "Encrypted", f"This is the encrypted {r.get('file') or 'EBOOT.BIN'} from {title} "
                       f"({_where(r)}). The port needs the decrypted EBOOT.elf made from it; {DOCS_HINT}",
                       sha256=sha, size=size, match={"game": entry["id"], **_brief(r)})
        if hit:
            g, r = hit[0]
            return res("fail", "Other game", f"This is the encrypted {r.get('file') or 'EBOOT.BIN'} from {g['title']} "
                       f"({_where(r)}), not from {title}. Choose the decrypted EBOOT.elf made from your own copy of "
                       f"{title}.", sha256=sha, size=size, match={"game": g["id"], **_brief(r)})
        return res("fail", "Encrypted", "This file is still encrypted. The port needs the decrypted EBOOT.elf made "
                   f"from your own copy of {title}; {DOCS_HINT}", sha256=sha, size=size)
    if not (len(head) == 20 and head[:4] == b"\x7fELF" and head[4] == 2 and head[5] == 2
            and struct.unpack_from(">H", head, 18)[0] == 21):
        return res("fail", "Not a game program", "This file is not a PS3 game program. Choose the decrypted "
                   f"EBOOT.elf made from your own copy of {title}.", sha256=sha, size=size)
    how = "sha256"
    hit = [(g, r) for g, r in known if _lc(r, "sha256") == sha]
    seg = None
    if not hit:
        seg = segment_sha256(path)
        hit = [(g, r) for g, r in known if seg and _lc(r, "segment_sha256") == seg]
        how = "segments"
    kw = {"sha256": sha, "size": size}
    if seg:
        kw["segment_sha256"] = seg
    if not hit:
        ids = set(_flat_ids(entry))
        mine = f" Your game files are {title_id}." if title_id and title_id in ids else ""
        return res("warn", "Unknown build", "Unknown build, may still work. This EBOOT.elf matches none of the builds "
                   f"the port knows.{mine} If the build or the game fails, make EBOOT.elf again from your own copy.",
                   **kw)
    mine = [(g, r) for g, r in hit if g["id"] == entry["id"]]
    if not mine:
        g, r = hit[0]
        want = next((x.get("file") for x in entry.get("eboots", []) if x.get("file")), "EBOOT.BIN")
        return res("fail", "Other game", f"This EBOOT.elf is from {g['title']} ({_where(r)}). {title} needs the one "
                   f"made from its own {want}.", match={"game": g["id"], **_brief(r)}, **kw)
    # several records can share a file only in theory; prefer the player's title ID, then the newest version
    mine.sort(key=lambda gr: (gr[1].get("title_id") == title_id, _vkey(gr[1].get("app_ver") or "")), reverse=True)
    r = mine[0][1]
    kw["match"] = {"game": entry["id"], "via": how, **_brief(r)}
    if r.get("status") == "unsupported":
        sup = [x for x in entry.get("eboots", []) if x.get("status") == "tested" and x.get("media") == r.get("media")
               and x.get("app_ver") == r.get("app_ver")]
        ok = ", ".join(sorted({x["title_id"] for x in sup})) or "another version"
        return res("fail", "Not supported yet", f"This EBOOT.elf is {title}, {_where(r)}: a different program from "
                   f"the one the port is built from ({ok}), so the port cannot use it yet.", **kw)
    # D51: the version rule reads the record that matched (the player's title ID first, above): a disc program never
    # has the update; an update record, a PSN game with the update installed over it ('digital-patched') or a PSN game
    # released at that version ('digital') passes when its own version is at least the one needed. A record without a
    # version fails (it cannot show it has the update).
    need = (entry.get("update") or {}).get("version")
    if need and (r.get("media") not in DIGITAL_MEDIA + ("update",) or _vkey(r.get("app_ver") or "") < _vkey(need)):
        frm = "the disc" if r.get("media") == "disc" else _where(r) if r.get("media") == "update" else "the PSN game"
        return res("fail", "Wrong version", f"This EBOOT.elf comes from {frm}; {title} needs the one from update "
                   f"{need}. Choose the EBOOT.elf made from that update's EBOOT.BIN.", **kw)
    if title_id and r.get("title_id") and r["title_id"] != title_id:
        return res("warn", "Other region", f"This EBOOT.elf is the {r.get('region') or '?'} build ({r['title_id']}) "
                   f"and your game files are {title_id}. It may still work; if it does not, use the EBOOT.elf made "
                   "from the same copy as your game files.", **kw)
    msg = f"Known build: {title}, {_where(r)}."
    if how == "segments":
        msg += " Its code matches; only the file layout differs."
    if r.get("status") != "tested":
        msg += " The port has not been tested with this build yet."
    return res("ok", "Known build", msg, **kw)


def _brief(rec):
    return {k: rec.get(k) for k in ("title_id", "region", "app_ver", "media", "status")}


# ------------------------------------------------------------------------------------------------ scanning
def _vkey(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except (AttributeError, ValueError):
        return ()


def _is_excluded(path, excluded):
    """True when path is an excluded folder or lies below one (locations.excluded)."""
    p = os.path.normcase(os.path.abspath(path))
    return any(_under(p, os.path.normcase(os.path.abspath(x))) for x in excluded or ())


def _walk(root, depth, allowed):
    """Yield (path, is_dir, depth) below root, visiting each allowed real directory once."""
    pending = deque([(root, 0)])
    seen = {os.path.realpath(root)}
    while pending:
        d, lvl = pending.popleft()
        try:
            with os.scandir(d) as entries:
                it = sorted(entries, key=lambda e: e.name)
        except OSError:
            continue
        for e in it:
            if not allowed(e.path):
                continue
            try:
                isdir = e.is_dir()          # follows links; a dangling link is neither dir nor file
                if not isdir and not e.is_file():
                    continue
            except OSError:
                continue
            if isdir:
                real = os.path.realpath(e.path)
                if real in seen:
                    continue
                seen.add(real)
            yield e.path, isdir, lvl
            if isdir and lvl + 1 < depth:
                pending.append((e.path, lvl + 1))


def _item_from_folder(path, allowed):
    """A folder holding a PARAM.SFO -> discover() item (kind disc / psn / update_folder ...) or None."""
    r = sfo_from_folder(path, allowed)
    if r and r[1].get("CATEGORY") not in FOLDER_CATEGORIES:
        r = None                        # e.g. DP: a disc's PKGDIR install package, not a game or an update
    if not r:
        return None
    kind, sfo, sfo_path = r
    if kind == "psn" and (sfo["CATEGORY"] == "DG"
                          or os.path.basename(path.rstrip("/\\")).upper() == "PS3_GAME"):
        kind = "disc"                   # the player picked the PS3_GAME folder itself
    it = {"kind": kind, "path": path, "title_id": sfo.get("TITLE_ID"), "version": sfo.get("APP_VER"),
          "sfo": sfo, "category": sfo.get("CATEGORY")}
    base = os.path.dirname(sfo_path)
    it["gap"] = folder_gap(base, allowed) if kind == "disc" else update_gap(base, allowed)
    return it


def discover(paths, depth=DEFAULT_DEPTH, excluded=()):
    """Recognise items below the given folders. Item: {kind, path, title_id, version, ...}.
    kinds: disc, iso, psn, update_pkg, game_pkg, update_folder, eboot."""
    items, consumed, seen = [], set(), set()
    for root in paths:
        root = os.path.abspath(root)
        if _forbidden(root) or _forbidden(_real(root)) or _is_excluded(root, excluded):
            continue
        base = root if os.path.isdir(root) else os.path.dirname(root)
        real_base = _real(base)

        def allowed(path):
            return (_rpcs3_safe(path, base) and not _is_excluded(path, excluded)
                    and not _is_excluded(_real(path), excluded) and _under(_real(path), real_base))

        if not allowed(root):
            continue
        if os.path.isdir(root):
            cand = chain(((root, True, -1),), _walk(root, depth, allowed) if depth else ())
        elif os.path.isfile(root):
            cand = [(root, False, -1)]
        else:
            continue
        for path, isdir, lvl in cand:
            if path in seen:
                continue
            seen.add(path)
            if isdir:
                if any(path.startswith(c + os.sep) for c in consumed):
                    continue                    # inside a disc already found (PS3_GAME, its PKGDIR, ...)
                it = _item_from_folder(path, allowed)
                if it:
                    if it["kind"] == "disc":
                        consumed.add(path)
                    items.append(it)
                continue
            low = path.lower()
            if low.endswith(".iso"):
                it = _item_from_iso(path)
                if it:
                    items.append(it)
            elif low.endswith(".pkg"):
                h = pkg_header(path)
                if h and h["title_id"]:
                    kind = "game_pkg" if h["content_type"] in (5, 0x15) else "update_pkg"
                    items.append({"kind": kind, "path": path, "title_id": h["title_id"], "version": h["version"],
                                  "content_type": h["content_type"]})
            elif low.endswith(".elf") and (_elf_ok(path) or _self_ok(path)):
                try:
                    sha = _sha256(path)
                except OSError:
                    continue
                items.append({"kind": "eboot", "path": path, "sha256": sha})
    return items


def _under(path, folder):
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def _real(path):
    return os.path.normcase(os.path.realpath(path))


# RPCS3 stores registrations in config/games.yml (older versions: games.yml at the root),
# config/vfs.yml (may move dev_hdd0), dev_hdd0/game/<TITLE_ID>/PARAM.SFO (+ USRDIR) for installed games and updates,
# dev_hdd0/home/<user>/savedata/<save dir>. Licence files, firmware and caches are skipped BY PATH before any
# filesystem call: every listing, stat and open in this section goes through _forbidden().
_NEVER_DIRS = {"exdata", "dev_flash", "dev_flash2", "dev_flash3"}                       # anywhere in a path
_NEVER_IN_RPCS3 = {"cache", "caches", "logs", "log", "shaders", "license", "licenses"}  # below an RPCS3 folder
_NEVER_EXT = (".rap", ".rif", ".edat")
_NEVER_FILES = {"act.dat"}


def _norm(p):
    return os.path.normpath(p).replace("\\", "/")


def _forbidden(path, base=None):
    """True for a licence file, firmware, cache, log or shader path. Pure string test: no filesystem call.
    With `base` (an RPCS3 folder) the cache/log/shader names count only below it."""
    p = _norm(path)
    parts = [x.lower() for x in p.split("/") if x]
    if parts and (parts[-1] in _NEVER_FILES or parts[-1].endswith(_NEVER_EXT)):
        return True
    if _NEVER_DIRS & set(parts):
        return True
    if base:
        b = _norm(base).rstrip("/")
        if p == b or p.startswith(b + "/"):
            rel = [x.lower() for x in p[len(b):].split("/") if x]
            if _NEVER_IN_RPCS3 & set(rel):
                return True
    return False


def _ls(path, base=None):
    """Sorted [(name, full path)] of a folder; a forbidden folder is not listed and forbidden children are dropped by
    name (so nothing forbidden is ever stat'ed through a DirEntry)."""
    if _forbidden(path, base):
        return []
    try:
        with os.scandir(path) as it:
            names = sorted(e.name for e in it)
    except OSError:
        return []
    return [(n, os.path.join(path, n)) for n in names if not _forbidden(os.path.join(path, n), base)]


def _isdir(path, base=None):
    return not _forbidden(path, base) and os.path.isdir(path)


def _isfile(path, base=None):
    return not _forbidden(path, base) and os.path.isfile(path)


def _rpcs3_safe(path, root):
    """Apply the path exclusions to both the spelling and the target of a link."""
    if _forbidden(path, root):
        return False
    return not _forbidden(os.path.realpath(path), os.path.realpath(root))


def _rpcs3_config_file(folder, name):
    for p in (os.path.join(folder, "config", name), os.path.join(folder, name)):
        if _rpcs3_safe(p, folder) and _under(_real(p), _real(folder)) and _isfile(p, folder):
            return p
    return None


def _rpcs3_path(folder, value):
    value = value.replace("$(EmulatorDir)", folder.rstrip("/\\") + os.sep)
    return os.path.normpath(os.path.join(folder, value))


def _rpcs3_layout(folder, allowed=None):
    """-> (games_yml or None, dev_hdd0 or None) by fixed names, no listing."""
    games = _rpcs3_config_file(folder, "games.yml")
    d = _vfs_dev_hdd0(folder) or os.path.join(folder, "dev_hdd0")
    if not _rpcs3_safe(d, folder):
        return games, None
    inside = allowed(d) if allowed else _under(_real(d), _real(folder))
    return games, (d if inside and _isdir(d, folder) else None)


def _vfs_dev_hdd0(folder):
    """dev_hdd0 moved by the player in RPCS3's vfs.yml (config/vfs.yml, or vfs.yml at the root in older versions):
    a line '/dev_hdd0/: <path>' where <path> may start with $(EmulatorDir) (= the RPCS3 folder). Checked against
    RPCS3's sources (rpcs3/Emu/vfs_config.{h,cpp}: default "$(EmulatorDir)dev_hdd0/", file under the config dir)
    2026-11-03. None = not moved (or unreadable): the default folder is used."""
    p = _rpcs3_config_file(folder, "vfs.yml")
    if p is None:
        return None
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read(1 << 16)
    except OSError:
        return None
    for line in text.splitlines():
        m = re.match(r"""\s*['"]?/dev_hdd0/['"]?\s*:\s*(.+?)\s*$""", line)
        if m:
            v = m.group(1).strip().strip("'\"")
            return _rpcs3_path(folder, v) if v else None
    return None


def _rpcs3_hint(path):
    """Resolve a file pick or a portable install's config/dev_hdd0/dev_flash child to its install folder."""
    path = os.path.abspath(path)
    parent = os.path.dirname(path)
    exe = os.path.join(parent, "rpcs3.exe")
    if os.path.basename(path).lower() in ("config", "dev_hdd0", "dev_flash"):
        if _rpcs3_safe(exe, parent) and _isfile(exe, parent):
            return parent
    return parent if _rpcs3_safe(path, parent) and _isfile(path, parent) else path


# Known locations and portable-layout checks adapted from the Killzone 3 port's tools/release/rpcs3_locate.py (MIT).
_RPCS3_SHELL_FOLDERS = ("Desktop", "Personal", "{374DE290-123F-4565-9164-39C4925E467B}")
_RPCS3_PORTABLE_LIMIT = 40
_RPCS3_ENTRY_LIMIT = 800


def _rpcs3_shell_folders(env, winreg):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            for name in _RPCS3_SHELL_FOLDERS:
                try:
                    value, _type = winreg.QueryValueEx(key, name)
                except OSError:
                    continue
                if isinstance(value, str) and value.strip():
                    path = re.sub(r"%([^%]+)%", lambda m: env.get(m[1].upper(), m[0]), value.strip())
                    if "%" not in path and os.path.isabs(path):
                        yield path
    except OSError:
        return


def _rpcs3_children(base, named_only):
    """Check a bounded number of direct children from a known base, without recursively walking it."""
    if not _rpcs3_safe(base, base) or not _isdir(base):
        return []
    paths = []
    try:
        with os.scandir(base) as entries:
            for index, entry in enumerate(entries):
                if index == _RPCS3_ENTRY_LIMIT:
                    break
                if (not named_only or "rpcs3" in entry.name.lower()) and _rpcs3_safe(entry.path, base):
                    if _isdir(entry.path, base):
                        paths.append(entry.path)
    except OSError:
        return []
    return sorted(paths)[:_RPCS3_PORTABLE_LIMIT]


def _rpcs3_candidate(folder, portable=False, hinted=False, known=False):
    if not _rpcs3_safe(folder, folder) or not _isdir(folder):
        return None
    if known:
        games, hdd = _rpcs3_layout(folder)
        return {"path": folder, "games_yml": games, "dev_hdd0": hdd}
    exe = os.path.join(folder, "rpcs3.exe")
    exe = _rpcs3_safe(exe, folder) and _isfile(exe, folder)
    if portable and not exe:
        return None
    marker = _rpcs3_config_file(folder, "games.yml") or _rpcs3_config_file(folder, "vfs.yml")
    cfg = os.path.join(folder, "config")
    cfg_dir = _rpcs3_safe(cfg, folder) and _isdir(cfg, folder)
    hdd = os.path.join(folder, "dev_hdd0")
    has_hdd = _rpcs3_safe(hdd, folder) and _isdir(hdd, folder)
    if not (marker or (exe and (hinted or cfg_dir or has_hdd))
            or (has_hdd and _rpcs3_config_file(folder, "config.yml"))):
        return None
    games, hdd = _rpcs3_layout(folder)
    return {"path": folder, "games_yml": games, "dev_hdd0": hdd}


def find_rpcs3(extra_paths=(), env=None, launcher_dir=None, *, cwd=None, drive_roots=None, winreg=None):
    """Find RPCS3 at named installs and usual portable bases -> [{path, games_yml, dev_hdd0}].

    Injecting env disables implicit launcher/current folders, drive roots and registry access. Tests may supply them.
    """
    if env is None:
        env = os.environ
        if launcher_dir is None:
            launcher_dir = os.path.dirname(os.path.abspath(sys.argv[0] or "."))
        if cwd is None:
            cwd = os.getcwd()
        if os.name == "nt":
            if drive_roots is None:
                drive_roots = [d + ":\\" for d in "CDEFGH"]
            if winreg is None:
                import winreg
    env = {k.upper(): v for k, v in env.items()}
    home = env.get("USERPROFILE") or env.get("HOME")
    hints = [_rpcs3_hint(p) for p in extra_paths]
    legacy_bases = hints + ([launcher_dir] if launcher_dir else [])
    if home:
        legacy_bases += [os.path.join(home, n) for n in ("Downloads", "Desktop", "Documents")]
    local = env.get("LOCALAPPDATA")
    if local:
        legacy_bases.append(local)

    exact = []
    for var, parts in (("LOCALAPPDATA", ("Programs", "rpcs3")), ("APPDATA", ("rpcs3",)),
                       ("XDG_CONFIG_HOME", ("rpcs3",))):
        if env.get(var):
            exact.append(os.path.join(env[var], *parts))
    wine_home = env.get("WINEHOMEDIR", "")
    if wine_home.startswith("\\??\\"):
        wine_home = wine_home[4:]
    for base in (home, wine_home):
        if base:
            exact += [os.path.join(base, *parts) for parts in ((".config", "rpcs3"),
                      (".var", "app", "net.rpcs3.RPCS3", "config", "rpcs3"))]

    portable_bases = list(_rpcs3_shell_folders(env, winreg)) if winreg is not None else []
    if home:
        portable_bases += [home, os.path.join(home, "Games"), os.path.join(home, "Emulators")]
    portable_bases += [env[k] for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PUBLIC") if env.get(k)]
    for drive in drive_roots or ():
        exact.append(os.path.join(drive, "RPCS3"))
        portable_bases += [os.path.join(drive, n) for n in ("", "Games", "Emulators", "Emulator", "PS3")]
    for base in (launcher_dir, cwd):
        if base:
            portable_bases += [base, os.path.dirname(os.path.abspath(base))]

    found, seen, scanned = [], set(), set()

    def add(path, **rules):
        if not _rpcs3_safe(path, path):
            return False
        key = os.path.normcase(os.path.realpath(path))
        if key in seen:
            return True
        candidate = _rpcs3_candidate(path, **rules)
        if candidate:
            seen.add(key)
            found.append(candidate)
        return candidate is not None

    for path in hints:
        add(path, hinted=True)
    for path in exact:
        if os.path.isabs(path):
            add(path, known=True)
    for bases, named_only in ((legacy_bases, False), (portable_bases, True)):
        for base in bases:
            if not os.path.isabs(base):
                continue
            base = os.path.normpath(base)
            if base in scanned:
                continue
            scanned.add(base)
            install = add(base, portable=named_only)
            for path in _rpcs3_children(base, named_only or install):
                add(path, portable=named_only)
    return found


def parse_games_yml(text):
    """games.yml lines 'TITLEID: path' (path quoted or not) -> [(title_id, path)]. No YAML library: comments, blank
    lines and '---' are ignored; double quotes take backslash escapes, single quotes double their quote."""
    out = []
    for line in text.splitlines():
        line = line.strip().lstrip("\ufeff")
        m = re.match(r"^['\"]?([A-Za-z0-9]{9})['\"]?\s*:\s*(.*)$", line)
        if not m:
            continue
        v = m.group(2).strip()
        if v[:1] == '"':
            body, esc = "", False
            for ch in v[1:]:
                if esc:
                    body += {"n": "\n", "t": "\t"}.get(ch, ch)
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    break
                else:
                    body += ch
            v = body
        elif v[:1] == "'":
            body, k = "", 1
            while k < len(v):
                if v[k] == "'":
                    if v[k + 1:k + 2] == "'":
                        body += "'"
                        k += 2
                        continue
                    break
                body += v[k]
                k += 1
            v = body
        else:
            v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
        if v:
            out.append((m.group(1).upper(), v))
    return out


def _tree_bytes(path, base, allowed):
    """Size of a save folder from directory entries (no file is opened; links are not followed)."""
    total, stack = 0, [path]
    while stack:
        d = stack.pop()
        for _n, p in _ls(d, base):
            if not allowed(p):
                continue
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if stat.S_ISDIR(st.st_mode):
                stack.append(p)
            elif stat.S_ISREG(st.st_mode):
                total += st.st_size
    return total


def _rpcs3_sfo(folder, allowed):
    path = os.path.join(folder, "PARAM.SFO")
    if not allowed(path) or not os.path.isfile(path):
        return {}, None
    try:
        with open(path, "rb") as f:
            return _pick(read_param_sfo(f.read(1 << 20))), None
    except FileNotFoundError:
        return {}, None
    except (OSError, ValueError):
        return {}, "unreadable PARAM.SFO"


def scan_rpcs3(folder, catalog=None, *, approved_roots=()):
    """Read one install. `items` feeds the library using discover() shapes and source='rpcs3'.

    `disc_folders` keeps the original games.yml registrations. `discs`, `installs` and `saves` report metadata for
    catalogue IDs, including incomplete registered discs and installed data that cannot be used as an update.
    Save metadata comes from the folder and PARAM.SFO. Save payloads are never opened.
    Registered paths outside this install and approved_roots are reported without reading their contents.
    """
    cat = catalog or load()
    ids = set()
    for e in cat["games"]:
        ids.update(i.upper() for i in _flat_ids(e))
        for c in e.get("children", []):
            ids.update(i.upper() for i in _flat_ids(c))
    folder = _rpcs3_hint(folder)
    out = {"folder": folder, "items": [], "disc_folders": [], "discs": [], "installs": [], "saves": [],
           "outside": []}
    if not _rpcs3_safe(folder, folder):
        return out
    roots = [_real(folder), *(_real(p) for p in approved_roots)]

    def within_approved_roots(path):
        resolved = _real(path)
        if any(_under(resolved, root) for root in roots):
            return True
        if path not in out["outside"]:
            out["outside"].append(path)
        return False

    games_yml, hdd = _rpcs3_layout(folder, within_approved_roots)
    seen_eb = set()

    def allowed(path):
        return (_rpcs3_safe(path, folder) and (not hdd or _rpcs3_safe(path, hdd))
                and within_approved_roots(path))

    def add_eboots(parent):
        for rel in (("USRDIR", "EBOOT.elf"), ("PS3_GAME", "USRDIR", "EBOOT.elf")):
            p = _ci_path(parent, rel, allowed)
            if not p or p in seen_eb or not os.path.isfile(p) or not _elf_ok(p):
                continue
            seen_eb.add(p)
            try:
                size, sha = os.path.getsize(p), _sha256(p)
            except OSError:
                continue
            out["items"].append({"kind": "eboot", "path": p, "sha256": sha, "size_hint": size, "source": "rpcs3"})

    if games_yml:
        try:
            with open(games_yml, encoding="utf-8", errors="replace") as f:
                entries = parse_games_yml(f.read(4 << 20))
        except OSError:
            entries = []
        out["disc_folders"] = entries
        for tid, value in entries:
            if tid not in ids:
                continue
            p = _rpcs3_path(folder, value)
            if not allowed(p):
                continue
            info = {"serial": tid, "path": p, "is_iso": False, "has_ps3_game": False, "has_psn_game": False,
                    "title_id": None, "version": None, "app_ver": None}
            out["discs"].append(info)
            if p.lower().endswith(".iso") and os.path.isfile(p):
                info.update(is_iso=True, has_ps3_game=True)
                it = _item_from_iso(p)
                if it:
                    sfo = it["sfo"]
                    info.update(title_id=sfo.get("TITLE_ID"), version=sfo.get("VERSION"), app_ver=sfo.get("APP_VER"))
                    out["items"].append(dict(it, source="rpcs3"))
                continue
            if not os.path.isdir(p):
                continue
            ps3 = _ci_path(p, ("PS3_GAME",), allowed)
            usr = _ci_path(p, ("USRDIR",), allowed)
            info["has_ps3_game"] = bool(ps3 and os.path.isdir(ps3))
            info["has_psn_game"] = bool(not info["has_ps3_game"] and usr and os.path.isdir(usr))
            add_eboots(p)
            r = sfo_from_folder(p, allowed)
            if not r:
                continue
            kind, sfo, sfo_path = r
            if os.path.basename(p.rstrip("/\\")).upper() == "PS3_GAME":
                kind = "disc"
            info.update(title_id=sfo.get("TITLE_ID"), version=sfo.get("VERSION"), app_ver=sfo.get("APP_VER"))
            it = {"kind": kind, "path": p, "title_id": sfo.get("TITLE_ID"), "version": sfo.get("APP_VER"), "sfo": sfo,
                  "category": sfo.get("CATEGORY"), "source": "rpcs3"}
            sfo_dir = os.path.dirname(sfo_path)
            it["gap"] = folder_gap(sfo_dir, allowed)
            out["items"].append(it)
    if hdd:
        game_root = os.path.join(hdd, "game")
        for name, p in _ls(game_root, folder) if allowed(game_root) else ():
            if name[:9].upper() not in ids or not allowed(p) or not _isdir(p, folder):
                continue
            sfo, error = _rpcs3_sfo(p, allowed)
            cat_ = sfo.get("CATEGORY")
            is_update = cat_ == "GD" or sfo.get("APP_VER") is not None
            installed = {"name": name, "path": p, "title_id": sfo.get("TITLE_ID"), "app_ver": sfo.get("APP_VER"),
                         "kind": "update" if is_update else "game_data"}
            if error:
                installed["sfo_error"] = error
            out["installs"].append(installed)
            # APP_VER can stand in for a missing category. A stated non-game/update category remains report-only.
            if name.upper() not in ids or (cat_ not in ("HG", "GD") and not (cat_ is None and is_update)):
                continue
            # D51: a PSN (NP..) game's update installs over the game in the same game/<ID> folder; if its PARAM.SFO
            # says GD there (UNVERIFIED which one RPCS3 leaves), the folder is still the game itself, now updated.
            # A disc (BC..) game's GD folder is only its update.
            tid_ = (sfo.get("TITLE_ID") or name).upper()
            if tid_ != name.upper():
                continue
            kind_ = "psn" if cat_ == "HG" or (cat_ == "GD" and not tid_.startswith("BC")) else "update_folder"
            out["items"].append({"kind": kind_, "path": p,
                                 "title_id": sfo.get("TITLE_ID") or name, "version": sfo.get("APP_VER"), "sfo": sfo,
                                 "category": cat_, "source": "rpcs3", "gap": update_gap(p, allowed)})
            add_eboots(p)
        home = os.path.join(hdd, "home")
        for user, up in _ls(home, folder) if allowed(home) else ():
            # fixed name: the user folder itself is never listed (it holds exdata)
            savedata = os.path.join(up, "savedata")
            for name, p in _ls(savedata, folder) if allowed(savedata) else ():
                if name[:9].upper() not in ids or not allowed(p) or not _isdir(p, folder):
                    continue
                try:
                    mtime = os.stat(p).st_mtime
                except OSError:
                    continue
                sfo, _error = _rpcs3_sfo(p, allowed)
                out["saves"].append({"user": user, "dir": name, "bytes": _tree_bytes(p, folder, allowed), "path": p,
                                     "mtime": mtime, "title_id": sfo.get("TITLE_ID")})
    return out


def _unique(items):
    """Preserve discovery order while collapsing aliases of the same path."""
    found = {}
    for item in items:
        found.setdefault(_real(item["path"]), item)
    return list(found.values())


def _disc_rank(item, version):
    return (not item.get("gap") and not item.get("encrypted")
            and item["sfo"].get("CATEGORY") in (None, "DG"),
            _vkey(item["sfo"].get("VERSION")) == _vkey(version))


def _update_rank(item, version):
    folder = item["kind"] != "update_pkg"
    actual = _vkey(item["version"])
    return (folder and not item.get("gap"), folder, actual == _vkey(version), actual,
            item.get("source") == "rpcs3")


def _association(path, disc, update, entry, discs):
    if update and update["kind"] != "update_pkg" and _under(_real(path), _real(update["path"])):
        return 3
    if disc and disc["kind"] != "iso" and _under(_real(path), _real(disc["path"])):
        return 2
    parents = os.path.dirname(path).lower().split(os.sep)
    if {entry["id"].lower(), *(tid.lower() for tid in _flat_ids(entry))}.intersection(parents):
        return 1
    if disc:
        parent = os.path.dirname(_real(path))
        peers = [d for d in discs if os.path.dirname(_real(d["path"])) == parent]
        if len(peers) == 1 and peers[0]["path"] == disc["path"]:
            return 1
    return 0


def _resolve_slots(entry, items, saves, known):
    ids = set(_flat_ids(entry))
    bases = _unique(i for i in items if i["kind"] in ("disc", "iso"))
    discs = sorted((i for i in bases if i["title_id"] in ids),
                   key=lambda i: _disc_rank(i, entry.get("disc_version")), reverse=True)
    disc = next(iter(discs), None)
    title_id = disc["title_id"] if disc else None
    update_ids = {title_id} if disc else ids
    version = (entry.get("update") or {}).get("version")
    updates = _unique(i for i in items if i.get("title_id") in update_ids and
                      (i["kind"] in ("update_folder", "update_pkg") or
                       (i["kind"] == "psn" and (i["category"] == "GD" or
                                                (i["category"] is None and i["version"])))))
    updates.sort(key=lambda i: _update_rank(i, version), reverse=True)
    update = next(iter(updates), None)
    eboots = []
    for item in _unique(i for i in items if i["kind"] == "eboot"):
        association = _association(item["path"], disc, update, entry, bases)
        verdict = check_eboot(entry, item["path"], known, title_id, item["sha256"])
        if verdict.get("match", {}).get("game") == entry["id"] or association:
            rank = ({"ok": 2, "warn": 1, "fail": 0}[verdict["level"]], association)
            eboots.append((rank, dict(item, check=verdict)))
    eboots.sort(key=lambda candidate: candidate[0], reverse=True)
    saves = _unique(s for s in saves if s.get("title_id") in update_ids
                    or (not s.get("title_id") and s["dir"][:9].upper() in update_ids))
    candidates = {"disc": discs, "update": updates, "eboot": [i for _, i in eboots], "saves": saves}
    chosen = {slot: options[0] for slot, options in candidates.items() if options}
    return {
        "id": entry["id"], "title_id": title_id,
        "files": {slot: chosen[slot]["path"] if slot in chosen else None for slot in SLOTS},
        "sources": {slot: item.get("source") or ("iso" if item.get("kind") == "iso" else
                                               "pkg" if item.get("kind") == "update_pkg" else "folder")
                    for slot, item in chosen.items()},
        "candidates": candidates,
    }


def scan(paths, catalog=None, depth=DEFAULT_DEPTH, rpcs3=(), find=False):
    """Return one row per catalogue entry. Each slot's candidates are in preference order.

    Selected paths may need attention. For example, an update PKG is reported as a candidate
    even without an installed update. Always run install_check on the selected inputs before a build.
    """
    cat = load() if catalog is None else catalog
    paths = [os.path.abspath(p) for p in paths]
    installs = [{"path": _rpcs3_hint(p)} for p in rpcs3]
    for path in paths:
        candidate = _rpcs3_candidate(path, hinted=True)
        if candidate:
            installs.append(candidate)
    if find:
        installs.extend(find_rpcs3(paths + list(rpcs3)))
    installs = _unique(installs)
    excluded = [i["path"] for i in installs]
    items = discover(paths, depth, excluded)
    saves, outside = [], []
    for install in installs:
        result = scan_rpcs3(install["path"], cat, approved_roots=paths)
        items.extend(result["items"])
        saves.extend(dict(s, source="rpcs3") for s in result["saves"])
        outside.extend(result["outside"])
    known = eboot_index(cat)
    return [dict(_resolve_slots(entry, items, saves, known), outside=list(dict.fromkeys(outside)))
            for entry in cat["games"]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    scan_parser = sub.add_parser("scan", help="find player files without modifying them")
    scan_parser.add_argument("paths", nargs="*", metavar="FOLDER")
    scan_parser.add_argument("--rpcs3", action="append", default=[], metavar="FOLDER")
    scan_parser.add_argument("--find-rpcs3", action="store_true")
    scan_parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    scan_parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.depth < 0:
        scan_parser.error("--depth must be non-negative")
    if not (args.paths or args.rpcs3 or args.find_rpcs3):
        scan_parser.error("choose a folder or request RPCS3 discovery")
    rows = scan(args.paths, depth=args.depth, rpcs3=args.rpcs3, find=args.find_rpcs3)
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for row in rows:
            print(row["id"])
            for slot, path in row["files"].items():
                print(f"  {slot:<7} {path or 'missing'}")
            for path in row["outside"]:
                print(f"  Outside the chosen folders: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
