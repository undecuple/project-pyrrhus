#!/usr/bin/env python3
"""Host test for tools/release/installer_art.py (from Project Helghast; no game data, no work/, no network): renders with Pillow's built-in
font into a temp folder, then checks the image sizes Inno expects, the icon sizes and entry kinds, the site palette
in the pixels, determinism (two renders, same bytes), --check (passes fresh; fails on an edited image, a manifest
from another generator, a palette colour gone from the stylesheet, a missing file), that stand-in fonts never write
into installer/art, and --fetch-fonts' pin check with a fake opener. The GitHub cover images (public/assets): social
preview 1280x640 opaque, under 1 MB, nothing but ground outside the 40 px safe margin; banner 1280x320 + 2560x640
RGBA with transparent chamfers and an opaque body, under the banner limit; size limits enforced; --check covers them.
The launcher-hub drafts (tools/release/hub_art.py --hub) and the published set (--publish/--check): hub_checks, publish_checks. SKIP without Pillow. Exit 0 = PASS.

    python3 tools/release/test_installer_art.py
"""
import contextlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import installer_art as art  # noqa: E402

FAILS = []


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def quiet(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = fn(*a)
    return rc, buf.getvalue()


def near(c, ref, tol=40):
    return all(abs(a - b) <= tol for a, b in zip(c, ref))


def hub_checks(tmp, nofonts, Image):
    """tools/release/hub_art.py --hub (launcher-hub drafts): slot sizes and modes, the logo's transparency, the
    "unofficial" tag drawn where the grid puts it, the grid inside each slot's safe area, the icon still showing the
    palette at 64 px, determinism, hub.json, and no writes into installer/art or public/."""
    import hub_art as hub
    hd = tmp / "hub"
    base = ["--hub", str(hd), "--stand-in-fonts", "--fonts", str(nofonts), "--sheet", str(tmp / "hub-sheet.png")]
    rc, msg = quiet(hub.main, base)
    check(rc == 0, f"hub: render with stand-in fonts {msg.strip().splitlines()[-1][:120] if msg.strip() else msg}")
    check(hub.HUB_SIZES == {"cover.png": (600, 900), "backdrop.png": (1920, 620), "logo.png": (1600, 240),
                            "icon.png": (512, 512)}, "hub: the four slot sizes (cover 600x900, backdrop >= 1920x620, "
                                                    "icon 512)")
    for v in hub.VARIANT_NAMES:
        got = sorted(p.name for p in (hd / v).iterdir())
        check(got == sorted(hub.HUB_SIZES), f"hub {v}: four files {got}")
        for name, size in hub.HUB_SIZES.items():
            im = Image.open(hd / v / name)
            want = "RGBA" if name == "logo.png" else "RGB"
            check(im.size == size and im.mode == want, f"hub {v}/{name} {im.size} {im.mode}")
        lg = Image.open(hd / v / "logo.png")
        a = lg.getchannel("A")
        w, h = lg.size
        check(all(a.getpixel(p) == 0 for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 2)))
              and a.getextrema()[1] == 255 and a.histogram()[0] > w * h // 2,
              f"hub {v}: logo transparent around the wordmark, opaque letters")
        for slot in ("cover.png", "backdrop.png"):
            im = Image.open(hd / v / slot).convert("RGB")
            tx, ty, tcap = hub.GRID[slot]["tag"]
            box = im.crop((tx, ty, tx + 6 * tcap, ty + tcap))
            check(any(near(c, art.rgb("orange"), 12) for _, c in box.getcolors(1 << 16)),
                  f"hub {v}/{slot}: the '{hub.UNOFFICIAL}' tag at {tx},{ty}")
        ic = Image.open(hd / v / "icon.png").resize((64, 64), Image.Resampling.LANCZOS).convert("RGB")
        cols = [c for _, c in ic.getcolors(1 << 16)]
        lum = [sum(c) / 3 for c in cols]
        check(max(lum) - min(lum) > 150 and any(near(c, art.rgb("orange"), 40) for c in cols)
              and any(c[2] > c[0] + 30 and sum(c) > 450 for c in cols),
              f"hub {v}: icon at 64 px keeps dark ground, orange and arc blue (range {max(lum) - min(lum):.0f})")
    check(hub.UNOFFICIAL.lower().startswith("unofficial") and "killzone 2 pc port" == hub.TAGLINE.lower(),
          "hub: 'Unofficial fan project' and the plain 'Killzone 2 PC port' line")
    for slot in ("cover.png", "backdrop.png"):
        g, (W, H) = hub.GRID[slot], hub.HUB_SIZES[slot]
        x0, y0, x1, y1 = g["safe"]
        lx, ly, lw, lh = hub.logo_box(slot)
        inside = (x0 <= lx and lx + lw <= x1 and y0 <= ly and ly + lh <= y1 and y0 <= g["tag"][1]
                  and g["tagline"][0] + g["tagline"][1] <= y1 and g["band"][0] >= x0 and g["band"][2] <= x1
                  and 0 < x0 < x1 <= W and 0 < y0 < y1 <= H)
        check(inside, f"hub {slot}: tag, title box {lx, ly, lw, lh}, tagline and band inside the safe area {g['safe']}")
    man = json.loads((hd / "hub.json").read_text(encoding="utf-8"))
    check(all(man["variants"][v][n]["sha256"] == art.sha256((hd / v / n).read_bytes())
              for v in hub.VARIANT_NAMES for n in hub.HUB_SIZES) and man["stand_in_fonts"] is True,
          "hub: hub.json matches the files and says stand-in fonts")
    first = {p: p.read_bytes() for p in hd.rglob("*.png")}
    rc, _ = quiet(hub.main, base)
    check(rc == 0 and first == {p: p.read_bytes() for p in hd.rglob("*.png")}, "hub: same bytes on a re-run")
    check(Image.open(tmp / "hub-sheet.png").size[0] > 1000, "hub: contact sheet written")
    for bad in (art.OUT, art.PUB / "assets", art.OUT / "hub"):
        rc, _ = quiet(hub.main, ["--hub", str(bad), "--stand-in-fonts", "--fonts", str(nofonts)])
        check(rc == 2, f"hub: refuses to write into {bad.relative_to(art.ROOT)}")
    publish_checks(tmp, nofonts, Image, hub, hd)


