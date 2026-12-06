#!/usr/bin/env python3
"""
Fetch live engineering telemetry from GitHub and LeetCode APIs and render
assets/telemetry-live.svg in the Obsidian & Wine-Red Glassmorphism theme.

Designed to run via .github/workflows/sync-telemetry.yml or locally.
"""

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

GITHUB_USER = os.getenv("GITHUB_USERNAME", "AbdulSalim-4325")
LEETCODE_USER = os.getenv("LEETCODE_USERNAME", "Abdul_salim_4325")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
OUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "telemetry-live.svg"


def fetch_json(url: str, data: bytes | None = None, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_github_stats() -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AbdulSalim-Telemetry"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    user = fetch_json(f"https://api.github.com/users/{GITHUB_USER}", headers=headers)
    repos = fetch_json(
        f"https://api.github.com/users/{GITHUB_USER}/repos?per_page=100&type=owner",
        headers=headers,
    )

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos if not r.get("fork"))
    lang_counts: dict[str, int] = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

    top_langs = sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return {
        "public_repos": int(user.get("public_repos", 0)),
        "followers": int(user.get("followers", 0)),
        "total_stars": total_stars,
        "top_langs": top_langs,
    }


def get_leetcode_stats() -> dict:
    query = {
        "query": """
        query userStats($username: String!) {
          matchedUser(username: $username) {
            profile { ranking }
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
    return {
        "total": counts.get("All", 0),
        "easy": counts.get("Easy", 0),
        "medium": counts.get("Medium", 0),
        "hard": counts.get("Hard", 0),
        "ranking": (matched.get("profile") or {}).get("ranking", "—"),
    }


def render_svg(gh: dict, lc: dict) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    top_langs = gh.get("top_langs") or [("Python", 1)]
    max_lang = max(c for _, c in top_langs) or 1

    lang_bars = []
    for idx, (lang, count) in enumerate(top_langs[:4]):
        y = 74 + idx * 34
        bar_w = max(24, int((count / max_lang) * 210))
        lang_bars.append(
            f'<text x="20" y="{y + 12}" class="mono" font-size="11" fill="#EFE6E9">{lang}</text>'
            f'<rect x="120" y="{y + 2}" width="210" height="10" rx="5" fill="#260810"/>'
            f'<rect x="120" y="{y + 2}" width="{bar_w}" height="10" rx="5" fill="url(#wineGrad)"/>'
            f'<text x="342" y="{y + 12}" text-anchor="end" class="mono" font-size="10" fill="#FF8FA3">{count}</text>'
        )

    total_lc = max(lc["total"], 1)
    easy_w = max(8, int((lc["easy"] / total_lc) * 280))
    med_w = max(8, int((lc["medium"] / total_lc) * 280))
    hard_w = max(8, int((lc["hard"] / total_lc) * 280))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 260" width="1200" height="260" role="img" aria-label="Live Engineering Telemetry Summary">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050507"/>
      <stop offset="55%" stop-color="#11060A"/>
      <stop offset="100%" stop-color="#22060E"/>
    </linearGradient>
    <linearGradient id="glass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.08"/>
      <stop offset="50%" stop-color="#18080D" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#5C0A18" stop-opacity="0.34"/>
    </linearGradient>
    <linearGradient id="rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.25"/>
      <stop offset="50%" stop-color="#FF4D6D" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.06"/>
    </linearGradient>
    <linearGradient id="wineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#7A0C22"/>
      <stop offset="100%" stop-color="#FF4D6D"/>
    </linearGradient>
    <filter id="orb" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="22"/></filter>
    <style>
      .mono {{ font-family: 'JetBrains Mono', ui-monospace, monospace; }}
      .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }}
    </style>
  </defs>

  <rect width="1200" height="260" rx="18" fill="url(#bg)"/>
  <circle cx="220" cy="130" r="100" fill="#8B0D24" opacity="0.26" filter="url(#orb)"/>
  <circle cx="980" cy="130" r="100" fill="#C41E3A" opacity="0.24" filter="url(#orb)"/>

  <!-- PANEL 1: GITHUB SNAPSHOT -->
  <g transform="translate(18, 18)">
    <rect width="374" height="224" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>
    <text x="20" y="34" class="mono" font-size="11.5" font-weight="700" fill="#FF6B85" letter-spacing="1.5">GITHUB TELEMETRY</text>
    <text x="354" y="34" text-anchor="end" class="mono" font-size="10" fill="#9E8F95">@{GITHUB_USER}</text>
    <line x1="20" y1="46" x2="354" y2="46" stroke="#C41E3A" stroke-opacity="0.3"/>

    <text x="20" y="94" class="sans" font-size="34" font-weight="800" fill="#FFFFFF">{gh["public_repos"]}</text>
    <text x="20" y="114" class="mono" font-size="10" fill="#B89DA4">PUBLIC REPOS</text>

    <text x="152" y="94" class="sans" font-size="34" font-weight="800" fill="#FF6B85">{gh["total_stars"]}</text>
    <text x="152" y="114" class="mono" font-size="10" fill="#B89DA4">TOTAL STARS</text>

    <text x="272" y="94" class="sans" font-size="34" font-weight="800" fill="#FFFFFF">{gh["followers"]}</text>
    <text x="272" y="114" class="mono" font-size="10" fill="#B89DA4">FOLLOWERS</text>

    <rect x="20" y="142" width="334" height="58" rx="10" fill="#12070B" stroke="#C41E3A" stroke-opacity="0.4"/>
    <text x="34" y="166" class="mono" font-size="10" fill="#FF8FA3">SYNC TIMESTAMP</text>
    <text x="34" y="186" class="mono" font-size="11.5" fill="#EDE4E7">{now_str}</text>
  </g>

  <!-- PANEL 2: LANGUAGE DOMINANCE -->
  <g transform="translate(413, 18)">
    <rect width="374" height="224" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>
    <text x="20" y="34" class="mono" font-size="11.5" font-weight="700" fill="#FF6B85" letter-spacing="1.5">LANGUAGE DISTRIBUTION</text>
    <text x="354" y="34" text-anchor="end" class="mono" font-size="10" fill="#9E8F95">OWNED REPOS</text>
    <line x1="20" y1="46" x2="354" y2="46" stroke="#C41E3A" stroke-opacity="0.3"/>
    {''.join(lang_bars)}
  </g>

  <!-- PANEL 3: LEETCODE ALGORITHMIC TELEMETRY -->
  <g transform="translate(808, 18)">
    <rect width="374" height="224" rx="16" fill="url(#glass)" stroke="url(#rim)" stroke-width="1.1"/>
    <text x="20" y="34" class="mono" font-size="11.5" font-weight="700" fill="#FF6B85" letter-spacing="1.5">ALGORITHMIC METRICS</text>
    <text x="354" y="34" text-anchor="end" class="mono" font-size="10" fill="#9E8F95">RANK #{lc["ranking"]}</text>
    <line x1="20" y1="46" x2="354" y2="46" stroke="#C41E3A" stroke-opacity="0.3"/>

    <text x="20" y="88" class="sans" font-size="32" font-weight="800" fill="#FFFFFF">{lc["total"]}</text>
    <text x="96" y="88" class="mono" font-size="11" fill="#FF8FA3">SOLVED ON LEETCODE</text>

    <text x="20" y="122" class="mono" font-size="10" fill="#D4C9CE">EASY ({lc["easy"]})</text>
    <rect x="112" y="112" width="240" height="10" rx="5" fill="#260810"/>
    <rect x="112" y="112" width="{min(240, easy_w)}" height="10" rx="5" fill="#8B0D24"/>

    <text x="20" y="152" class="mono" font-size="10" fill="#D4C9CE">MED ({lc["medium"]})</text>
    <rect x="112" y="142" width="240" height="10" rx="5" fill="#260810"/>
    <rect x="112" y="142" width="{min(240, med_w)}" height="10" rx="5" fill="#D11D3B"/>

    <text x="20" y="182" class="mono" font-size="10" fill="#D4C9CE">HARD ({lc["hard"]})</text>
    <rect x="112" y="172" width="240" height="10" rx="5" fill="#260810"/>
    <rect x="112" y="172" width="{min(240, hard_w)}" height="10" rx="5" fill="#FF4D6D"/>

    <text x="20" y="208" class="mono" font-size="9.5" fill="#9E8F95">PROFILE // @{LEETCODE_USER}</text>
  </g>
</svg>
"""


def main() -> None:
    try:
        gh = get_github_stats()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"GitHub telemetry fetch skipped ({exc}); using baseline layout.")
        gh = {"public_repos": "—", "followers": "—", "total_stars": "—", "top_langs": [("Python", 4), ("Java", 3), ("Go", 2), ("C", 1)]}

    try:
        lc = get_leetcode_stats()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"LeetCode telemetry fetch skipped ({exc}); using baseline layout.")
        lc = {"total": 0, "easy": 0, "medium": 0, "hard": 0, "ranking": "—"}

    OUT_PATH.write_text(render_svg(gh, lc), encoding="utf-8")
    print(f"Generated {OUT_PATH}")


if __name__ == "__main__":
    main()
