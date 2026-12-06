#!/usr/bin/env python3
"""
Fetch live telemetry from GitHub GraphQL/REST, LeetCode GraphQL, and GeeksforGeeks,
and render 5 reliable Wine-Red & Obsidian Black Glassmorphic SVG charts in assets/charts/.

Generates:
  - assets/charts/activity-pulse.svg  (1200x310 full-width contribution pulse)
  - assets/charts/github-stats.svg    (580x270 GitHub metrics & streak)
  - assets/charts/top-langs.svg       (580x270 language byte distribution donut + bars)
  - assets/charts/leetcode-card.svg   (580x270 LeetCode solved & submission activity)
  - assets/charts/gfg-card.svg        (580x270 GeeksforGeeks coding score & solved breakdown)
"""

import json
import math
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

GITHUB_USER = os.getenv("GITHUB_USERNAME", "AbdulSalim-4325")
LEETCODE_USER = os.getenv("LEETCODE_USERNAME", "Abdul_salim_4325")
GFG_USER = os.getenv("GFG_USERNAME", "abdulsalin8z9")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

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
    # Try local gh CLI token if available outside sandbox
    try:
        import subprocess

        out = subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL).strip()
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
    # Count backwards from today (or yesterday if today has 0 so far)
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
            issues { totalCount }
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
        user = res["data"]["user"]
        repos = user["repositories"]
        lang_bytes: dict[str, int] = {}
        stars = 0
        for node in repos["nodes"]:
            stars += int(node.get("stargazerCount", 0))
            for edge in node["languages"]["edges"]:
                name = edge["node"]["name"]
                lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"])

        cal = user["contributionsCollection"]["contributionCalendar"]
        days = [d for w in cal["weeks"] for d in w["contributionDays"]]
        cur_streak, max_streak = compute_streaks(days)
        commits = int(user["contributionsCollection"]["totalCommitContributions"]) + int(
            user["contributionsCollection"]["restrictedContributionsCount"]
        )
        return {
            "repos": int(repos["totalCount"]),
            "stars": stars,
            "followers": int(user["followers"]["totalCount"]),
            "prs": int(user["pullRequests"]["totalCount"]),
            "issues": int(user["issues"]["totalCount"]),
            "commits": commits,
            "total_contribs": int(cal["totalContributions"]),
            "cur_streak": cur_streak,
            "max_streak": max_streak,
            "days": days,
            "langs": sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True),
        }

    # REST fallback if no token
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AbdulSalim-Telemetry"}
    user = fetch_json(f"https://api.github.com/users/{GITHUB_USER}", headers=headers)
    repos = fetch_json(f"https://api.github.com/users/{GITHUB_USER}/repos?per_page=100&type=owner", headers=headers)
    lang_bytes = {}
    stars = 0
    for r in repos:
        if r.get("fork"):
            continue
        stars += int(r.get("stargazers_count", 0))
        if r.get("language"):
            lang_bytes[r["language"]] = lang_bytes.get(r["language"], 0) + max(1, int(r.get("size", 1)))
    return {
        "repos": int(user.get("public_repos", 0)),
        "stars": stars,
        "followers": int(user.get("followers", 0)),
        "prs": 0,
        "issues": 0,
        "commits": 0,
        "total_contribs": 0,
        "cur_streak": 0,
        "max_streak": 0,
        "days": [],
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
    ac_list = (matched.get("submitStatsGlobal") or {}).get("acSubmissionNum") or []
    counts = {item["difficulty"]: int(item["count"]) for item in ac_list}

    cal_raw = matched.get("submissionCalendar") or "{}"
    cal = json.loads(cal_raw)
    sorted_vals = [int(v) for _, v in sorted(cal.items(), key=lambda kv: int(kv[0]))][-24:]
    return {
        "total": counts.get("All", 0),
        "easy": counts.get("Easy", 0),
        "medium": counts.get("Medium", 0),
        "hard": counts.get("Hard", 0),
        "ranking": (matched.get("profile") or {}).get("ranking", "—"),
        "recent": sorted_vals,
    }


def get_gfg_data() -> dict:
    svg_text = fetch_text(
        f"https://gfgstatscard.vercel.app/?username={GFG_USER}&theme=dark",
        headers={"User-Agent": "AbdulSalim-Telemetry"},
    )
    tokens = re.findall(r">([^<]+)<", svg_text)
    tokens = [t.strip() for t in tokens if t.strip()]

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


COMMON_DEFS = """
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050507"/>
      <stop offset="55%" stop-color="#100509"/>
      <stop offset="100%" stop-color="#22050D"/>
    </linearGradient>
    <linearGradient id="glass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.08"/>
      <stop offset="45%" stop-color="#16070B" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#5C0A18" stop-opacity="0.34"/>
    </linearGradient>
    <linearGradient id="rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.25"/>
      <stop offset="50%" stop-color="#FF4D6D" stop-opacity="0.50"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="wineBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#7A0C22"/>
      <stop offset="100%" stop-color="#FF4D6D"/>
    </linearGradient>
    <filter id="orb" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="24"/></filter>
    <style>
      .mono { font-family: 'JetBrains Mono', ui-monospace, monospace; }
      .sans { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
    </style>
"""


def render_activity_pulse(gh: dict) -> str:
    days = gh.get("days", [])[-42:]
    if not days:
        days = [{"date": "", "contributionCount": 0} for _ in range(42)]
    max_c = max([d["contributionCount"] for d in days] + [4])

    gx, gy, gw, gh_h = 56.0, 92.0, 1088.0, 152.0
    pts = []
    for idx, d in enumerate(days):
        px = gx + (idx / max(1, len(days) - 1)) * gw
        py = gy + gh_h - (d["contributionCount"] / max_c) * (gh_h - 14)
        pts.append((px, py, d["contributionCount"], d["date"]))

    line_d = f"M {pts[0][0]:.1f},{pts[0][1]:.1f} " + " ".join(f"L {x:.1f},{y:.1f}" for x, y, _, _ in pts[1:])
    area_d = line_d + f" L {pts[-1][0]:.1f},{gy + gh_h:.1f} L {pts[0][0]:.1f},{gy + gh_h:.1f} Z"

    dots = "\n    ".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.4 if c > 0 else 2}" fill="{"#FF4D6D" if c > 0 else "#4A0815"}" stroke="#060406" stroke-width="1"/>'
        for x, y, c, _ in pts
    )
    first_date = days[0]["date"] or "LAST 42 DAYS"
    last_date = days[-1]["date"] or "TODAY"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 310" width="1200" height="310" role="img" aria-label="GitHub Contribution Pulse Graph">
  <defs>
    {COMMON_DEFS}
    <linearGradient id="areaWine" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF4D6D" stop-opacity="0.48"/>
      <stop offset="65%" stop-color="#8B0D24" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#050507" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="310" rx="20" fill="url(#bg)"/>
  <circle cx="960" cy="70" r="110" fill="#9E112B" opacity="0.24" filter="url(#orb)"/>
  <rect x="12" y="12" width="1176" height="286" rx="18" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>

  <text x="36" y="46" class="mono" font-size="13" font-weight="700" fill="#FF6B85" letter-spacing="1.8">CONTRIBUTION PULSE // 42-DAY ACTIVITY</text>
  <text x="1164" y="46" text-anchor="end" class="mono" font-size="11.5" fill="#D4C9CE">{gh["total_contribs"]} TOTAL CONTRIBUTIONS (YTD)</text>
  <line x1="36" y1="60" x2="1164" y2="60" stroke="#C41E3A" stroke-opacity="0.32"/>

  <!-- Gridlines -->
  <line x1="56" y1="92" x2="1144" y2="92" stroke="#FFFFFF" stroke-opacity="0.06"/>
  <line x1="56" y1="168" x2="1144" y2="168" stroke="#FFFFFF" stroke-opacity="0.06"/>
  <line x1="56" y1="244" x2="1144" y2="244" stroke="#C41E3A" stroke-opacity="0.3"/>

  <path d="{area_d}" fill="url(#areaWine)"/>
  <path d="{line_d}" fill="none" stroke="#FF4D6D" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
  {dots}

  <text x="56" y="274" class="mono" font-size="10.5" fill="#9E8F95">{first_date}</text>
  <text x="600" y="274" text-anchor="middle" class="mono" font-size="11" fill="#FF8FA3">CURRENT STREAK: {gh["cur_streak"]} DAYS · LONGEST: {gh["max_streak"]} DAYS</text>
  <text x="1144" y="274" text-anchor="end" class="mono" font-size="10.5" fill="#9E8F95">{last_date}</text>
