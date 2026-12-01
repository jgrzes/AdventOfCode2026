"""Downloading a day: input, description, example and solution templates."""

from __future__ import annotations

import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import languages, puzzle, schedule
from .client import AocClient
from .config import Config

#: Puzzle data belongs to Eric Wastl and must not be republished.
GITIGNORE_PATTERNS = (
    ".env",
    "input.txt",
    "example.txt",
    ".aoc.json",
)

INPUT_NAME = "input.txt"
README_NAME = "README.md"
EXAMPLE_NAME = "example.txt"


@dataclass
class DayReport:
    year: int
    day: int
    input_downloaded: bool = False
    input_skipped: bool = False
    readme_written: bool = False
    readme_parts: int = 0
    readme_skipped: bool = False
    example_written: bool = False
    langs: list[str] = field(default_factory=list)
    created_files: list[str] = field(default_factory=list)
    skipped_files: list[str] = field(default_factory=list)
    random_pick: str | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def ensure_gitignore(root: Path) -> list[str]:
    """Make sure puzzle data and secrets stay out of git. Returns added patterns."""
    try:
        inside = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
        )
        if inside.returncode != 0:
            return []
        gitignore = Path(inside.stdout.strip()) / ".gitignore"
    except (OSError, subprocess.SubprocessError):
        return []

    existing = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.is_file() else []
    present = {line.strip() for line in existing}
    missing = [p for p in GITIGNORE_PATTERNS if p not in present]
    if not missing:
        return []

    with gitignore.open("a", encoding="utf-8") as fh:
        if existing and existing[-1].strip():
            fh.write("\n")
        for pattern in missing:
            fh.write(pattern + "\n")
    return missing


def wait_for_unlock(
    year: int,
    day: int,
    *,
    on_tick=None,
    poll_seconds: float = 1.0,
) -> None:
    """Block until the puzzle unlocks.

    Nothing is requested from the site while waiting, and a few seconds of
    slack are added after midnight so the first request is not the very first
    one the server sees.
    """
    grace = 3.0
    while True:
        remaining = schedule.time_until_unlock(year, day).total_seconds()
        if remaining <= 0:
            break
        if on_tick is not None:
            on_tick(remaining)
        time.sleep(min(poll_seconds, remaining))
    time.sleep(grace)


def download_day(
    config: Config,
    client: AocClient,
    year: int,
    day: int,
    *,
    langs: list[str],
    picker: languages.RandomPicker | None = None,
    force: bool = False,
    want_example: bool = True,
) -> DayReport:
    """Fetch one day and lay out its folder. Nothing is written until the
    network part has succeeded, so a failure leaves no half-written day."""
    report = DayReport(year=year, day=day)
    day_dir = config.day_dir(day, year)
    input_path = day_dir / INPUT_NAME
    readme_path = day_dir / README_NAME
    example_path = day_dir / EXAMPLE_NAME

    need_input = force or not (input_path.is_file() and input_path.stat().st_size > 0)
    need_readme = force or not (
        readme_path.is_file() and puzzle.has_part_two(readme_path.read_text(encoding="utf-8"))
    )
    need_example = want_example and (force or not example_path.is_file())
    need_html = need_readme or need_example

    html = ""
    new_input = ""

    try:
        if need_html:
            html = client.puzzle_html(year, day)
        if need_input:
            new_input = client.puzzle_input(year, day)
    except Exception as exc:  # noqa: BLE001 - reported per day, never fatal
        report.error = str(exc)
        return report

    day_dir.mkdir(parents=True, exist_ok=True)

    # Input
    if need_input:
        input_path.write_text(new_input, encoding="utf-8")
        report.input_downloaded = True
    else:
        report.input_skipped = True

    # Description
    if need_readme and html:
        parts = puzzle.count_articles(html)
        if readme_path.is_file() and not force and parts < 2:
            report.readme_skipped = True
            report.readme_parts = 1
        else:
            try:
                readme_path.write_text(
                    puzzle.to_markdown(html, year, day, config.base_url), encoding="utf-8"
                )
                report.readme_written = True
                report.readme_parts = parts
            except ValueError as exc:
                report.error = str(exc)
    elif not need_readme:
        report.readme_skipped = True
        report.readme_parts = 2

    # Example input
    if need_example and html:
        example = puzzle.extract_example(html)
        if example:
            example_path.write_text(example, encoding="utf-8")
            report.example_written = True

    # Templates
    chosen = list(langs)
    if picker is not None:
        saved = languages.read_langs(day_dir)
        if saved:
            chosen.extend(saved)
        else:
            pick = picker.pick()
            report.random_pick = pick
            chosen.append(pick)

    seen: set[str] = set()
    chosen = [lang for lang in chosen if not (lang in seen or seen.add(lang))]

    languages.write_langs(day_dir, languages.merge_langs(day_dir, chosen))
    report.langs = chosen

    for lang in chosen:
        result = languages.create_templates(config.templates_dir, lang, day_dir, year, day)
        report.created_files.extend(result.created)
        report.skipped_files.extend(result.skipped)

    return report
