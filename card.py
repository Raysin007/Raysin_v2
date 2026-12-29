import datetime as dt
import html
import io
import os
import time
from collections import Counter
from pathlib import Path

import requests
from dateutil.relativedelta import relativedelta
from PIL import Image, ImageOps

# ---------------- EDIT THIS PART ----------------
USER = "Raysin007"
TITLE = "raysin007@github"
BIRTHDAY = ""  # "2004-06-30" shows your age; blank shows your GitHub account age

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

WIDTH, COLS = 60, 42           # characters: info panel, portrait
CW, LH, PAD = 9, 20, 25        # pixels: character width, line height, padding
RAMP = " .`':,;!|ijkhgNM%@"    # light to dense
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
