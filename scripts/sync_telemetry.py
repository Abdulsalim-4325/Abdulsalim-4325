#!/usr/bin/env python3
"""
Fetch live telemetry from GitHub GraphQL/REST, LeetCode GraphQL, and GeeksforGeeks,
and render 5 blending Wine-Red & Obsidian Glassmorphic SVG charts in assets/charts/.

Generates:
- assets/charts/contribution-snake.svg  (1200x245 red-square GitHub grid with snake-fill transition)
- assets/charts/github-stats.svg        (580x250 GitHub metrics & streak)
- assets/charts/top-langs.svg           (580x250 language distribution donut + bars)
- assets/charts/leetcode-card.svg       (580x250 LeetCode solved & activity)
- assets/charts/gfg-card.svg            (580x250 GeeksforGeeks coding score & solved)
"""

import json
import math
import os
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

GITHUB_USER = os.getenv("GITHUB_USERNAME", "Abdulsalim-4325")
LEETCODE_USER = os.getenv("LEETCODE_USERNAME", "Abdul_salim_4325")
GFG_USER = os.getenv("GFG_USERNAME", "abdulsalin8z9")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "").strip()

ROOT = Path(__file__).resolve().parent.parent
CHARTS_DIR = ROOT / "assets" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def fetch_text(url: str, data: bytes | None = None, headers: dict | None = None) -> str:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")


def fetch_json(url: str, data: bytes | None = None, headers: dict | None = None) -> dict:
    return json.loads(fetch_text(url, data=data, headers=headers))


def get_github_graphql_token() -> str:
    if GITHUB_TOKEN:
        return GITHUB_TOKEN
    try:
        import subprocess

        out = subprocess.check_output(
            ["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL
        ).strip()
        if out:
            return out
    except Exception:
        pass
    return ""


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    longest = 0
    running = 0
    for d in days:
        if d["contributionCount"] > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    current = 0
    rev = list(reversed(days))
    start_idx = 1 if rev and rev[0]["contributionCount"] == 0 else 0
    for d in rev[start_idx:]:
        if d["contributionCount"] > 0:
            current += 1
        else:
            break
    return current, longest


def get_github_data() -> dict:
    token = get_github_graphql_token()
    if token:
        query = """
        query($login: String!) {
          user(login: $login) {
            repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
              totalCount
              nodes {
                stargazerCount
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges { size node { name } }
                }
              }
            }
            followers { totalCount }
            pullRequests { totalCount }
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays { date contributionCount }
                }
              }
            }
          }
        }
        """
        payload = json.dumps({"query": query, "variables": {"login": GITHUB_USER}}).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "AbdulSalim-Telemetry",
        }
        res = fetch_json("https://api.github.com/graphql", data=payload, headers=headers)
        if res.get("errors"):
            raise RuntimeError(f"GitHub GraphQL errors: {res['errors']}")
        user = (res.get("data") or {}).get("user")
        if not user:
            raise RuntimeError(f"GitHub GraphQL returned no user for '{GITHUB_USER}'")

        repos = user["repositories"]
        lang_bytes: dict[str, int] = {}
        stars = 0
        for node in repos["nodes"]:
            stars += int(node.get("stargazerCount", 0))
            for edge in node["languages"]["edges"]:
                name = edge["node"]["name"]
                lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"])

        cal = user["contributionsCollection"]["contributionCalendar"]
        weeks = cal["weeks"]
        days = [d for w in weeks for d in w["contributionDays"]]
        cur_streak, max_streak = compute_streaks(days)
        commits = int(user["contributionsCollection"]["totalCommitContributions"]) + int(
            user["contributionsCollection"]["restrictedContributionsCount"]
        )
        return {
            "repos": int(repos["totalCount"]),
            "stars": stars,
            "followers": int(user["followers"]["totalCount"]),
            "prs": int(user["pullRequests"]["totalCount"]),
            "commits": commits,
            "total_contribs": int(cal["totalContributions"]),
            "cur_streak": cur_streak,
            "max_streak": max_streak,
            "weeks": weeks,
            "langs": sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True),
        }

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AbdulSalim-Telemetry"}
    user = fetch_json(f"https://api.github.com/users/{GITHUB_USER}", headers=headers)
    repos = fetch_json(
        f"https://api.github.com/users/{GITHUB_USER}/repos?per_page=100&type=owner",
        headers=headers,
    )
    lang_bytes = {}
    stars = 0
    for r in repos:
        if r.get("fork"):
            continue
        stars += int(r.get("stargazers_count", 0))
        if r.get("language"):
            lang_bytes[r["language"]] = lang_bytes.get(r["language"], 0) + max(
                1, int(r.get("size", 1))
            )
    return {
        "repos": int(user.get("public_repos", 0)),
        "stars": stars,
        "followers": int(user.get("followers", 0)),
        "prs": 0,
        "commits": 0,
        "total_contribs": 0,
        "cur_streak": 0,
        "max_streak": 0,
        "weeks": [],
        "langs": sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True),
    }


