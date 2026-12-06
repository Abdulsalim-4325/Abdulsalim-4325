#!/usr/bin/env python3
"""
Generate a pixel-by-pixel bloom portrait transition in assets/hero-hud.svg
from any portrait image (JPG/PNG) using pure Python + glycin-thumbnailer.

Usage:
    python3 scripts/portrait_to_svg.py assets/portrait.jpg
"""

import base64
import math
import re
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERO_SVG = Path(__file__).resolve().parent.parent / "assets" / "hero-hud.svg"


def decode_png_rgb(png_bytes: bytes) -> tuple[int, int, list[bytearray]]:
    pos = 8
    w = h = bit = ctype = 0
    idat = bytearray()
    while pos < len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        chunk_type = png_bytes[pos + 4 : pos + 8]
        chunk = png_bytes[pos + 8 : pos + 8 + length]
        if chunk_type == b"IHDR":
            w, h, bit, ctype, _, _, _ = struct.unpack(">IIBBBBB", chunk)
        elif chunk_type == b"IDAT":
            idat.extend(chunk)
        elif chunk_type == b"IEND":
            break
        pos += 12 + length

    if bit != 8 or ctype not in (2, 6):
        raise ValueError(f"Unsupported PNG format: bit={bit}, color_type={ctype}")

    bpp = 3 if ctype == 2 else 4
    raw = zlib.decompress(bytes(idat))
    stride = w * bpp
    rows: list[bytearray] = []
    idx = 0

    def paeth(a: int, b: int, c: int) -> int:
        p = a + b - c
        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
        if pa <= pb and pa <= pc:
            return a
        return b if pb <= pc else c

    prev = bytearray(stride)
    for _ in range(h):
        flt = raw[idx]
        idx += 1
        scan = bytearray(raw[idx : idx + stride])
        idx += stride
        out = bytearray(stride)
        for x in range(stride):
            a = out[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if flt == 0:
                out[x] = scan[x]
            elif flt == 1:
                out[x] = (scan[x] + a) & 0xFF
            elif flt == 2:
                out[x] = (scan[x] + b) & 0xFF
            elif flt == 3:
                out[x] = (scan[x] + ((a + b) >> 1)) & 0xFF
            elif flt == 4:
                out[x] = (scan[x] + paeth(a, b, c)) & 0xFF
            else:
                raise ValueError(f"Unsupported PNG filter {flt}")
        if bpp == 4:
            rgb = bytearray()
            for x in range(0, stride, 4):
                rgb.extend(out[x : x + 3])
            rows.append(rgb)
        else:
            rows.append(out)
        prev = out

    return w, h, rows


def encode_png_rgb(w: int, h: int, rows: list[bytearray]) -> bytes:
    def chunk(ctype: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + ctype
            + data
            + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    for r in rows:
        raw.append(0)
        raw.extend(r)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def to_png_bytes(image_path: Path, size: int = 512) -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        subprocess.run(
            ["/usr/bin/glycin-thumbnailer", "-s", str(size), "-i", image_path.resolve().as_uri(), "-o", str(tmp_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return tmp_path.read_bytes()
    finally:
        tmp_path.unlink(missing_ok=True)


def crop_face_region(w: int, h: int, rows: list[bytearray]) -> tuple[int, int, list[bytearray]]:
    # Frame centered on hair, face, beard, and upper collar (218:326 ratio ~= 0.669)
    y0 = int(h * 0.31)
    y1 = int(h * 0.96)
    ch = y1 - y0
    cw = min(w - 1, int(ch * (218 / 326)))
    x0 = max(0, min(w - cw, int(w * 0.21)))
    cropped = [bytearray(rows[y][x0 * 3 : (x0 + cw) * 3]) for y in range(y0, y1)]
    return cw, ch, cropped


def build_pixel_bloom_svg(cw: int, ch: int, rows: list[bytearray], cols: int = 22, r_count: int = 33) -> str:
    fx, fy, fw, fh = 42.0, 42.0, 218.0, 326.0
    pw = fw / cols
    ph = fh / r_count

    # Center of bloom on face (around eyes / nose bridge)
    cx, cy = cols * 0.50, r_count * 0.42
    max_d = math.hypot(max(cx, cols - cx), max(cy, r_count - cy))

    rects = []
    for r in range(r_count):
        sy0 = int(r * ch / r_count)
        sy1 = max(sy0 + 1, int((r + 1) * ch / r_count))
        for c in range(cols):
            sx0 = int(c * cw / cols)
            sx1 = max(sx0 + 1, int((c + 1) * cw / cols))

            sr = sg = sb = cnt = 0
            for yy in range(sy0, sy1):
                row_b = rows[yy]
                for xx in range(sx0, sx1):
                    off = xx * 3
                    sr += row_b[off]
                    sg += row_b[off + 1]
                    sb += row_b[off + 2]
                    cnt += 1

            rv, gv, bv = sr // cnt, sg // cnt, sb // cnt
            # Subtle obsidian/wine ambient edge vignette so outer background blends into HUD
            d_norm = math.hypot(c - cx, (r - cy) * 0.85) / max_d
            vignette = max(0.32, 1.0 - max(0.0, d_norm - 0.52) * 1.15)
            rv = min(255, int(rv * vignette + (1 - vignette) * 42))
            gv = min(255, int(gv * vignette + (1 - vignette) * 8))
            bv = min(255, int(bv * vignette + (1 - vignette) * 16))
            color = f"#{rv:02x}{gv:02x}{bv:02x}"

            # Radial + spiral petal bloom timing (0s..2.2s stagger)
            angle = math.atan2(r - cy, c - cx)
            petal = 0.08 * math.sin(angle * 5.0 + d_norm * 4.0)
            delay = max(0.0, d_norm * 1.75 + petal)
            px = fx + c * pw
            py = fy + r * ph

            # Keyframe bucket (quantized to 20ms steps for compact CSS or inline SMIL)
            delay_s = f"{delay:.2f}s"
            rects.append(
                f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw + 0.45:.2f}" height="{ph + 0.45:.2f}" '
                f'fill="{color}" opacity="0">'
                f'<animate attributeName="opacity" values="0;1;1;0.92;0" keyTimes="0;0.12;0.52;0.82;1" '
                f'dur="9s" begin="{delay_s}" repeatCount="indefinite"/>'
                f"</rect>"
            )

    return "\n        ".join(rects)


def embed_pixel_bloom(image_path: Path) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Portrait image not found: {image_path}")

    png_bytes = to_png_bytes(image_path, size=512)
    w, h, rows = decode_png_rgb(png_bytes)
    cw, ch, cropped = crop_face_region(w, h, rows)

    cropped_png = encode_png_rgb(cw, ch, cropped)
    data_uri = "data:image/png;base64," + base64.b64encode(cropped_png).decode("ascii")
    pixel_grid_svg = build_pixel_bloom_svg(cw, ch, cropped)

    svg = HERO_SVG.read_text(encoding="utf-8")

    # Add subtle radial glass vignette gradient for portrait integration
    vignette_defs = """
    <radialGradient id="portraitVignette" cx="50%" cy="44%" r="62%">
      <stop offset="52%" stop-color="#050507" stop-opacity="0"/>
      <stop offset="88%" stop-color="#1E050C" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#070406" stop-opacity="0.92"/>
    </radialGradient>
    <radialGradient id="bloomCoreGlow" cx="50%" cy="42%" r="55%">
      <stop offset="0%" stop-color="#FF4D6D" stop-opacity="0.55"/>
      <stop offset="55%" stop-color="#C41E3A" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#050507" stop-opacity="0"/>
    </radialGradient>"""

    if 'id="portraitVignette"' not in svg:
        svg = svg.replace("</defs>", f"{vignette_defs}\n  </defs>", 1)

    slot_block = f"""<!-- PORTRAIT_IMAGE_SLOT -->
      <!-- Pixel-by-Pixel Bloom Layer (22x33 Face Matrix) -->
      <g id="pixel-bloom-grid">
        {pixel_grid_svg}
      </g>
      <!-- Full High-Res Face Bloom Reveal (crossfades cleanly after pixels bloom) -->
      <image href="{data_uri}" x="42" y="42" width="218" height="326" preserveAspectRatio="xMidYMid slice" opacity="0">
        <animate attributeName="opacity" values="0;0;0.96;0.96;0" keyTimes="0;0.24;0.42;0.74;0.92" dur="9s" repeatCount="indefinite"/>
      </image>
      <!-- Wine-Red & Obsidian Glass Vignette + Bloom Core Pulse -->
      <rect x="42" y="42" width="218" height="326" fill="url(#bloomCoreGlow)" opacity="0">
        <animate attributeName="opacity" values="0.7;0.15;0;0.25;0.7" keyTimes="0;0.25;0.5;0.82;1" dur="9s" repeatCount="indefinite"/>
      </rect>
      <rect x="42" y="42" width="218" height="326" fill="url(#portraitVignette)"/>"""

    # Replace the entire portrait inner group cleanly between PORTRAIT_IMAGE_SLOT and scanline-sweep
    pattern = re.compile(
        r"<!-- PORTRAIT_IMAGE_SLOT -->.*?(?=<!-- Continuous Wine-Red Laser Scan Sweep -->)",
        re.DOTALL,
    )
    if not pattern.search(svg):
        raise RuntimeError("Could not locate PORTRAIT_IMAGE_SLOT block in hero-hud.svg")

    updated = pattern.sub(slot_block + "\n\n      ", svg, count=1)
    HERO_SVG.write_text(updated, encoding="utf-8")
    print(f"Embedded pixel-by-pixel bloom portrait ({cw}x{ch} crop, 22x33 bloom grid) into {HERO_SVG}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/portrait_to_svg.py <path-to-portrait-image>")
        sys.exit(1)
    embed_pixel_bloom(Path(sys.argv[1]))
