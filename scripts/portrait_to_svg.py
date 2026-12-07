#!/usr/bin/env python3
"""
Generate a high-definition fine white-pixel sketch -> complete portrait reveal
inside assets/hero-portrait.svg, covering the left-to-middle region and
blending smoothly into the dark environment.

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

HERO_SVG = Path(__file__).resolve().parent.parent / "assets" / "hero-portrait.svg"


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


def crop_portrait_frame(w: int, h: int, rows: list[bytearray]) -> tuple[int, int, list[bytearray]]:
    # Preserve full square/slightly vertical portrait with generous breathing room
    y0 = max(0, int(h * 0.01))
    y1 = h
    ch = y1 - y0
    cw = min(w, int(ch * (520 / 496)))
    x0 = max(0, (w - cw) // 2)
    cropped = [bytearray(rows[y][x0 * 3 : (x0 + cw) * 3]) for y in range(y0, y1)]
    return cw, ch, cropped


def build_fine_white_sketch_svg(
    cw: int, ch: int, rows: list[bytearray], cols: int = 64, r_count: int = 62
) -> tuple[str, str]:
    """
    Build an ultra-fine 64x62 white-pixel grid that sketches contours & highlights
    pixel by pixel like white ink on obsidian paper, then smoothly blooms into the
    complete high-res portrait.
    """
    fx, fy, fw, fh = 20.0, 12.0, 520.0, 496.0
    pw = fw / cols
    ph = fh / r_count

    lum = [[0.0] * cols for _ in range(r_count)]
    for r in range(r_count):
        sy0 = int(r * ch / r_count)
        sy1 = max(sy0 + 1, int((r + 1) * ch / r_count))
        for c in range(cols):
            sx0 = int(c * cw / cols)
            sx1 = max(sx0 + 1, int((c + 1) * cw / cols))
            sr = sg = sb = cnt = 0
            for yy in range(sy0, sy1):
                rb = rows[yy]
                for xx in range(sx0, sx1):
                    off = xx * 3
                    sr += rb[off]
                    sg += rb[off + 1]
                    sb += rb[off + 2]
                    cnt += 1
            rv, gv, bv = sr / cnt, sg / cnt, sb / cnt
            lum[r][c] = (0.299 * rv + 0.587 * gv + 0.114 * bv) / 255.0

    buckets = 72
    rects: list[str] = []
    for r in range(r_count):
        for c in range(cols):
            l = lum[r][c]
            gx = (lum[r][min(cols - 1, c + 1)] - lum[r][max(0, c - 1)]) * 0.5
            gy = (lum[min(r_count - 1, r + 1)][c] - lum[max(0, r - 1)][c]) * 0.5
            edge = math.hypot(gx, gy)

            # Ignore pure-black cutout background
            if l < 0.045 and edge < 0.04:
                continue

            ink_alpha = min(1.0, max(0.22, edge * 2.7 + l * 0.78))
            fill = "#FFFFFF" if edge > 0.08 or l > 0.48 else "#E7DCE0"

            contour_bias = 0.0 if edge > 0.07 else 0.30
            sweep = (r / r_count) * 0.52 + (c / cols) * 0.14 + contour_bias
            bucket = min(buckets - 1, max(0, int(sweep * (buckets - 1))))

            px = fx + c * pw + 0.45
            py = fy + r * ph + 0.45
            rw = max(1.2, pw - 0.9)
            rh = max(1.2, ph - 0.9)
            rects.append(
                f'<rect x="{px:.1f}" y="{py:.1f}" width="{rw:.2f}" height="{rh:.2f}" '
                f'rx="0.9" fill="{fill}" fill-opacity="{ink_alpha:.2f}" class="wp d{bucket}"/>'
            )

    css_lines = [
        ".wp { opacity: 0; animation: whiteSketch 11s ease-in-out infinite; }",
        "@keyframes whiteSketch {",
        "  0% { opacity: 0; }",
        "  7% { opacity: 1; }",
        "  42% { opacity: 1; }",
        "  54% { opacity: 0.08; }",
        "  88% { opacity: 0; }",
        "  100% { opacity: 0; }",
        "}",
    ]
    for b in range(buckets):
        delay = (b / (buckets - 1)) * 3.0
        css_lines.append(f".d{b} {{ animation-delay: {delay:.2f}s; }}")

    return "\n      ".join(css_lines), "\n      ".join(rects)


def embed_fine_white_portrait(image_path: Path) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Portrait image not found: {image_path}")

    png_bytes = to_png_bytes(image_path, size=512)
    w, h, rows = decode_png_rgb(png_bytes)
    cw, ch, cropped = crop_portrait_frame(w, h, rows)

    cropped_png = encode_png_rgb(cw, ch, cropped)
    data_uri = "data:image/png;base64," + base64.b64encode(cropped_png).decode("ascii")
    sketch_css, sketch_rects = build_fine_white_sketch_svg(cw, ch, cropped)

    svg = HERO_SVG.read_text(encoding="utf-8")

    svg = re.sub(
        r"/\* WHITE_PIXEL_CSS_START \*/.*?/\* WHITE_PIXEL_CSS_END \*/\s*",
        "",
        svg,
        flags=re.DOTALL,
    )
    svg = svg.replace(
        "</style>",
        f"/* WHITE_PIXEL_CSS_START */\n      {sketch_css}\n      /* WHITE_PIXEL_CSS_END */\n    </style>",
        1,
    )

    slot_block = f"""<!-- PORTRAIT_IMAGE_SLOT -->
      <!-- High-Res Complete Portrait (Blooms cleanly over white-pixel sketch) -->
      <image href="{data_uri}" x="20" y="12" width="520" height="496" preserveAspectRatio="xMidYMid slice" opacity="0">
        <animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.30;0.48;0.88;0.98" dur="11s" repeatCount="indefinite"/>
      </image>
      <!-- Ultra-Fine White-Pixel Paper Sketch Layer -->
      <g id="white-pixel-sketch">
        {sketch_rects}
      </g>"""

    pattern = re.compile(
        r"<!-- PORTRAIT_IMAGE_SLOT -->.*?(?=\s*</g>\s*<!-- RIGHT:)",
        re.DOTALL,
    )
    if not pattern.search(svg):
        raise RuntimeError("Could not locate PORTRAIT_IMAGE_SLOT in hero-portrait.svg")

    updated = pattern.sub(slot_block + "\n  ", svg, count=1)
    HERO_SVG.write_text(updated, encoding="utf-8")
    print(f"Embedded fine 64x62 white-pixel portrait ({cw}x{ch}) into {HERO_SVG}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/portrait_to_svg.py <path-to-portrait-image>")
        sys.exit(1)
    embed_fine_white_portrait(Path(sys.argv[1]))
