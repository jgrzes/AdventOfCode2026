"""Template languages: discovery, aliases, random choice and the .lang file.

The .lang file keeps the format the Makefile expects: one language per line,
in preference order, newline terminated.
"""

from __future__ import annotations

import random
import re
import stat
from dataclasses import dataclass
from pathlib import Path

LANG_FILE = ".lang"

#: Short names people actually type, mapped to template folder names.
ALIASES = {
    "py": "python",
    "python3": "python",
    "c++": "cpp",
    "cc": "cpp",
    "cxx": "cpp",
    "js": "javascript",
    "node": "javascript",
    "ts": "typescript",
    "rs": "rust",
    "golang": "go",
    "rb": "ruby",
    "hs": "haskell",
}

#: Pretty names for menus and tables.
DISPLAY = {
    "c": "C",
    "cpp": "C++",
    "csharp": "C#",
    "go": "Go",
    "haskell": "Haskell",
    "java": "Java",
    "javascript": "JavaScript",
    "lua": "Lua",
    "python": "Python",
    "ruby": "Ruby",
    "rust": "Rust",
    "typescript": "TypeScript",
    "zig": "Zig",
}


class UnknownLanguage(ValueError):
    """Raised when a language has no template folder."""


def display_name(lang: str) -> str:
    return DISPLAY.get(lang, lang.capitalize())


def normalize(name: str) -> str:
    key = name.strip().lower()
    return ALIASES.get(key, key)


def discover(templates_dir: Path) -> list[str]:
    """Language names that have a template folder, sorted."""
    if not templates_dir.is_dir():
        return []
    return sorted(p.name for p in templates_dir.iterdir() if p.is_dir())


def parse_list(spec: str, available: list[str]) -> list[str]:
    """Turn "py,cpp rust" into ["python", "cpp", "rust"], de-duplicated."""
    out: list[str] = []
    for item in re.split(r"[,\s]+", spec.strip()):
        if not item:
            continue
        lang = normalize(item)
        if lang not in available:
            raise UnknownLanguage(f"Unknown language: {item}\nAvailable: {', '.join(available)}")
        if lang not in out:
            out.append(lang)
    return out


# ------------------------------------------------------------------
# .lang file
# ------------------------------------------------------------------


def read_langs(day_dir: Path) -> list[str]:
    path = day_dir / LANG_FILE
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_langs(day_dir: Path, langs: list[str]) -> None:
    """Write preference order, de-duplicated, with a trailing newline."""
    seen: set[str] = set()
    ordered = [lang for lang in langs if not (lang in seen or seen.add(lang))]
    if ordered:
        (day_dir / LANG_FILE).write_text("\n".join(ordered) + "\n", encoding="utf-8")


def merge_langs(day_dir: Path, chosen: list[str]) -> list[str]:
    """Add `chosen` to whatever the day already declared, keeping first-seen order."""
    merged = read_langs(day_dir) + chosen
    seen: set[str] = set()
    return [lang for lang in merged if not (lang in seen or seen.add(lang))]


def used_langs(year_dir: Path) -> list[str]:
    """Every language declared by any day of the year."""
    out: list[str] = []
    if not year_dir.is_dir():
        return out
    for day_dir in sorted(year_dir.iterdir()):
        if day_dir.is_dir():
            out.extend(read_langs(day_dir))
    return out


# ------------------------------------------------------------------
# Random choice
# ------------------------------------------------------------------


@dataclass
class RandomPicker:
    """Picks one language per day, optionally without repeating within a year."""

    pool: list[str]
    no_repeat: bool = False
    seed: int | None = None
    used: list[str] | None = None

    def __post_init__(self) -> None:
        if not self.pool:
            raise UnknownLanguage("No languages to pick from.")
        self._rng = random.Random(self.seed)
        self.used = list(self.used or [])
        self._wrapped = False

    def pick(self) -> str:
        candidates = self.pool
        if self.no_repeat:
            candidates = [lang for lang in self.pool if lang not in self.used]
            if not candidates:
                # Every language has had a turn: start a fresh round.
                self.used = []
                self._wrapped = True
                candidates = self.pool
        choice = self._rng.choice(candidates)
        self.used.append(choice)
        return choice

    @property
    def wrapped(self) -> bool:
        """True once the no-repeat pool was exhausted and reset."""
        return self._wrapped


# ------------------------------------------------------------------
# Templates
# ------------------------------------------------------------------


def template_files(templates_dir: Path, lang: str) -> list[Path]:
    folder = templates_dir / lang
    if not folder.is_dir():
        raise UnknownLanguage(f"No template folder for {lang!r}")
    return sorted(p for p in folder.iterdir() if p.is_file())


def render(text: str, year: int, day: int) -> str:
    return (
        text.replace("{{YEAR}}", str(year))
        .replace("{{DAY_PADDED}}", f"{day:02d}")
        .replace("{{DAY}}", str(day))
    )


@dataclass
class TemplateResult:
    created: list[str]
    skipped: list[str]


def create_templates(
    templates_dir: Path, lang: str, day_dir: Path, year: int, day: int
) -> TemplateResult:
    """Copy one language's templates into the day folder, expanding placeholders.

    Existing files are never overwritten - a solution in progress is sacred.
    """
    created: list[str] = []
    skipped: list[str] = []
    day_dir.mkdir(parents=True, exist_ok=True)

    for src in template_files(templates_dir, lang):
        dest = day_dir / src.name
        if dest.exists():
            skipped.append(src.name)
            continue
        dest.write_text(render(src.read_text(encoding="utf-8"), year, day), encoding="utf-8")
        if src.stat().st_mode & stat.S_IXUSR:
            dest.chmod(dest.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        created.append(src.name)

    return TemplateResult(created=created, skipped=skipped)
