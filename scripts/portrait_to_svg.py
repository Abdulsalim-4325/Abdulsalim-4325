#!/usr/bin/env python3
"""
Generate a white-pixel paper-sketch -> full-portrait bloom transition inside
assets/hero-hud.svg from a cutout portrait image.

Each non-background pixel is sketched in crisp white ink (like drawing pixel by
pixel on dark paper, prioritizing edges and facial contours first), then
transitions smoothly into the full portrait.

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
    # Frame 350x404 aspect ratio (~0.866) tightly around head, hair, face, and shoulders
    y0 = max(0, int(h * 0.02))
    y1 = h
    ch = y1 - y0
    cw = min(w, int(ch * (350 / 404)))
    x0 = max(0, (w - cw) // 2)
    cropped = [bytearray(rows[y][x0 * 3 : (x0 + cw) * 3]) for y in range(y0, y1)]
    return cw, ch, cropped


def build_white_pixel_sketch_svg(
    cw: int, ch: int, rows: list[bytearray], cols: int = 44, r_count: int = 50
) -> tuple[str, str]:
    """
    Build crisp white pixels that draw the portrait pixel by pixel like ink on paper,
    returning (css_delay_rules, rect_elements).
    """
    fx, fy, fw, fh = 30.0, 33.0, 350.0, 404.0
    pw = fw / cols
    ph = fh / r_count

    # Downsample grid luminance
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

    # Compute edge strength + paper-sketch order
    buckets = 56
    rects: list[str] = []
    for r in range(r_count):
        for c in range(cols):
            l = lum[r][c]
            gx = (lum[r][min(cols - 1, c + 1)] - lum[r][max(0, c - 1)]) * 0.5
            gy = (lum[min(r_count - 1, r + 1)][c] - lum[max(0, r - 1)][c]) * 0.5
            edge = math.hypot(gx, gy)

            # Skip pure-black cutout background so only subject is drawn
            if l < 0.055 and edge < 0.045:
                continue

            # White-ink sketch weight: edges & facial highlights shine bright white,
            # midtones & hair draw with finer stipple alpha like pencil/white ink on black paper
            ink_alpha = min(1.0, max(0.24, edge * 2.4 + l * 0.72))
            if edge > 0.10:
                fill = "#FFFFFF"
            elif l > 0.45:
                fill = "#F5EFF1"
            else:
                fill = "#D9CED2"

            # Drawing order: contour strokes first (top-to-bottom sweep), then shading fill
            contour_bias = 0.0 if edge > 0.08 else 0.34
            sweep = (r / r_count) * 0.48 + (c / cols) * 0.14 + contour_bias
            bucket = min(buckets - 1, max(0, int(sweep * (buckets - 1))))

            px = fx + c * pw + 0.4
            py = fy + r * ph + 0.4
            rw = max(1.5, pw - 0.85)
            rh = max(1.5, ph - 0.85)
            rects.append(
                f'<rect x="{px:.1f}" y="{py:.1f}" width="{rw:.2f}" height="{rh:.2f}" '
                f'rx="1.1" fill="{fill}" fill-opacity="{ink_alpha:.2f}" class="wp d{bucket}"/>'
            )

    css_lines = [
        ".wp { opacity: 0; animation: whiteSketch 10.5s ease-in-out infinite; }",
        "@keyframes whiteSketch {",
        "  0% { opacity: 0; }",
        "  8% { opacity: 1; }",
        "  44% { opacity: 1; }",
        "  56% { opacity: 0.12; }",
        "  86% { opacity: 0.05; }",
        "  96%, 100% { opacity: 0; }",
        "}",
    ]
    for b in range(buckets):
        delay = (b / (buckets - 1)) * 3.1
        css_lines.append(f".d{b} {{ animation-delay: {delay:.2f}s; }}")

    return "\n      ".join(css_lines), "\n        ".join(rects)


def embed_white_pixel_portrait(image_path: Path) -> None:
    if not image_path.exists():
        raise FileNotFoundError(f"Portrait image not found: {image_path}")

    png_bytes = to_png_bytes(image_path, size=512)
    w, h, rows = decode_png_rgb(png_bytes)
    cw, ch, cropped = crop_portrait_frame(w, h, rows)

    cropped_png = encode_png_rgb(cw, ch, cropped)
    data_uri = "data:image/png;base64," + base64.b64encode(cropped_png).decode("ascii")
    sketch_css, sketch_rects = build_white_pixel_sketch_svg(cw, ch, cropped)

    svg = HERO_SVG.read_text(encoding="utf-8")

    # Inject portrait gradient + sketch CSS
    vignette_defs = """
    <radialGradient id="portraitVignette" cx="50%" cy="46%" r="58%">
      <stop offset="60%" stop-color="#040406" stop-opacity="0"/>
      <stop offset="92%" stop-color="#1A050B" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#050304" stop-opacity="0.92"/>
    </radialGradient>
    <radialGradient id="wineRimBehind" cx="50%" cy="42%" r="52%">
      <stop offset="0%" stop-color="#C41E3A" stop-opacity="0.34"/>
      <stop offset="65%" stop-color="#5C0A18" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#040406" stop-opacity="0"/>
    </radialGradient>"""

    if 'id="portraitVignette"' not in svg:
        svg = svg.replace("</defs>", f"{vignette_defs}\n  </defs>", 1)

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
      <!-- Soft Wine-Red Rim Glow Behind Subject -->
      <rect x="30" y="33" width="350" height="404" fill="url(#wineRimBehind)"/>
      <!-- High-Res Portrait Transition Reveal -->
      <image href="{data_uri}" x="30" y="33" width="350" height="404" preserveAspectRatio="xMidYMid slice" opacity="0">
        <animate attributeName="opacity" values="0;0;0.98;0.98;0" keyTimes="0;0.34;0.54;0.86;0.97" dur="10.5s" repeatCount="indefinite"/>
      </image>
      <!-- White-Pixel Sketch Drawing Layer (Draws Pixel by Pixel on Paper) -->
      <g id="white-pixel-sketch">
        {sketch_rects}
      </g>
      <rect x="30" y="33" width="350" height="404" fill="url(#portraitVignette)"/>"""

    pattern = re.compile(
        r"<!-- PORTRAIT_IMAGE_SLOT -->.*?(?=\s*</g>\s*<!-- Minimal HUD Corner Reticles)",
        re.DOTALL,
    )
    if not pattern.search(svg):
        raise RuntimeError("Could not locate PORTRAIT_IMAGE_SLOT in hero-hud.svg")

    updated = pattern.sub(slot_block, svg, count=1)
    HERO_SVG.write_text(updated, encoding="utf-8")
    print(f"Embedded white-pixel paper-sketch transition ({cw}x{ch} crop, 44x50 grid) into {HERO_SVG}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/portrait_to_svg.py <path-to-portrait-image>")
        sys.exit(1)
    embed_white_pixel_portrait(Path(sys.argv[1]))
