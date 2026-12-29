import datetime as dt
import html
import io
import os
import time
from collections import Counter
from pathlib import Path

import requests
from dateutil.relativedelta import relativedelta
from PIL import Image, ImageFilter, ImageOps

# ---------------- EDIT THIS PART ----------------
USER = "Raysin007"
TITLE = "raysin007@github"
BIRTHDAY = ""  # "2004-06-30" shows your age; blank shows your GitHub account age

PHOTO_ZOOM = 1.0  # 1.5 or 2.0 zooms in on the face
PHOTO_X = 0.5     # where to zoom: 0 = left, 1 = right
PHOTO_Y = 0.5     # where to zoom: 0 = top, 1 = bottom

# "auto" = read from GitHub, "" = row is hidden, None = spacer row
INFO = [
    ("OS", "macOS, Windows 11"),
    ("Uptime", "auto"),
    ("Location", "auto"),
    ("Host", "Studio 1947"),
    ("Kernel", "MERN Stack Developer"),
    ("IDE", "VS Code, Antigravity"),
    ("Education", "St. Joseph's College, Manipal University"),
    None,
    ("Languages.Programming", "auto"),
    ("Languages.Computer", "auto"),
    ("Languages.Real", "Nepali, English, Hindi"),
    None,
    ("Hobbies.Music", "Shredding Solos"),
    ("Hobbies.Photo", "Lensman"),
    ("Hobbies.Wheels", "Moto Enthusiast"),
]
CONTACT = [                    # everything here is public
    ("Email", ""),
    ("Website", "auto"),
    ("LinkedIn", ""),
    ("Discord", ""),
]
# ------------------------------------------------

WIDTH, COLS = 60, 42           # info panel width, portrait width (in panel characters)
CW, LH, PAD = 9, 20, 25        # pixels: character width, line height, padding
ART_CW, ART_LH = 5, 9          # pixels: the portrait's smaller characters
RAMP = " .`',:;!|/ijtcxzoahkbdm#N%M@"  # light to dense
MARKUP = {"HTML", "CSS", "SCSS", "Sass", "Less", "TeX", "MDX"}
BLANK = [("dots", ".")]
DOT = [("dots", ". ")]
BAR = [("text", " | ")]
THEMES = {
    "dark_mode.svg": {
        "bg": "#161b22", "text": "#c9d1d9", "key": "#ffa657", "value": "#a5d6ff",
        "dots": "#616e7f", "add": "#3fb950", "cut": "#f85149",
    },
    "light_mode.svg": {
        "bg": "#f6f8fa", "text": "#24292f", "key": "#953800", "value": "#0a3069",
        "dots": "#a0abb8", "add": "#1a7f37", "cut": "#cf222e",
    },
}

PROFILE = """
query($login: String!) {
  user(login: $login) {
    id createdAt location company websiteUrl
    avatarUrl(size: 460)
    followers { totalCount }
    repositoriesContributedTo(first: 1, includeUserRepositories: true,
      contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) { totalCount }
  }
}"""

REPOS = """
query($login: String!, $after: String) {
  user(login: $login) {
    repositories(first: 50, after: $after, ownerAffiliations: OWNER, privacy: PUBLIC) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name isFork isEmpty stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}"""

COMMITS = """
query($login: String!, $repo: String!, $id: ID!, $after: String) {
  repository(owner: $login, name: $repo) {
    defaultBranchRef { target { ... on Commit {
      history(first: 100, after: $after, author: {id: $id}) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes { additions deletions }
      }
    } } }
  }
}"""


def gql(query, **variables):
    for attempt in range(4):
        r = requests.post(
            "https://api.github.com/graphql",
            json={"query": query, "variables": variables},
            headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
            timeout=60,
        )
        if r.status_code == 200:
            body = r.json()
            data = body.get("data") or {}
            if data and all(v is not None for v in data.values()):
                return data
            raise SystemExit(f"GitHub API error: {body.get('errors')}")
        time.sleep(5 * (attempt + 1))
    raise SystemExit(f"GitHub API failed: {r.status_code} {r.text[:300]}")