def fail_closed_checks(tmp, nofonts, chk, main_fn, name, mpath, gen):
    """--check fails closed (review 2026-12-07): without --allow-skip, missing fonts, missing Pillow and library versions
    other than the manifest's are rc 1; with it a host without the fonts gets a hashes-only OK that says so; the
    generate path (`gen`, a stand-in render into the same folders) refuses a manifest from other versions unless
    --update-versions. `chk` is the --allow-skip check command."""
    strict = [a for a in chk if a != "--allow-skip"]
    good = mpath.read_bytes()
    rc, msg = quiet(main_fn, strict)
    check(rc == 1 and "fonts missing" in msg, f"{name}: --check without the fonts fails (no --allow-skip) {msg.strip()[:90]}")
    rc, msg = quiet(main_fn, chk)
    check(rc == 0 and "hashes only, render not compared" in msg and "fresh render identical" not in msg,
          f"{name}: --allow-skip without the fonts says hashes only {msg.strip()[:90]}")
    saved = sys.modules.get("PIL")
    sys.modules["PIL"] = None          # `import PIL` raises ImportError
    try:
        rc, msg = quiet(main_fn, strict)
        check(rc == 1 and "needs Pillow" in msg, f"{name}: --check without Pillow fails {msg.strip()[:90]}")
        rc, msg = quiet(main_fn, chk)
        check(rc == 0 and "SKIP" in msg, f"{name}: --check --allow-skip without Pillow skips {msg.strip()[:90]}")
    finally:
        if saved is None:
            sys.modules.pop("PIL", None)
        else:
            sys.modules["PIL"] = saved
    fake = tmp / "fakefonts"
    fake.mkdir(exist_ok=True)
    for fn in art.missing_fonts(fake):
        (fake / fn).write_bytes(b"not a font")
    strict_f = [str(fake) if a == str(nofonts) else a for a in strict]
    for key in art.VERSION_KEYS:
        m = json.loads(good)
        old = m[key]
        m[key] = "0.0.0-other"
        mpath.write_text(json.dumps(m), encoding="utf-8")
        rc, msg = quiet(main_fn, strict_f)
        check(rc == 1 and f"{key} {old} is not the '0.0.0-other'" in msg,
              f"{name}: --check refuses another {key} version, no byte compare skipped {msg.strip()[:100]}")
        rc, msg = quiet(main_fn, chk)
        check(rc == 0, f"{name}: a hashes-only --allow-skip run (no fonts) does not need the library versions")
    m = json.loads(good)
    del m["zlib"]
    mpath.write_text(json.dumps(m), encoding="utf-8")
    rc, msg = quiet(main_fn, strict_f)
    check(rc == 1 and "zlib" in msg, f"{name}: a manifest without zlib is refused")
    m = json.loads(good)
    m["pillow"] = "0.0.0-other"
    mpath.write_text(json.dumps(m), encoding="utf-8")
    rc, msg = quiet(main_fn, gen)
    check(rc == 1 and "pillow" in msg and json.loads(mpath.read_text())["pillow"] == "0.0.0-other",
          f"{name}: rendering refuses a manifest from another Pillow {msg.strip()[:90]}")
    rc, msg = quiet(main_fn, gen + ["--update-versions"])
    check(rc == 0 and json.loads(mpath.read_text())["pillow"] == art.versions()["pillow"],
          f"{name}: --update-versions renders and records the running versions {msg.strip()[:90]}")
    mpath.write_bytes(good)