</svg>
"""


def render_github_stats(gh: dict) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 270" width="580" height="270" role="img" aria-label="GitHub Engineering Metrics">
  <defs>{COMMON_DEFS}</defs>
  <rect width="580" height="270" rx="18" fill="url(#bg)"/>
  <circle cx="480" cy="60" r="90" fill="#9E112B" opacity="0.26" filter="url(#orb)"/>
  <rect x="8" y="8" width="564" height="254" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">GITHUB METRICS</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{GITHUB_USER}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.32"/>

  <g transform="translate(28, 68)">
    <rect width="164" height="74" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.45"/>
    <text x="16" y="36" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{gh["total_contribs"]}</text>
    <text x="16" y="57" class="mono" font-size="10" fill="#FF8FA3">CONTRIBUTIONS</text>

    <rect x="180" width="164" height="74" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.45"/>
    <text x="196" y="36" class="sans" font-size="28" font-weight="800" fill="#FF4D6D">{gh["cur_streak"]}d</text>
    <text x="196" y="57" class="mono" font-size="10" fill="#D4C9CE">ACTIVE STREAK</text>

    <rect x="360" width="164" height="74" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.45"/>
    <text x="376" y="36" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{gh["repos"]}</text>
    <text x="376" y="57" class="mono" font-size="10" fill="#D4C9CE">OWNED REPOS</text>
  </g>

  <g transform="translate(28, 156)">
    <rect width="164" height="68" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.35"/>
    <text x="16" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["commits"]}</text>
    <text x="16" y="53" class="mono" font-size="10" fill="#B89DA4">COMMITS (YTD)</text>

    <rect x="180" width="164" height="68" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.35"/>
    <text x="196" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["max_streak"]}d</text>
    <text x="196" y="53" class="mono" font-size="10" fill="#B89DA4">LONGEST STREAK</text>

    <rect x="360" width="164" height="68" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.35"/>
    <text x="376" y="34" class="sans" font-size="24" font-weight="800" fill="#FFFFFF">{gh["prs"]} / {gh["followers"]}</text>
    <text x="376" y="53" class="mono" font-size="10" fill="#B89DA4">PRS / FOLLOWERS</text>
  </g>

  <text x="28" y="246" class="mono" font-size="9.5" fill="#8E7E84">SYNCED: {now_str}</text>
</svg>
"""