def get_leetcode_data() -> dict:
    query = {
        "query": """
        query userStats($username: String!) {
          matchedUser(username: $username) {
            profile { ranking }
            submissionCalendar
            submitStatsGlobal {
              acSubmissionNum { difficulty count }
            }
          }
        }
        """,
        "variables": {"username": LEETCODE_USER},
    }
    payload = json.dumps(query).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "AbdulSalim-Telemetry",
        "Referer": "https://leetcode.com",
    }
    res = fetch_json("https://leetcode.com/graphql", data=payload, headers=headers)
    matched = (res.get("data") or {}).get("matchedUser") or {}
    if not matched:
        raise RuntimeError(f"LeetCode returned no user for '{LEETCODE_USER}'")
    ac_list = (matched.get("submitStatsGlobal") or {}).get("acSubmissionNum") or []
    counts = {item["difficulty"]: int(item["count"]) for item in ac_list}
    cal = json.loads(matched.get("submissionCalendar") or "{}")
    recent = [int(v) for _, v in sorted(cal.items(), key=lambda kv: int(kv[0]))][-20:]
    return {
        "total": counts.get("All", 0),
        "easy": counts.get("Easy", 0),
        "medium": counts.get("Medium", 0),
        "hard": counts.get("Hard", 0),
        "ranking": (matched.get("profile") or {}).get("ranking", "—"),
        "recent": recent,
    }


def get_gfg_data() -> dict:
    svg_text = fetch_text(
        f"https://gfgstatscard.vercel.app/?username={GFG_USER}&theme=dark",
        headers={"User-Agent": "AbdulSalim-Telemetry"},
    )
    tokens = [t.strip() for t in re.findall(r">([^<]+)<", svg_text) if t.strip()]

    def after(label: str, default: str = "0") -> str:
        for i, t in enumerate(tokens):
            if t.lower() == label.lower() and i + 1 < len(tokens):
                return tokens[i + 1]
        return default

    streak = "—"
    for t in tokens:
        if "/" in t and any(ch.isdigit() for ch in t):
            streak = t
            break

    return {
        "score": after("Coding Score", "0"),
        "solved": after("Problem Solved", "0"),
        "monthly": after("Monthly Coding Score", "0"),
        "streak": streak,
        "basic": after("Basic", "0"),
        "easy": after("Easy", "0"),
        "medium": after("Medium", "0"),
        "hard": after("Hard", "0"),
    }


BLEND_DEFS = """
    <radialGradient id="wineAura" cx="50%" cy="50%" r="62%">
      <stop offset="0%" stop-color="#8B0D24" stop-opacity="0.28"/>
      <stop offset="70%" stop-color="#22050D" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#050507" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="glass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.06"/>
      <stop offset="50%" stop-color="#14060A" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#4A0815" stop-opacity="0.24"/>
    </linearGradient>
    <linearGradient id="rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.20"/>
      <stop offset="50%" stop-color="#C41E3A" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.03"/>
    </linearGradient>
    <style>
      .mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
      .sans { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
    </style>
"""