def publish_checks(tmp, nofonts, Image, hub, hd):
    """hub_art.py --publish / --check: the published set (the chosen variant + the site's text-free backdrop 1x/2x),
    its manifest, and the committed set in public/assets/hub being current."""
    from PIL import ImageChops, ImageStat
    pd, mp = tmp / "pubhub", tmp / "hubman" / "hub.json"
    base = ["--stand-in-fonts", "--fonts", str(nofonts), "--public-out", str(pd), "--manifest", str(mp)]
    rc, msg = quiet(hub.main, ["--publish"] + base)
    check(rc == 0, f"publish: stand-in render {msg.strip().splitlines()[-1][:100] if msg.strip() else ''}")
    check(sorted(p.name for p in pd.iterdir()) == sorted(hub.PUBLISH) and hub.PUBLISH_VARIANT == "storm",
          f"publish: the storm set + backdrop-plain 1x/2x {sorted(p.name for p in pd.iterdir())}")
    for name, size in hub.PUBLISH.items():
        im = Image.open(pd / name)
        check(im.size == size and (pd / name).stat().st_size < hub.HUB_MAX_BYTES, f"publish: {name} {im.size}, under 2 MB")
    check(all((pd / n).read_bytes() == (hd / "storm" / n).read_bytes() for n in hub.HUB_SIZES),
          "publish: the four slots are the storm drafts, byte for byte")
    plain, full = Image.open(pd / "backdrop-plain.png").convert("RGB"), Image.open(pd / "backdrop.png").convert("RGB")
    tx, ty, tcap = hub.GRID["backdrop.png"]["tag"]
    box = (tx, ty, tx + 6 * tcap, ty + tcap)
    check(not any(near(c, art.rgb("orange"), 12) for _, c in plain.crop(box).getcolors(1 << 16))
          and any(near(c, art.rgb("orange"), 12) for _, c in full.crop(box).getcolors(1 << 16)),
          "publish: backdrop-plain has no tag where backdrop.png has it")
    x0 = round(0.45 * 1920)
    right = (x0, 0, 1920, 560)
    diff = ImageStat.Stat(ImageChops.difference(plain.crop(right), full.crop(right))).mean
    big = Image.open(pd / "backdrop-plain@2x.png").convert("RGB").resize((1920, 620), Image.Resampling.LANCZOS)
    d2 = ImageStat.Stat(ImageChops.difference(big, plain)).mean
    check(max(diff) < 1.0 and max(d2) < 8.0, f"publish: same scene without text (right side {max(diff):.2f}), 2x matches "
          f"1x scaled ({max(d2):.2f})")
    chk = ["--check", "--allow-skip", "--fonts", str(nofonts), "--public-out", str(pd), "--manifest", str(mp)]
    rc, msg = quiet(hub.main, chk)
    check(rc == 0 and "OK" in msg, f"publish --check passes fresh {msg.strip()[:80]}")
    keep = (pd / "icon.png").read_bytes()
    (pd / "icon.png").write_bytes(keep[:-1] + bytes([keep[-1] ^ 0xFF]))
    rc, msg = quiet(hub.main, chk)
    check(rc == 1 and "icon.png differs" in msg, "publish --check catches an edited image")
    (pd / "icon.png").unlink()
    rc, msg = quiet(hub.main, chk)
    check(rc == 1 and "icon.png missing" in msg, "publish --check catches a missing image")
    (pd / "icon.png").write_bytes(keep)
    man = json.loads(mp.read_text(encoding="utf-8"))
    good = mp.read_bytes()
    man["generator_sha256"] = "0" * 64
    mp.write_text(json.dumps(man), encoding="utf-8")
    rc, msg = quiet(hub.main, chk)
    check(rc == 1 and "another version of hub_art.py" in msg, "publish --check catches a stale generator")
    man = json.loads(good)
    del man["files"]["backdrop-plain@2x.png"]
    mp.write_text(json.dumps(man), encoding="utf-8")
    rc, msg = quiet(hub.main, chk)
    check(rc == 1 and "hub.json lists" in msg, "publish --check catches a file left out of the manifest")
    mp.write_bytes(good)
    rc, _ = quiet(hub.main, chk)
    check(rc == 0, "publish --check passes again after the restores")
    fail_closed_checks(tmp, nofonts, chk, hub.main, "hub.json", mp,
                       ["--publish", "--stand-in-fonts", "--fonts", str(nofonts), "--public-out", str(pd),
                        "--manifest", str(mp)])
    rc, _ = quiet(hub.main, ["--publish", "--stand-in-fonts", "--fonts", str(nofonts)])
    check(rc == 2, "publish: stand-in fonts refuse public/assets/hub and installer/art")
    if hub.HUB_MANIFEST.is_file():
        rc, msg = quiet(hub.main, ["--check", "--allow-skip", "--fonts", str(nofonts)])
        check(rc == 0, f"public/assets/hub --check {msg.strip()[:200]}")
    else:
        print("skip public/assets/hub not published yet")


