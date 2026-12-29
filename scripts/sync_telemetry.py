#!/usr/bin/env python3
"""
Fetch live telemetry from GitHub GraphQL/REST, LeetCode GraphQL, and GeeksforGeeks,
and render 5 blending Wine-Red & Obsidian Glassmorphic SVG charts in assets/charts/.

Generates:
- assets/charts/contribution-snake.svg  (1200x245 red-square GitHub grid with vertical articulated block-snake)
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
    n_rows = 7

    cell = 16.5
    gap = 4.6
    step = cell + gap
    grid_w = n_cols * step - gap
    grid_h = n_rows * step - gap
    start_x = (1200.0 - grid_w) / 2.0
    start_y = 58.0

    def contrib_level(c: int) -> int:
        if c <= 0:
            return 0
        if c <= 2:
            return 1
        if c <= 5:
            return 2
        if c <= 9:
            return 3
        return 4

    # Build uniform 7 x n_cols contribution matrix
    grid = [[0 for _ in range(n_cols)] for _ in range(n_rows)]
    for w_idx, w in enumerate(weeks):
        days = w.get("contributionDays", [])
        for d_idx, d in enumerate(days[:n_rows]):
            grid[d_idx][w_idx] = int(d.get("contributionCount", 0))

    # Column-by-column vertical serpentine order:
    # Col 0: top -> bottom, Col 1: bottom -> top, Col 2: top -> bottom, ...
    path_cells = []
    for c in range(n_cols):
        rows = range(n_rows) if c % 2 == 0 else range(n_rows - 1, -1, -1)
        for r in rows:
            x = start_x + c * step
            y = start_y + r * step
            cx = x + cell / 2.0
            cy = y + cell / 2.0
            path_cells.append((c, r, cx, cy, x, y, contrib_level(grid[r][c])))

    n_cells = len(path_cells)
    dt = 0.060                      # seconds per block (~16.7 blocks/sec, ~22.3s per pass)
    step_exit = n_cells + 1         # 1 block past the final column vertically
    step_reset = step_exit + 1      # invisible jump back to above Col 0
    total_steps = step_exit + 14    # allows full 7-block tail to exit + brief beat
    half_cycle = total_steps * dt   # one full end-to-end pass
    cycle_dur = half_cycle * 2.0    # Pass 1 = light active blocks, Pass 2 = dim active blocks
    start_offset = 6.0              # start mid-way in so snake & lit blocks appear immediately

    # Vertical entry above Col 0, vertical exit off the end of the last column
    entry_x = start_x + cell / 2.0
    entry_y = start_y - step + cell / 2.0
    _, _, last_cx, last_cy, _, _, _ = path_cells[-1]
    exit_x = last_cx
    exit_y = last_cy + step if (n_cols - 1) % 2 == 0 else last_cy - step

    waypoints: list[tuple[int, float, float, int]] = [(0, entry_x, entry_y, 0)]
    for c in range(n_cols):
        i_start = c * n_rows
        i_end = c * n_rows + (n_rows - 1)
        _, _, cx_s, cy_s, _, _, _ = path_cells[i_start]
        waypoints.append((1 + i_start, cx_s, cy_s, 1))
        if i_end != i_start:
            _, _, cx_e, cy_e, _, _, _ = path_cells[i_end]
            waypoints.append((1 + i_end, cx_e, cy_e, 1))
    waypoints.append((step_exit, exit_x, exit_y, 0))
    waypoints.append((step_reset, entry_x, entry_y, 0))
    waypoints.append((total_steps, entry_x, entry_y, 0))

    snake_kf_lines = []
    for st, px, py, op in waypoints:
        pct = (st / total_steps) * 100.0
        snake_kf_lines.append(
            f"      {pct:.3f}% {{ transform: translate({px:.2f}px, {py:.2f}px); opacity: {op}; }}"
        )

    ramp_pct = (2.0 / (total_steps * 2.0)) * 100.0

    # Dull resting colors vs. vivid glowing colors (levels 1..4)
    dull_fill = {
        0: "#12060A",
        1: "#300C16",
        2: "#42101E",
        3: "#561527",
        4: "#6B1B31",
    }
    dull_stroke = {
        0: "#240911",
        1: "#4A1423",
        2: "#5E192D",
        3: "#752038",
        4: "#8F2744",
    }
    lit_fill = {
        1: "#B81838",
        2: "#E0244A",
        3: "#FF3B63",
        4: "#FF5C80",
    }
    lit_stroke = {
        1: "#FF6B85",
        2: "#FF8FA3",
        3: "#FFB3C1",
        4: "#FFE5EC",
    }

    base_rects = []
    glow_rects = []
    crisp_lit_rects = []

    for i, (_, _, _, _, x, y, lv) in enumerate(path_cells):
        base_op = "0.78" if lv ==