def render_contribution_snake(gh: dict) -> str:
    weeks = gh.get("weeks", [])
    if not weeks:
        weeks = [{"contributionDays": [{"contributionCount": 0} for _ in range(7)]} for _ in range(53)]
    weeks = weeks[-53:]
    n_cols = len(weeks)

    cell = 16.5
    gap = 4.6
    step = cell + gap
    grid_w = n_cols * step - gap
    start_x = (1200.0 - grid_w) / 2.0
    start_y = 58.0

    def red_color(c: int) -> str:
        if c <= 0:
            return "#16090D"
        if c <= 2:
            return "#4A0815"
        if c <= 5:
            return "#8B0D24"
        if c <= 9:
            return "#C41E3A"
        return "#FF4D6D"

    snake_cells = []
    snake_pts = []
    for w_idx, w in enumerate(weeks):
        days = w["contributionDays"]
        day_indices = list(range(len(days))) if w_idx % 2 == 0 else list(reversed(range(len(days))))
        for d_idx in day_indices:
            cnt = int(days[d_idx]["contributionCount"])
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            snake_cells.append((x, y, red_color(cnt), cnt))
            snake_pts.append((x + cell / 2.0, y + cell / 2.0))

    total = max(1, len(snake_cells))
    dur = 11.0
    fill_dur = 7.4

    buckets = 90
    css_rules = [
        f".sq {{ opacity: 0.10; animation: snakeFill {dur:.1f}s ease-in-out infinite; }}",
        "@keyframes snakeFill {",
        "  0% { opacity: 0.10; transform: scale(0.80); filter: none; }",
        "  4% { opacity: 1; transform: scale(1.12); filter: url(#snakeGlow); }",
        "  10%, 78% { opacity: 1; transform: scale(1); filter: url(#snakeGlow); }",
        "  92%, 100% { opacity: 0.10; transform: scale(0.80); filter: none; }",
        "}",
    ]
    for b in range(buckets):
        delay = (b / (buckets - 1)) * fill_dur
        css_rules.append(f".sb{b} {{ animation-delay: {delay:.2f}s; }}")

    rects = []
    for i, (x, y, col, _) in enumerate(snake_cells):
        b = min(buckets - 1, int((i / total) * buckets))
        cx, cy = x + cell / 2.0, y + cell / 2.0
        rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="3.5" '
            f'fill="{col}" stroke="#2B0913" stroke-opacity="0.4" stroke-width="0.7" '
            f'style="transform-origin:{cx:.1f}px {cy:.1f}px" class="sq sb{b}"/>'
        )

    motion_path = f"M {snake_pts[0][0]:.1f},{snake_pts[0][1]:.1f} " + " ".join(
        f"L {px:.1f},{py:.1f}" for px, py in snake_pts[1:]
    )

    legend_colors = ["#16090D", "#4A0815", "#8B0D24", "#C41E3A", "#FF4D6D"]
    legend_rects = "".join(
        f'<rect x="{1045 + i * 18}" y="212" width="13" height="13" rx="3" fill="{c}"/>'
        for i, c in enumerate(legend_colors)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 245" width="1200" height="245" role="img" aria-label="GitHub Contributions Red Snake Graph">
  <defs>
    <linearGradient id="fadeX" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#000"/><stop offset="5%" stop-color="#fff"/><stop offset="95%" stop-color="#fff"/><stop offset="100%" stop-color="#000"/>
    </linearGradient>
    <mask id="blend"><rect width="1200" height="245" fill="url(#fadeX)"/></mask>
    {BLEND_DEFS}
    <filter id="snakeGlow" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="5" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="snakeGlowStrong" x="-200%" y="-200%" width="500%" height="500%">
      <feGaussianBlur stdDeviation="9" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .mono {{ font-family: 'JetBrains Mono', ui-monospace, monospace; }}
      {chr(10).join("      " + r for r in css_rules)}
    </style>
  </defs>

  <g mask="url(#blend)">
    <rect width="1200" height="245" fill="url(#wineAura)"/>
    <rect x="18" y="8" width="1164" height="229" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1"/>
  </g>

  <text x="44" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">{gh["total_contribs"]} CONTRIBUTIONS IN THE LAST YEAR</text>
  <text x="1156" y="38" text-anchor="end" class="mono" font-size="11" fill="#D4C9CE">STREAK: {gh["cur_streak"]}d</text>

  <!-- Base subtle grid -->
  {chr(10).join("  " + r for r in rects)}

  <!-- Snake path -->
  <path id="snakePath" d="{motion_path}" fill="none"/>

  <!-- Glowing trail behind the snake head -->
  <circle r="14" fill="#C41E3A" fill-opacity="0.18" filter="url(#snakeGlowStrong)">
    <animateMotion dur="{fill_dur:.1f}s" repeatCount="indefinite" begin="1.0s">
      <mpath href="#snakePath"/>
    </animateMotion>
  </circle>
  <circle r="10" fill="#FF4D6D" fill-opacity="0.42" filter="url(#snakeGlow)">
    <animateMotion dur="{fill_dur:.1f}s" repeatCount="indefinite" begin="0.5s">
      <mpath href="#snakePath"/>
    </animateMotion>
  </circle>

  <!-- Snake head: bright glowing dot that lights up the squares as it glides -->
  <circle r="7" fill="#FF4D6D" filter="url(#snakeGlowStrong)">
    <animateMotion dur="{fill_dur:.1f}s" repeatCount="indefinite">
      <mpath href="#snakePath"/>
    </animateMotion>
  </circle>
  <circle r="3" fill="#FFFFFF">
    <animateMotion dur="{fill_dur:.1f}s" repeatCount="indefinite">
      <mpath href="#snakePath"/>
    </animateMotion>
  </circle>

  <text x="1004" y="222" class="mono" font-size="10" fill="#9E8F95">Less</text>
  {legend_rects}
  <text x="1142" y="222" class="mono" font-size="10" fill="#9E8F95">More</text>
</svg>
"""


def render_github_stats(gh: dict) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 250" width="580" height="250" role="img" aria-label="GitHub Metrics">
  <defs>{BLEND_DEFS}</defs>
  <rect width="580" height="250" fill="url(#wineAura)"/>
  <rect x="8" y="8" width="564" height="234" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">GITHUB</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{GITHUB_USER}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.25"/>

  <g transform="translate(28, 68)">
    <rect width="164" height="72" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.38"/>
    <text x="16" y="35" class="sans" font-size="27" font-weight="800" fill="#FFFFFF">{gh["total_contribs"]}</text>
    <text x="16" y="55" class="mono" font-size="10" fill="#FF8FA3">CONTRIBUTIONS</text>

    <rect x="180" width="164" height="72" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.38"/>
    <text x="196" y="35" class="sans" font-size="27" font-weight="800" fill="#FF4D6D">{gh["cur_streak"]}d</text>
    <text x="196" y="55" class="mono" font-size="10" fill="#D4C9CE">STREAK</text>

    <rect x="360" width="164" height="72" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.38"/>
    <text x="376" y="35" class="sans" font-size="27" font-weight="800" fill="#FFFFFF">{gh["repos"]}</text>
    <text x="376" y="55" class="mono" font-size="10" fill="#D4C9CE">REPOSITORIES</text>
  </g>

  <g transform="translate(28, 152)">
    <rect width="164" height="68" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.28"/>
    <text x="16" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["commits"]}</text>
    <text x="16" y="53" class="mono" font-size="10" fill="#B89DA4">COMMITS</text>

    <rect x="180" width="164" height="68" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.28"/>
    <text x="196" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["max_streak"]}d</text>
    <text x="196" y="53" class="mono" font-size="10" fill="#B89DA4">BEST STREAK</text>

    <rect x="360" width="164" height="68" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.28"/>
    <text x="376" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["prs"]}</text>
    <text x="376" y="53" class="mono" font-size="10" fill="#B89DA4">PULL REQUESTS</text>
  </g>
</svg>
"""


def render_top_langs(gh: dict) -> str:
    langs = gh.get("langs", [])[:6] or [("Java", 60), ("Python", 30), ("TypeScript", 10)]
    total = sum(v for _, v in langs) or 1
    palette = ["#FF4D6D", "#D11D3B", "#A6122D", "#7A0C22", "#540818", "#36050F"]

    cx, cy, r = 112.0, 146.0, 56.0
    circ = 2 * math.pi * r
    offset = 0.0
    donut_arcs = []
    bars = []
    for idx, (name, val) in enumerate(langs):
        pct = (val / total) * 100
        seg = (val / total) * circ
        col = palette[idx % len(palette)]
        donut_arcs.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="18" '
            f'stroke-dasharray="{seg:.2f} {circ:.2f}" stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += seg

        by = 70 + idx * 28
        bw = max(12, int((pct / 100.0) * 195))
        bars.append(
            f'<text x="220" y="{by + 11}" class="mono" font-size="11" fill="#F2EAED">{name}</text>'
            f'<rect x="318" y="{by + 2}" width="195" height="9" rx="4.5" fill="#240710"/>'
            f'<rect x="318" y="{by + 2}" width="{bw}" height="9" rx="4.5" fill="{col}"/>'
            f'<text x="552" y="{by + 11}" text-anchor="end" class="mono" font-size="10.5" fill="#FF8FA3">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 250" width="580" height="250" role="img" aria-label="Top Languages">
  <defs>{BLEND_DEFS}</defs>
  <rect width="580" height="250" fill="url(#wineAura)"/>
  <rect x="8" y="8" width="564" height="234" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">LANGUAGES</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.25"/>

  {"".join(donut_arcs)}
  {"".join(bars)}
</svg>
"""


def render_leetcode(lc: dict) -> str:
    total = max(int(lc.get("total", 0)), 1)
    easy_n = int(lc.get("easy", 0))
    med_n = int(lc.get("medium", 0))
    hard_n = int(lc.get("hard", 0))

    ew = max(10, int((easy_n / total) * 230))
    mw = max(10, int((med_n / total) * 230))
    hw = max(10, int((hard_n / total) * 230))

    recent = lc.get("recent") or [1, 2, 1, 3, 2, 4, 2, 1]
    rmax = max(recent + [1])
    spark_bars = []
    for i, val in enumerate(recent[-18:]):
        bh = max(4, int((val / rmax) * 28))
        bx = 28 + i * 16
        by = 226 - bh
        spark_bars.append(
            f'<rect x="{bx}" y="{by}" width="10" height="{bh}" rx="3" fill="#C41E3A" fill-opacity="0.82"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 250" width="580" height="250" role="img" aria-label="LeetCode Statistics">
  <defs>{BLEND_DEFS}</defs>
  <rect width="580" height="250" fill="url(#wineAura)"/>
  <rect x="8" y="8" width="564" height="234" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">LEETCODE</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{LEETCODE_USER} · #{lc.get("ranking", "—")}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.25"/>

  <rect x="28" y="70" width="146" height="106" rx="14" fill="#0E0508" fill-opacity="0.72" stroke="#FF4D6D" stroke-opacity="0.42"/>
  <text x="101" y="124" text-anchor="middle" class="sans" font-size="38" font-weight="800" fill="#FFFFFF">{lc.get("total", 0)}</text>
  <text x="101" y="150" text-anchor="middle" class="mono" font-size="10.5" fill="#FF8FA3">SOLVED</text>

  <g transform="translate(198, 76)">
    <text x="0" y="14" class="mono" font-size="11" fill="#F2EAED">EASY</text>
    <rect x="74" y="4" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="4" width="{min(230, ew)}" height="11" rx="5.5" fill="#8B0D24"/>
    <text x="354" y="14" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{easy_n}</text>

    <text x="0" y="52" class="mono" font-size="11" fill="#F2EAED">MEDIUM</text>
    <rect x="74" y="42" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="42" width="{min(230, mw)}" height="11" rx="5.5" fill="#D11D3B"/>
    <text x="354" y="52" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{med_n}</text>

    <text x="0" y="90" class="mono" font-size="11" fill="#F2EAED">HARD</text>
    <rect x="74" y="80" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="80" width="{min(230, hw)}" height="11" rx="5.5" fill="#FF4D6D"/>
    <text x="354" y="90" text-anchor="end" class="mono" font-size="11" fill="#FFFFFF">{hard_n}</text>
  </g>

  {"".join(spark_bars)}
</svg>
"""


def render_gfg(gfg: dict) -> str:
    solved_s = str(gfg.get("solved", "0"))
    easy_s = str(gfg.get("easy", "0"))
    med_s = str(gfg.get("medium", "0"))
    hard_s = str(gfg.get("hard", "0"))

    solved_num = max(1, int(solved_s) if solved_s.isdigit() else 1)
    easy_n = int(easy_s) if easy_s.isdigit() else 0
    med_n = int(med_s) if med_s.isdigit() else 0
    hard_n = int(hard_s) if hard_s.isdigit() else 0

    ew = max(10, int((easy_n / solved_num) * 230))
    mw = max(10, int((med_n / solved_num) * 230))
    hw = max(10, int((hard_n / solved_num) * 230))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 250" width="580" height="250" role="img" aria-label="GeeksforGeeks Statistics">
  <defs>{BLEND_DEFS}</defs>
  <rect width="580" height="250" fill="url(#wineAura)"/>
  <rect x="8" y="8" width="564" height="234" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">GEEKSFORGEEKS</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{GFG_USER} · {gfg.get("streak", "—")}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.25"/>

  <rect x="28" y="70" width="146" height="68" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#FF4D6D" stroke-opacity="0.42"/>
  <text x="101" y="106" text-anchor="middle" class="sans" font-size="27" font-weight="800" fill="#FFFFFF">{gfg.get("score", "0")}</text>
  <text x="101" y="125" text-anchor="middle" class="mono" font-size="9.5" fill="#FF8FA3">SCORE</text>

  <rect x="28" y="148" width="146" height="68" rx="12" fill="#0E0508" fill-opacity="0.72" stroke="#C41E3A" stroke-opacity="0.42"/>
  <text x="101" y="184" text-anchor="middle" class="sans" font-size="27" font-weight="800" fill="#FF4D6D">{solved_s}</text>
  <text x="101" y="203" text-anchor="middle" class="mono" font-size="9.5" fill="#D4C9CE">SOLVED</text>

  <g transform="translate(198, 80)">
    <text x="0" y="14" class="mono" font-size="11" fill="#F2EAED">EASY</text>
    <rect x="74" y="4" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="4" width="{min(230, ew)}" height="11" rx="5.5" fill="#8B0D24"/>
    <text x="354" y="14" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{easy_n}</text>

    <text x="0" y="54" class="mono" font-size="11" fill="#F2EAED">MEDIUM</text>
    <rect x="74" y="44" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="44" width="{min(230, mw)}" height="11" rx="5.5" fill="#D11D3B"/>
    <text x="354" y="54" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{med_n}</text>

    <text x="0" y="94" class="mono" font-size="11" fill="#F2EAED">HARD</text>
    <rect x="74" y="84" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="84" width="{min(230, hw)}" height="11" rx="5.5" fill="#FF4D6D"/>
    <text x="354" y="94" text-anchor="end" class="mono" font-size="11" fill="#FFFFFF">{hard_n}</text>
  </g>
</svg>
"""


def main() -> None:
    telemetry_path = CHARTS_DIR / "telemetry.json"
    prev = (
        json.loads(telemetry_path.read_text(encoding="utf-8"))
        if telemetry_path.exists()
        else {}
    )

    try:
        gh = get_github_data()
        (CHARTS_DIR / "contribution-snake.svg").write_text(
            render_contribution_snake(gh), encoding="utf-8"
        )
        (CHARTS_DIR / "github-stats.svg").write_text(
            render_github_stats(gh), encoding="utf-8"
        )
        (CHARTS_DIR / "top-langs.svg").write_text(
            render_top_langs(gh), encoding="utf-8"
        )
        print(f"GitHub OK: {gh['total_contribs']} contribs, {gh['repos']} repos")
        gh_out = {
            "repos": gh.get("repos", 0),
            "stars": gh.get("stars", 0),
            "followers": gh.get("followers", 0),
            "prs": gh.get("prs", 0),
            "commits": gh.get("commits", 0),
            "total_contribs": gh.get("total_contribs", 0),
            "cur_streak": gh.get("cur_streak", 0),
            "max_streak": gh.get("max_streak", 0),
            "langs": gh.get("langs", []),
        }
    except Exception as exc:
        print(f"GitHub fetch failed, keeping previous charts ({exc})")
        gh_out = prev.get("github", {})

    try:
        lc = get_leetcode_data()
        (CHARTS_DIR / "leetcode-card.svg").write_text(
            render_leetcode(lc), encoding="utf-8"
        )
        print(f"LeetCode OK: {lc['total']} solved")
    except Exception as exc:
        print(f"LeetCode fetch failed, keeping previous chart ({exc})")
        lc = prev.get("leetcode", {})

    try:
        gfg = get_gfg_data()
        if str(gfg.get("solved", "0")) == "0" and str(
            prev.get("gfg", {}).get("solved", "0")
        ) != "0":
            raise ValueError("GFG returned 0 solved; keeping previous chart")
        (CHARTS_DIR / "gfg-card.svg").write_text(render_gfg(gfg), encoding="utf-8")
        print(f"GFG OK: {gfg['solved']} solved")
    except Exception as exc:
        print(f"GFG fetch failed, keeping previous chart ({exc})")
        gfg = prev.get("gfg", {})
        if not gfg or str(gfg.get("solved", "0")) == "0":
            gfg = {
                "score": "647",
                "solved": "159",
                "monthly": "0",
                "streak": "95d",
                "basic": "0",
                "easy": "0",
                "medium": "0",
                "hard": "0",
            }
            (CHARTS_DIR / "gfg-card.svg").write_text(render_gfg(gfg), encoding="utf-8")

    telemetry = {
        "as_of": datetime.now(UTC).isoformat(),
        "github": gh_out,
        "leetcode": lc,
        "gfg": gfg,
    }
    telemetry_path.write_text(json.dumps(telemetry, indent=2), encoding="utf-8")
    print(f"Done. Telemetry written to {telemetry_path}")


if __name__ == "__main__":
    main()