def main():
    try:
        from PIL import Image
    except ImportError:
        print("test_installer_art: SKIP (no Pillow; run in the .#re shell)")
        return 0
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="kz2-art-"))
    try:
        out, pub, nofonts, css = tmp / "art", tmp / "pub", tmp / "fonts", tmp / "style.css"
        nofonts.mkdir()
        css.write_text(" ".join(art.PAL.values()) + "\n", encoding="utf-8")
        base = ["--stand-in-fonts", "--fonts", str(nofonts), "--css", str(css), "--out", str(out), "--public-out", str(pub)]
        rc, _ = quiet(art.main, base)
        check(rc == 0, "render with stand-in fonts")
        names = sorted(p.name for p in out.iterdir())
        check(len(names) == 12 and "art.json" in names, f"12 outputs {names}")
        for pct, size in art.WIZARD.items():
            im = Image.open(out / f"wizard-{pct}.bmp")
            check(im.size == size and im.mode == "RGB", f"wizard-{pct} {im.size} {im.mode}")
        for pct, size in art.HEADER.items():
            im = Image.open(out / f"header-{pct}.bmp")
            check(im.size == size, f"header-{pct} {im.size}")
        check((art.WIZARD[100], art.HEADER[100]) == ((164, 314), (55, 55)), "Inno 100 % sizes")
        for k in art.ICONS:
            ents = art.parse_ico((out / f"kz2-{k}.ico").read_bytes())
            check([e[0] for e in ents] == list(art.ICON_SIZES) and [e[2] for e in ents] == ["dib"] * 5 + ["png"],
                  f"{k}.ico entries {ents}")
            ico = Image.open(out / f"kz2-{k}.ico")
            check(set(ico.info.get("sizes", ())) >= {(16, 16), (256, 256)}, f"{k}.ico readable by Pillow")
        # the palette shows up: ground low in the panel, orange, arc blue and the bright corner brackets
        im = Image.open(out / "wizard-200.bmp").convert("RGB")
        cols = {c for _, c in im.getcolors(1 << 20)}
        check(near(im.getpixel((im.size[0] // 2, int(im.size[1] * 0.72))), art.rgb("bg"), 12), "ground colour low in the panel")
        for name in ("orange", "arc-hi", "orange-hi", "arc"):
            check(any(near(c, art.rgb(name), 12) for c in cols), f"wizard has {name} {art.PAL[name]}")
        ico = Image.open(out / "kz2-launcher.ico")
        ico.size = (256, 256)
        px = ico.convert("RGBA")
        check(px.getpixel((255, 0))[3] == 0 and px.getpixel((128, 128))[3] == 255, "icon chamfer transparent, body opaque")
        # the GitHub cover images
        check(sorted(p.name for p in pub.iterdir()) == ["banner.png", "banner@2x.png", "social-preview.png"],
              "public/assets: social preview + banner 1x/2x")
        sp = Image.open(pub / "social-preview.png")
        check(sp.size == (1280, 640) and sp.mode == "RGB", f"social preview {sp.size} {sp.mode} (opaque)")
        nbytes = (pub / "social-preview.png").stat().st_size
        check(nbytes < art.SOCIAL_MAX_BYTES == 1 << 20, f"social preview under GitHub's 1 MB ({nbytes} B)")
        M, (W, H) = art.SOCIAL_SAFE, sp.size
        px = sp.load()
        stray = [(x, y) for y in range(H) for x in range(W)
                 if (x < M or y < M or x >= W - M or y >= H - M) and any(v > g + 14 for v, g in zip(px[x, y], art.rgb("glow")))]
        check(M == 40 and not stray, f"nothing but the dark ground outside the 40 px safe margin {stray[:3]}")
        inside = {px[x, y] for y in range(M, H - M, 2) for x in range(M, W - M, 2)}
        for name in ("orange", "orange-hi", "arc-hi"):
            check(any(near(c, art.rgb(name), 12) for c in inside), f"social preview has {name}")
        for name, size in art.BANNER.items():
            b = Image.open(pub / name)
            nb = (pub / name).stat().st_size
            check(b.size == size and b.mode == "RGBA", f"{name} {b.size} {b.mode}")
            check(nb < art.BANNER_MAX_BYTES, f"{name} light ({nb} B < {art.BANNER_MAX_BYTES})")
            check(b.getpixel((size[0] - 1, 0))[3] == 0 and b.getpixel((0, size[1] - 1))[3] == 0
                  and b.getpixel((size[0] // 2, size[1] // 2))[3] == 255
                  and min(a for _, _, _, a in [b.getpixel((x, size[1] // 2)) for x in range(size[0])]) == 255,
                  f"{name}: chamfers transparent, body opaque (same on light and dark pages)")
        check(art.BANNER["banner@2x.png"] == tuple(2 * v for v in art.BANNER["banner.png"]), "banner@2x is 2x")
        big = {"social-preview.png": (b"x" * art.SOCIAL_MAX_BYTES, (1, 1)), "banner.png": (b"x" * 10, (1, 1)),
               "banner@2x.png": (b"x" * art.BANNER_MAX_BYTES, (1, 1))}
        sz = art.size_problems(big)
        check(len(sz) == 2 and "social-preview.png" in sz[0] and "banner@2x.png" in " ".join(sz),
              f"size limits refuse 1 MB previews and heavy banners {sz}")
        # determinism
        def snap():
            return {p.relative_to(tmp).as_posix(): p.read_bytes() for d in (out, pub) for p in d.iterdir()}
        first = snap()
        first = {k.split("/", 1)[1]: v for k, v in first.items()}
        rc, _ = quiet(art.main, base)
        check(rc == 0 and first == {k.split("/", 1)[1]: v for k, v in snap().items()}, "same bytes on a re-run")
        # --check
        chk = ["--check", "--allow-skip", "--fonts", str(nofonts), "--css", str(css), "--out", str(out),
               "--public-out", str(pub)]
        rc, msg = quiet(art.main, chk)
        check(rc == 0 and "OK" in msg, f"--check fresh passes {msg.strip()}")
        p = out / "header-150.bmp"
        b = bytearray(p.read_bytes())
        b[-1] ^= 0xFF
        p.write_bytes(bytes(b))
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "header-150.bmp differs" in msg, "--check catches an edited image")
        p.write_bytes(first["header-150.bmp"])
        m = json.loads((out / "art.json").read_text(encoding="utf-8"))
        m["generator_sha256"] = "0" * 64
        (out / "art.json").write_text(json.dumps(m), encoding="utf-8")
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "another version" in msg, "--check catches a stale generator")
        (out / "art.json").write_bytes(first["art.json"])
        (out / "kz2-setup.ico").unlink()
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "kz2-setup.ico missing" in msg, "--check catches a missing icon")
        (out / "kz2-setup.ico").write_bytes(first["kz2-setup.ico"])
        p = pub / "banner.png"
        p.write_bytes(first["banner.png"][:-1] + bytes([first["banner.png"][-1] ^ 0xFF]))
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "banner.png differs" in msg, "--check catches an edited banner")
        p.unlink()
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "banner.png missing" in msg, "--check catches a missing banner")
        p.write_bytes(first["banner.png"])
        m = json.loads(first["art.json"])
        m["public_files"]["social-preview.png"]["bytes"] = art.SOCIAL_MAX_BYTES
        (out / "art.json").write_text(json.dumps(m), encoding="utf-8")
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "social-preview.png is" in msg, "--check catches a preview over GitHub's limit")
        del m["public_files"]["banner@2x.png"]
        m["public_files"]["social-preview.png"]["bytes"] = 1
        (out / "art.json").write_text(json.dumps(m), encoding="utf-8")
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "lists public" in msg, "--check catches a cover image left out of art.json")
        (out / "art.json").write_bytes(first["art.json"])
        rc, msg = quiet(art.main, chk)
        check(rc == 0, f"--check passes again after the restores {msg.strip()[:120]}")
        fail_closed_checks(tmp, nofonts, chk, art.main, "art.json", out / "art.json",
                           ["--stand-in-fonts", "--fonts", str(nofonts), "--css", str(css), "--out", str(out),
                            "--public-out", str(pub)])
        css.write_text(css.read_text().replace(art.PAL["arc"], "#123456"), encoding="utf-8")
        rc, msg = quiet(art.main, chk)
        check(rc == 1 and "arc" in msg, "--check catches a palette colour gone from the stylesheet")
        rc, _ = quiet(art.main, ["--stand-in-fonts", "--fonts", str(nofonts)])
        check(rc == 2, "stand-in fonts refuse installer/art")
        rc, _ = quiet(art.main, ["--stand-in-fonts", "--fonts", str(nofonts), "--css", str(css), "--out", str(tmp / "y")])
        check(rc == 2 and not (tmp / "y").exists(), "stand-in fonts refuse public/assets")
        rc, msg = quiet(art.main, ["--fonts", str(nofonts), "--css", str(art.CSS), "--out", str(tmp / "x"),
                                   "--public-out", str(tmp / "xp")])
        check(rc == 1 and "--fetch-fonts" in msg, "real render without fonts says how to get them")

        # --fetch-fonts with a fake opener: writes the fonts + OFL texts; a changed upstream font is refused
        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        seen = []

        def opener(url, timeout):
            seen.append(url)
            return Resp(url.rsplit("/", 1)[1].encode())
        got = art.fetch_fonts(tmp / "f", {}, opener)
        check(all(u.startswith("https://raw.githubusercontent.com/google/fonts/main/ofl/") for u in seen)
              and len(seen) == 3 and set(got) == {fn for _, fn in art.FONT_FILES.values()}
              and (tmp / "f" / "OFL-rajdhani.txt").is_file() and not art.missing_fonts(tmp / "f"),
              f"fetch: Google's repo only, 2 fonts + 1 licence (Rajdhani only) {len(seen)}")
        try:
            art.fetch_fonts(tmp / "f", {"Rajdhani-Bold.ttf": "0" * 64}, opener)
            check(False, "fetch refuses a font that differs from its pin")
        except ValueError:
            check(True, "fetch refuses a font that differs from its pin")
        hub_checks(tmp, nofonts, Image)
        # the committed art, when present, is current (files vs art.json; no fonts needed)
        if (art.OUT / "art.json").is_file():
            rc, msg = quiet(art.main, ["--check", "--allow-skip", "--fonts", str(nofonts)])
            check(rc == 0, f"installer/art --check {msg.strip()[:200]}")
        else:
            print("skip installer/art not generated yet")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_installer_art:", "FAIL" if FAILS else "PASS")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