def render_top_langs(gh: dict) -> str:
    langs = gh.get("langs", [])[:6]
    if not langs:
        langs = [("Python", 50), ("Java", 30), ("TypeScript", 20)]
    total = sum(v for _, v in langs) or 1
    palette = ["#FF4D6D", "#D11D3B", "#A6122D", "#7A0C22", "#540818", "#36050F"]

    # Donut segments
    cx, cy, r = 112.0, 152.0, 56.0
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

        by = 76 + idx * 30
        bw = max(12, int((pct / 100.0) * 195))
        bars.append(
            f'<text x="220" y="{by + 11}" class="mono" font-size="11" fill="#F2EAED">{name}</text>'
            f'<rect x="318" y="{by + 2}" width="195" height="9" rx="4.5" fill="#240710"/>'
            f'<rect x="318" y="{by + 2}" width="{bw}" height="9" rx="4.5" fill="{col}"/>'
            f'<text x="552" y="{by + 11}" text-anchor="end" class="mono" font-size="10.5" fill="#FF8FA3">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 270" width="580" height="270" role="img" aria-label="Top Programming Languages">
  <defs>{COMMON_DEFS}</defs>
  <rect width="580" height="270" rx="18" fill="url(#bg)"/>
  <circle cx="112" cy="152" r="85" fill="#8B0D24" opacity="0.26" filter="url(#orb)"/>
  <rect x="8" y="8" width="564" height="254" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">LANGUAGE DISTRIBUTION</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">BYTE VOLUME</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.32"/>

  {"".join(donut_arcs)}
  <text x="{cx}" y="{cy + 4}" text-anchor="middle" class="mono" font-size="13" font-weight="700" fill="#FFFFFF">{len(langs)} LANGS</text>
  {"".join(bars)}
</svg>
"""


def render_leetcode(lc: dict) -> str:
    total = max(lc["total"], 1)
    ew = max(10, int((lc["easy"] / total) * 230))
    mw = max(10, int((lc["medium"] / total) * 230))
    hw = max(10, int((lc["hard"] / total) * 230))

    recent = lc.get("recent") or [1, 2, 1, 3, 2, 4, 2, 1]
    rmax = max(recent + [1])
    spark_bars = []
    for i, val in enumerate(recent[-18:]):
        bh = max(4, int((val / rmax) * 34))
        bx = 28 + i * 16
        by = 244 - bh
        spark_bars.append(f'<rect x="{bx}" y="{by}" width="10" height="{bh}" rx="3" fill="#C41E3A" fill-opacity="0.82"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 270" width="580" height="270" role="img" aria-label="LeetCode Statistics">
  <defs>{COMMON_DEFS}</defs>
  <rect width="580" height="270" rx="18" fill="url(#bg)"/>
  <circle cx="450" cy="170" r="90" fill="#9E112B" opacity="0.26" filter="url(#orb)"/>
  <rect x="8" y="8" width="564" height="254" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">LEETCODE TELEMETRY</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{LEETCODE_USER} · RANK #{lc["ranking"]}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.32"/>

  <rect x="28" y="72" width="146" height="110" rx="14" fill="#10060A" stroke="#FF4D6D" stroke-opacity="0.45"/>
  <text x="101" y="128" text-anchor="middle" class="sans" font-size="40" font-weight="800" fill="#FFFFFF">{lc["total"]}</text>
  <text x="101" y="156" text-anchor="middle" class="mono" font-size="10.5" fill="#FF8FA3">TOTAL SOLVED</text>

  <g transform="translate(198, 78)">
    <text x="0" y="14" class="mono" font-size="11" fill="#F2EAED">EASY</text>
    <rect x="74" y="4" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="4" width="{min(230, ew)}" height="11" rx="5.5" fill="#8B0D24"/>
    <text x="354" y="14" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{lc["easy"]}</text>

    <text x="0" y="54" class="mono" font-size="11" fill="#F2EAED">MEDIUM</text>
    <rect x="74" y="44" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="44" width="{min(230, mw)}" height="11" rx="5.5" fill="#D11D3B"/>
    <text x="354" y="54" text-anchor="end" class="mono" font-size="11" fill="#FF8FA3">{lc["medium"]}</text>

    <text x="0" y="94" class="mono" font-size="11" fill="#F2EAED">HARD</text>
    <rect x="74" y="84" width="230" height="11" rx="5.5" fill="#240710"/>
    <rect x="74" y="84" width="{min(230, hw)}" height="11" rx="5.5" fill="#FF4D6D"/>
    <text x="354" y="94" text-anchor="end" class="mono" font-size="11" fill="#FFFFFF">{lc["hard"]}</text>
  </g>

  {"".join(spark_bars)}
  <text x="552" y="242" text-anchor="end" class="mono" font-size="9.5" fill="#9E8F95">RECENT SUBMISSION PULSE</text>
</svg>
"""


def render_gfg(gfg: dict) -> str:
    solved_num = max(1, int(gfg["solved"]) if gfg["solved"].isdigit() else 1)
    easy_n = int(gfg["easy"]) if gfg["easy"].isdigit() else 0
    med_n = int(gfg["medium"]) if gfg["medium"].isdigit() else 0
    hard_n = int(gfg["hard"]) if gfg["hard"].isdigit() else 0

    ew = max(10, int((easy_n / solved_num) * 230))
    mw = max(10, int((med_n / solved_num) * 230))
    hw = max(10, int((hard_n / solved_num) * 230))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 270" width="580" height="270" role="img" aria-label="GeeksforGeeks Statistics">
  <defs>{COMMON_DEFS}</defs>
  <rect width="580" height="270" rx="18" fill="url(#bg)"/>
  <circle cx="130" cy="180" r="90" fill="#8B0D24" opacity="0.26" filter="url(#orb)"/>
  <rect x="8" y="8" width="564" height="254" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>

  <text x="28" y="38" class="mono" font-size="12" font-weight="700" fill="#FF6B85" letter-spacing="1.6">GEEKSFORGEEKS TELEMETRY</text>
  <text x="552" y="38" text-anchor="end" class="mono" font-size="10.5" fill="#B89DA4">@{GFG_USER} · STREAK {gfg["streak"]}</text>
  <line x1="28" y1="50" x2="552" y2="50" stroke="#C41E3A" stroke-opacity="0.32"/>

  <rect x="28" y="72" width="146" height="68" rx="12" fill="#10060A" stroke="#FF4D6D" stroke-opacity="0.45"/>
  <text x="101" y="109" text-anchor="middle" class="sans" font-size="28" font-weight="800" fill="#FFFFFF">{gfg["score"]}</text>
  <text x="101" y="128" text-anchor="middle" class="mono" font-size="9.5" fill="#FF8FA3">CODING SCORE</text>

  <rect x="28" y="150" width="146" height="68" rx="12" fill="#10060A" stroke="#C41E3A" stroke-opacity="0.45"/>
  <text x="101" y="187" text-anchor="middle" class="sans" font-size="28" font-weight="800" fill="#FF4D6D">{gfg["solved"]}</text>
  <text x="101" y="206" text-anchor="middle" class="mono" font-size="9.5" fill="#D4C9CE">PROBLEMS SOLVED</text>

  <g transform="translate(198, 82)">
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

    <text x="0" y="134" class="mono" font-size="10.5" fill="#B89DA4">MONTHLY SCORE: {gfg["monthly"]} · BASIC: {gfg["basic"]}</text>
  </g>

  <text x="28" y="246" class="mono" font-size="9.5" fill="#8E7E84">WINE-RED GLASS TELEMETRY // GEEKSFORGEEKS</text>
</svg>
"""


def main() -> None:
    try:
        gh = get_github_data()
    except Exception as exc:
        print(f"GitHub fetch fallback ({exc})")
        gh = {"repos": 10, "stars": 0, "followers": 0, "prs": 0, "issues": 0, "commits": 0, "total_contribs": 0, "cur_streak": 0, "max_streak": 0, "days": [], "langs": [("Java", 60), ("Python", 30), ("TypeScript", 10)]}

    try:
        lc = get_leetcode_data()
    except Exception as exc:
        print(f"LeetCode fetch fallback ({exc})")
        lc = {"total": 0, "easy": 0, "medium": 0, "hard": 0, "ranking": "—", "recent": []}

    try:
        gfg = get_gfg_data()
    except Exception as exc:
        print(f"GFG fetch fallback ({exc})")
        gfg = {"score": "0", "solved": "0", "monthly": "0", "streak": "—", "basic": "0", "easy": "0", "medium": "0", "hard": "0"}

    (CHARTS_DIR / "activity-pulse.svg").write_text(render_activity_pulse(gh), encoding="utf-8")
    (CHARTS_DIR / "github-stats.svg").write_text(render_github_stats(gh), encoding="utf-8")
    (CHARTS_DIR / "top-langs.svg").write_text(render_top_langs(gh), encoding="utf-8")
    (CHARTS_DIR / "leetcode-card.svg").write_text(render_leetcode(lc), encoding="utf-8")
    (CHARTS_DIR / "gfg-card.svg").write_text(render_gfg(gfg), encoding="utf-8")
    print(f"Generated 5 Wine-Red & Obsidian telemetry charts in {CHARTS_DIR}")


if __name__ == "__main__":
    main()
