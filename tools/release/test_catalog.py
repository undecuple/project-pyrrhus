#!/usr/bin/env python3
"""Host-only tests for the Pyrrhus catalogue with synthetic metadata and files."""
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import warnings

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog
from input_check_fixtures import sfo_bytes
from iso_fixture import build_iso
from test_firstrun_check import make_dump, make_update, seg_elf, write_elf, write_sfo
from test_install_check import OKSYS, fc, ic, table

TITLE_ID = "BCUS98116"


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        fixture_warnings = warnings.catch_warnings()
        fixture_warnings.__enter__()
        self.addCleanup(fixture_warnings.__exit__, None, None, None)
        # The shared fixture writers use short-lived unclosed file objects.
        warnings.filterwarnings("ignore", category=ResourceWarning, module="test_firstrun_check")
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name).resolve()

    def scan(self, *paths, **kwargs):
        return catalog.scan(paths or [self.root], **kwargs)[0]

    def test_catalogue_matches_install_metadata(self):
        entry, = catalog.load()["games"]
        self.assertEqual(entry["title_ids"], {"disc": {"US": [TITLE_ID]}, "digital": {}})
        self.assertEqual(entry["disc_version"], "01.01")
        self.assertEqual(entry["update"]["version"], "01.29")
        hashes = json.loads(Path(catalog.HERE, "eboot_sha256.json").read_text(encoding="utf-8"))["entries"]
        release_rows = [record for record in hashes if record["title_id"] == TITLE_ID]
        self.assertEqual({r["app_ver"]: r["media"] for r in entry["eboots"]},
                         {"01.29": "update", "01.01": "disc"})
        self.assertEqual([{k: row[k] for k in original} for row, original in zip(entry["eboots"], release_rows)],
                         release_rows)

    def test_folder_prefers_complete_exact_version_and_same_title(self):
        make_dump(self.root / "00 wrong region", title_id="BCES00081")
        wrong_version = make_dump(self.root / "01 other printing", version="02.00")
        first = make_dump(self.root / "02 standalone")
        second = make_dump(self.root / "03 duplicate")
        make_update(self.root / "00 wrong region", title_id="BCES00081", elf_size=96)
        newer = make_update(self.root / "01 other update", app_ver="01.30", elf_size=96)
        incomplete = Path(self.root, "02 incomplete", TITLE_ID)
        write_sfo(incomplete / "PARAM.SFO", {"TITLE_ID": TITLE_ID, "CATEGORY": "GD", "APP_VER": "01.29"})
        update = make_update(self.root / "03 standalone update", elf_size=96)
        preferred = Path(update, "USRDIR", "EBOOT.elf")
        row = self.scan()
        self.assertEqual(row["files"], {"disc": first, "update": update, "eboot": str(preferred), "saves": None})
        self.assertEqual([d["path"] for d in row["candidates"]["disc"]], [first, second, wrong_version])
        self.assertEqual([u["path"] for u in row["candidates"]["update"]], [update, newer, str(incomplete)])
        self.assertEqual(row["candidates"]["update"][-1]["gap"], "USRDIR")
        self.assertEqual(row["candidates"]["eboot"][0]["check"]["tag"], "Unknown build")

    def test_iso_layout_and_earlier_incomplete_disc(self):
        incomplete = self.root / "00 incomplete" / "PS3_GAME"
        write_sfo(incomplete / "PARAM.SFO", {"TITLE_ID": TITLE_ID, "CATEGORY": "DG", "VERSION": "01.01"})
        image = self.root / "01 dump.iso"
        build_iso(image, {"PS3_GAME/PARAM.SFO": sfo_bytes(self.root),
                          "PS3_GAME/USRDIR/EBOOT.BIN": b"SCE\0"}, joliet=True)
        row = self.scan()
        self.assertEqual(row["files"]["disc"], str(image))
        self.assertEqual(row["sources"]["disc"], "iso")
        self.assertEqual(row["candidates"]["disc"][-1]["gap"], "USRDIR")
        self.assertEqual(self.scan(image)["files"]["disc"], str(image))

    def test_selected_paths_fit_the_existing_preflight(self):
        dump = Path(make_dump(self.root))
        with (dump / "PS3_GAME" / "USRDIR" / "EBOOT.BIN").open("r+b") as fixture:
            fixture.truncate(fc.DISC_EBOOT_BIN_SIZE)
        update = Path(make_update(self.root))
        hashes = table(self.root, update / "USRDIR" / "EBOOT.elf")
        files = self.scan()["files"]
        checks = ic.run(dump=files["disc"], update=files["update"], eboot=files["eboot"],
                        root=str(self.root / "Project Pyrrhus"), hashes=hashes, system=OKSYS, min_psarc=1024)
        self.assertEqual(ic.overall(checks), "ok", checks)

    def test_pkg_is_a_candidate_below_an_installed_update(self):
        pkg = self.root / "update-A0129-V0100.pkg"
        header = bytearray(0x80)
        header[:4] = b"\x7fPKG"
        struct.pack_into(">II", header, 8, 0x80, 1)
        content_id = b"UP0000-BCUS98116_00-SYNTHETICFIXTURE"
        header[0x30:0x30 + len(content_id)] = content_id
        pkg.write_bytes(header + struct.pack(">III", 2, 4, 4))
        row = self.scan()
        self.assertEqual(row["files"]["update"], str(pkg))
        self.assertEqual(row["sources"]["update"], "pkg")
        self.assertEqual(row["candidates"]["update"][0]["version"], "01.29")
        update = make_update(self.root, elf_size=96)
        self.assertEqual(self.scan()["files"]["update"], update)
        pkg.write_bytes(header + struct.pack(">II", 2, 4))
        self.assertIsNone(catalog.pkg_header(pkg)["content_type"])

    def test_eboot_fingerprints_outweigh_folder_association(self):
        make_dump(self.root)
        update = make_update(self.root, elf_size=96)
        known = self.root / "elsewhere" / "known.elf"
        seg_elf(known, [(1, 0x10000, 0, b"synthetic", 16)])
        repacked = known.with_name("repacked.elf")
        seg_elf(repacked, [(1, 0x10000, 0, b"synthetic", 16)], tail=b"synthetic trailer")
        disc = known.with_name("old-disc.elf")
        write_elf(disc, 87)
        encrypted = Path(update, "USRDIR", "encrypted.elf")
        encrypted.write_bytes(b"SCE\0")
        cat = catalog.load()
        tested, old = cat["games"][0]["eboots"]
        tested.update(sha256=catalog._sha256(known), segment_sha256=catalog.segment_sha256(known))
        old["sha256"] = catalog._sha256(disc)
        row = self.scan(catalog=cat)
        self.assertEqual(row["files"]["eboot"], str(known))
        verdicts = {Path(c["path"]).name: c["check"] for c in row["candidates"]["eboot"]}
        self.assertEqual(verdicts["known.elf"]["match"]["via"], "sha256")
        self.assertEqual(verdicts["repacked.elf"]["match"]["via"], "segments")
        self.assertEqual(verdicts["old-disc.elf"]["level"], "fail")
        self.assertEqual(verdicts["encrypted.elf"]["tag"], "Encrypted")
        self.assertEqual(verdicts["EBOOT.elf"]["level"], "warn")

    def test_rpcs3_picked_folder_save_ties_and_no_writes(self):
        emulator = self.root / "RPCS3"
        dump = make_dump(emulator)
        update = make_update(emulator, elf_size=96)
        (emulator / "games.yml").write_text(f'{TITLE_ID}: "$(EmulatorDir)dump"\n', encoding="utf-8")
        (emulator / "vfs.yml").write_text('/dev_hdd0/: "$(EmulatorDir)hdd0"\n', encoding="utf-8")
        savedata = emulator / "hdd0" / "home" / "00000001" / "savedata"
        first, second = (savedata / f"{TITLE_ID}-{suffix}" for suffix in ("A", "B"))
        for save in (first, second):
            write_sfo(save / "PARAM.SFO", {"TITLE_ID": TITLE_ID})
        write_sfo(savedata / f"{TITLE_ID}-C" / "PARAM.SFO", {"TITLE_ID": "BCES00081"})
        before = {p: p.read_bytes() for p in emulator.rglob("*") if p.is_file()}
        row = self.scan(emulator)
        self.assertEqual(row["files"], {"disc": dump, "update": update,
                         "eboot": str(Path(update, "USRDIR", "EBOOT.elf")), "saves": str(first)})
        self.assertEqual(set(row["sources"].values()), {"rpcs3"})
        self.assertEqual([s["path"] for s in row["candidates"]["saves"]], [str(first), str(second)])
        xdg = self.root / "xdg"
        self.assertEqual(catalog.find_rpcs3(env={"XDG_CONFIG_HOME": str(xdg)}), [])
        found = xdg / "rpcs3"
        found.mkdir(parents=True)
        self.assertEqual(catalog.find_rpcs3(env={"XDG_CONFIG_HOME": str(xdg)})[0]["path"], str(found))
        self.assertEqual({p: p.read_bytes() for p in emulator.rglob("*") if p.is_file()}, before)

    def test_rpc_config_external_paths_require_an_explicit_root(self):
        emulator = self.root / "RPCS3"
        emulator.mkdir()
        inputs = self.root / "player-files"
        dump = make_dump(inputs)
        update = make_update(inputs, elf_size=96)
        (emulator / "games.yml").write_text(f"{TITLE_ID}: ../player-files/dump\n", encoding="utf-8")
        (emulator / "vfs.yml").write_text("/dev_hdd0/: ../player-files/hdd0\n", encoding="utf-8")
        blocked = self.scan(emulator)
        self.assertIsNone(blocked["files"]["disc"])
        self.assertIsNone(blocked["files"]["update"])
        self.assertCountEqual(blocked["outside"], [dump, str(inputs / "hdd0")])
        approved = self.scan(emulator, inputs)
        self.assertEqual(approved["files"]["disc"], dump)
        self.assertEqual(approved["files"]["update"], update)
        self.assertEqual(approved["outside"], [])

    @unittest.skipUnless(os.name == "posix", "requires permission to create symlinks")
    def test_discover_rejects_external_symlinks_and_exdata_aliases(self):
        pick = self.root / "picked"
        pick.mkdir()
        dump = make_dump(self.root / "outside")
        (pick / "linked").symlink_to(dump, target_is_directory=True)
        other = make_dump(pick / "exdata")
        (pick / "linked-exdata").symlink_to(other, target_is_directory=True)
        self.assertIsNone(self.scan(pick)["files"]["disc"])

    def test_cli_json_reports_all_slots(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(catalog.main(["scan", str(self.root), "--json"]), 0)
        row, = json.loads(stdout.getvalue())
        self.assertEqual(row["files"], dict.fromkeys(catalog.SLOTS))
        self.assertEqual(row["outside"], [])


if __name__ == "__main__":
    unittest.main()