def get_repos():
    repos, after = [], None
    while True:
        page = gql(REPOS, login=USER, after=after)["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return repos
        after = page["pageInfo"]["endCursor"]


def count_code(repos, user_id):
    commits = added = cut = 0
    for repo in repos:
        if repo["isFork"] or repo["isEmpty"]:
            continue
        after = None
        while True:
            data = gql(COMMITS, login=USER, repo=repo["name"], id=user_id, after=after)
            branch = data["repository"]["defaultBranchRef"]
            if not branch:
                break
            history = branch["target"]["history"]
            if after is None:
                commits += history["totalCount"]
            added += sum(c["additions"] for c in history["nodes"])
            cut += sum(c["deletions"] for c in history["nodes"])
            if not history["pageInfo"]["hasNextPage"]:
                break
            after = history["pageInfo"]["endCursor"]
    return commits, added, cut


def uptime(start):
    d = relativedelta(dt.date.today(), start)
    parts = [(d.years, "year"), (d.months, "month"), (d.days, "day")]
    return ", ".join(f"{n} {unit}{'' if n == 1 else 's'}" for n, unit in parts)


def join_fitting(names, limit=33):
    while len(", ".join(names)) > limit:
        names = names[:-1]
    return ", ".join(names)


def length(segs):
    return sum(len(t) for _, t in segs)


def field(key, value, width):
    """'Key: ........ value', padded to exactly `width` characters."""
    segs = value
    if isinstance(value, str):
        room = width - len(key) - 4
        segs = [("value", value if len(value) <= room else value[:room - 1] + "…")]
    dots = max(1, width - len(key) - 3 - length(segs))
    name = []
    for part in key.split("."):
        name += [("key", part), ("text", ".")]
    name[-1] = ("text", ": ")
    return name + [("dots", "." * dots + " ")] + segs


def heading(title):
    return [("text", f"{title} -" + "—" * (WIDTH - len(title) - 5) + "-—-")]


def info_lines(rows, autos):
    lines = []
    for row in rows:
        if row is None:
            if lines and lines[-1] != BLANK:
                lines.append(BLANK)
            continue
        key, value = row
        if value == "auto":
            value = autos.get(key) or ""
        if value:
            lines.append(DOT + field(key, value, WIDTH - 2))
    while lines and lines[-1] == BLANK:
        lines.pop()
    return lines


def load_portrait(avatar_url):
    photo = next(Path(".").glob("photo.*"), None)
    source = photo or io.BytesIO(requests.get(avatar_url, timeout=60).content)
    return ImageOps.exif_transpose(Image.open(source)).convert("RGBA")


def crop_photo(img, width, height):
    """Cut the photo to the portrait's shape, using the PHOTO_ settings."""
    w = min(img.width, img.height * width / height) / PHOTO_ZOOM
    h = w * height / width
    left = (img.width - w) * PHOTO_X
    top = (img.height - h) * PHOTO_Y
    box = (round(left), round(top), round(left + w), round(top + h))
    return img.crop(box).resize((width, height), Image.Resampling.LANCZOS)


def ascii_art(img, cols, rows, dark):
    img = crop_photo(img, cols * ART_CW, rows * ART_LH)
    backdrop = Image.new("RGBA", img.size, "black" if dark else "white")
    grey = Image.alpha_composite(backdrop, img).convert("L")
    grey = ImageOps.autocontrast(grey, cutoff=1)
    grey = grey.filter(ImageFilter.UnsharpMask(radius=15, percent=70, threshold=0))
    grey = grey.resize((cols, rows), Image.Resampling.LANCZOS)
    grey = grey.filter(ImageFilter.UnsharpMask(radius=1, percent=80, threshold=0))
    art = []
    for y in range(rows):
        line = ""
        for x in range(cols):
            level = grey.getpixel((x, y)) / 255
            level = level if dark else 1 - level
            level = 0 if level < 0.1 else level ** 0.85
            line += RAMP[round(level * (len(RAMP) - 1))]
        art.append(line)
    return art


def svg_text(x, y, segs, cw=CW, group="panel"):
    spans = "".join(f'<tspan class="{c}">{html.escape(t)}</tspan>' for c, t in segs)
    return (f'<text class="{group}" x="{x}" y="{y}" textLength="{length(segs) * cw}" '
            f'xml:space="preserve">{spans}</text>')


def draw(filename, theme, lines, img):
    rows = max(len(lines), 22)
    width = PAD * 3 + (COLS + WIDTH) * CW
    height = PAD * 2 + rows * LH
    dark = filename.startswith("dark")
    body = []
    art = ascii_art(img, COLS * CW // ART_CW, rows * LH // ART_LH, dark)
    for i, line in enumerate(art):
        if line.strip():
            x = PAD + (len(line) - len(line.lstrip())) * ART_CW
            y = PAD + 8 + i * ART_LH
            body.append(svg_text(x, y, [("text", line.strip())], ART_CW, "art"))
    for i, segs in enumerate(lines):
        if segs:
            body.append(svg_text(PAD * 2 + COLS * CW, PAD + 15 + i * LH, segs))
    colors = "".join(f".{k}{{fill:{v}}}" for k, v in theme.items() if k != "bg")
    Path(filename).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n'
        f"<style>text{{font-family:Consolas,Menlo,'DejaVu Sans Mono',monospace;"
        f"white-space:pre}}.panel{{font-size:16px}}.art{{font-size:8.5px}}"
        f"{colors}</style>\n"
        f'<rect width="100%" height="100%" rx="15" fill="{theme["bg"]}"/>\n'
        + "\n".join(body) + "\n</svg>\n",
        encoding="utf-8",
    )


def main():
    user = gql(PROFILE, login=USER)["user"]
    repos = get_repos()
    commits, added, cut = count_code(repos, user["id"])

    sizes = Counter()
    for repo in repos:
        if not repo["isFork"]:
            for edge in repo["languages"]["edges"]:
                sizes[edge["node"]["name"]] += edge["size"]
    ranked = [name for name, _ in sizes.most_common()]

    start = dt.date.fromisoformat(BIRTHDAY or user["createdAt"][:10])
    autos = {
        "Uptime": uptime(start),
        "Location": user["location"],
        "Host": user["company"],
        "Website": user["websiteUrl"],
        "Languages.Programming": join_fitting([n for n in ranked if n not in MARKUP][:4]),
        "Languages.Computer": join_fitting([n for n in ranked if n in MARKUP][:4]),
    }

    lines = [heading(TITLE)] + info_lines(INFO, autos)
    contact = info_lines(CONTACT, autos)
    if contact:
        lines += [[], heading("- Contact")] + contact

    stars = sum(r["stargazerCount"] for r in repos)
    contributed = user["repositoriesContributedTo"]["totalCount"]
    followers = user["followers"]["totalCount"]
    repo_value = [
        ("value", f"{len(repos):,}"), ("text", " {"), ("key", "Contributed"),
        ("text", ": "), ("value", f"{contributed:,}"), ("text", "}"),
    ]
    code_value = [
        ("value", f"{added - cut:,}"), ("text", " ( "), ("add", f"{added:,}++"),
        ("text", ", "), ("cut", f"{cut:,}--"), ("text", " )"),
    ]
    lines += [
        [],
        heading("- GitHub Stats"),
        DOT + field("Repos", repo_value, 33) + BAR + field("Stars", f"{stars:,}", 22),
        DOT + field("Commits", f"{commits:,}", 33) + BAR
        + field("Followers", f"{followers:,}", 22),
        DOT + field("Lines of Code", code_value, WIDTH - 2),
    ]

    img = load_portrait(user["avatarUrl"])
    for filename, theme in THEMES.items():
        draw(filename, theme, lines, img)


if __name__ == "__main__":
    main()
