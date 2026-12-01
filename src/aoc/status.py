"""The progress table."""

from __future__ import annotations

from rich.console import Console
from rich.table import Table

from . import languages, runner, schedule
from .config import Config
from .core import EXAMPLE_NAME, INPUT_NAME, README_NAME
from .puzzle import has_part_two
from .state import DayState

YES = "[green]+[/green]"
NO = "[dim]-[/dim]"
STAR = "[yellow]*[/yellow]"


def build_table(config: Config, year: int, stars: dict[int, int] | None = None) -> Table:
    table = Table(
        title=f"Advent of Code {year}",
        title_style="bold yellow",
        header_style="bold",
        expand=False,
    )
    table.add_column("Day", justify="right")
    table.add_column("Stars", justify="center")
    table.add_column("Input", justify="center")
    table.add_column("Text", justify="center")
    table.add_column("Example", justify="center")
    table.add_column("Languages")

    unlocked = set(schedule.unlocked_days(year))
    stars = stars or {}

    for day in range(1, schedule.max_day(year) + 1):
        day_dir = config.day_dir(day, year)

        if day not in unlocked:
            countdown = schedule.format_countdown(schedule.time_until_unlock(year, day))
            table.add_row(
                f"[dim]{day:>2}[/dim]",
                NO,
                NO,
                NO,
                NO,
                f"[dim]locked, in {countdown}[/dim]",
            )
            continue

        input_path = day_dir / INPUT_NAME
        readme_path = day_dir / README_NAME
        example_path = day_dir / EXAMPLE_NAME

        has_input = input_path.is_file() and input_path.stat().st_size > 0
        if readme_path.is_file():
            both = has_part_two(readme_path.read_text(encoding="utf-8"))
            text_cell = "[green]1+2[/green]" if both else "[yellow]1[/yellow]"
        else:
            text_cell = NO

        star_count = stars.get(day, 0)
        if star_count == 0:
            state = DayState.load(day_dir)
            star_count = len(state.solved)
        star_cell = STAR * star_count if star_count else NO

        present = runner.present_languages(day_dir)
        declared = languages.read_langs(day_dir)
        primary = next((lang for lang in declared if lang in present), None)

        parts = []
        for lang in present:
            name = languages.display_name(lang)
            parts.append(f"[bold green]{name}[/bold green]" if lang == primary else name)
        lang_cell = ", ".join(parts) if parts else NO

        table.add_row(
            f"{day:>2}",
            star_cell,
            YES if has_input else NO,
            text_cell,
            YES if example_path.is_file() else NO,
            lang_cell,
        )

    return table


def print_status(
    config: Config, year: int, stars: dict[int, int] | None = None, console: Console | None = None
) -> None:
    console = console or Console()
    console.print(build_table(config, year, stars))

    used = languages.used_langs(config.year_dir(year))
    if used:
        counts: dict[str, int] = {}
        for lang in used:
            counts[lang] = counts.get(lang, 0) + 1
        summary = ", ".join(
            f"{languages.display_name(lang)} x{count}"
            for lang, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        )
        console.print(f"\n[bold]Languages used this year:[/bold] {summary}")

    available = languages.discover(config.templates_dir)
    unused = [lang for lang in available if lang not in set(used)]
    if unused:
        console.print(
            "[bold]Not used yet:[/bold] "
            + ", ".join(languages.display_name(lang) for lang in unused)
        )
