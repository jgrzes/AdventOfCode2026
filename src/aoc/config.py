"""Configuration: .env loading and resolved settings."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .schedule import current_year

ENV_KEYS = ("AOC_SESSION", "AOC_YEAR", "AOC_LANG", "AOC_USER_AGENT", "AOC_BASE_URL")

DEFAULT_BASE_URL = "https://adventofcode.com"
DEFAULT_LANGS = "python,cpp"
DEFAULT_USER_AGENT = "aoc-cli (set AOC_USER_AGENT in .env to your contact)"


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse a dotenv file. Supports comments, `export`, and quoted values."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        key, sep, value = line.partition("=")
        if not sep:
            continue
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def find_root(start: Path | None = None) -> Path:
    """Repository root: AOC_ROOT, else the nearest ancestor holding templates/."""
    override = os.environ.get("AOC_ROOT")
    if override:
        return Path(override).expanduser().resolve()

    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if (candidate / "templates").is_dir():
            return candidate
    # Fall back to the directory this package was installed from.
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    root: Path
    session: str | None
    year: int
    langs: tuple[str, ...]
    user_agent: str
    base_url: str

    @property
    def templates_dir(self) -> Path:
        return self.root / "templates"

    def year_dir(self, year: int | None = None) -> Path:
        return self.root / str(year if year is not None else self.year)

    def day_dir(self, day: int, year: int | None = None) -> Path:
        return self.year_dir(year) / f"{day:02d}"

    @classmethod
    def load(cls, root: Path | None = None) -> Config:
        root = root or find_root()
        # Real environment wins over .env, matching the old shell script.
        env = parse_env_file(root / ".env")
        for key in ENV_KEYS:
            if os.environ.get(key):
                env[key] = os.environ[key]

        raw_year = env.get("AOC_YEAR", "").strip()
        year = int(raw_year) if raw_year.isdigit() else current_year()

        raw_langs = env.get("AOC_LANG", "").strip() or DEFAULT_LANGS
        langs = tuple(part for part in raw_langs.replace(",", " ").split() if part)

        return cls(
            root=root,
            session=(env.get("AOC_SESSION") or "").strip() or None,
            year=year,
            langs=langs,
            user_agent=(env.get("AOC_USER_AGENT") or "").strip() or DEFAULT_USER_AGENT,
            base_url=(env.get("AOC_BASE_URL") or "").strip().rstrip("/") or DEFAULT_BASE_URL,
        )
