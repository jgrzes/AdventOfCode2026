"""Interactive prompts, built with questionary."""

from __future__ import annotations

from dataclasses import dataclass, field

import questionary
from questionary import Choice, Separator

from . import languages, schedule

#: Advent of Code's own palette: gold stars on a dark sky, green highlights.
STYLE = questionary.Style(
    [
        ("qmark", "fg:#ffff66 bold"),
        ("question", "bold"),
        ("answer", "fg:#00cc00 bold"),
        ("pointer", "fg:#ffff66 bold"),
        ("highlighted", "fg:#ffff66 bold"),
        ("selected", "fg:#00cc00"),
        ("separator", "fg:#666666"),
        ("instruction", "fg:#888888"),
        ("disabled", "fg:#666666 italic"),
    ]
)


class Cancelled(Exception):
    """The user pressed Ctrl-C or Esc."""


def _ask(question):  # noqa: ANN001
    answer = question.ask()
    if answer is None:
        raise Cancelled
    return answer


# ------------------------------------------------------------------
# Day selection
# ------------------------------------------------------------------


@dataclass
class DaySelection:
    days: list[int]
    wait_for: int | None = None


def ask_year(default: int) -> int:
    years = sorted(schedule.valid_years(), reverse=True)
    choices = [
        Choice(
            title=f"{year}{'  (current event)' if year == schedule.current_year() else ''}",
            value=year,
        )
        for year in years[:6]
    ]
    choices.append(Choice(title="Other year...", value="other"))

    picked = _ask(
        questionary.select(
            "Which year?",
            choices=choices,
            default=next((c for c in choices if c.value == default), None),
            style=STYLE,
        )
    )
    if picked != "other":
        return int(picked)

    text = _ask(
        questionary.text(
            "Year:",
            validate=lambda v: (
                True
                if v.strip().isdigit() and int(v.strip()) in schedule.valid_years()
                else f"Enter a year between {schedule.FIRST_YEAR} and {schedule.current_year()}"
            ),
            style=STYLE,
        )
    )
    return int(text.strip())


def ask_days(year: int) -> DaySelection:
    """Today / all / a selection / a range / wait for the next one."""
    unlocked = schedule.unlocked_days(year)
    today = schedule.today_day(year)
    limit = schedule.max_day(year)

    choices: list[Choice | Separator] = []

    if today is not None and today in unlocked:
        choices.append(Choice(title=f"Today  (day {today})", value="today"))

    if unlocked:
        span = f"1-{unlocked[-1]}" if len(unlocked) > 1 else "1"
        choices.append(
            Choice(title=f"All unlocked days  ({span}, {len(unlocked)} total)", value="all")
        )
        choices.append(Choice(title="Select days...", value="select"))
        choices.append(Choice(title="Day range...", value="range"))
    else:
        choices.append(
            Choice(title="All unlocked days  (none yet)", value="all", disabled="not started")
        )

    next_day = (unlocked[-1] + 1) if unlocked else 1
    if next_day <= limit and year == schedule.current_year():
        countdown = schedule.format_countdown(schedule.time_until_unlock(year, next_day))
        choices.append(Separator())
        choices.append(
            Choice(
                title=f"Wait for day {next_day} and download at unlock  (in {countdown})",
                value="wait",
            )
        )

    mode = _ask(questionary.select(f"Which day of {year}?", choices=choices, style=STYLE))

    if mode == "today":
        return DaySelection(days=[today])  # type: ignore[list-item]
    if mode == "all":
        return DaySelection(days=unlocked)
    if mode == "wait":
        return DaySelection(days=[next_day], wait_for=next_day)

    if mode == "select":
        picked = _ask(
            questionary.checkbox(
                "Pick days:",
                choices=[Choice(title=f"Day {d:>2}", value=d) for d in unlocked],
                validate=lambda sel: True if sel else "Select at least one day",
                style=STYLE,
            )
        )
        return DaySelection(days=sorted(picked))

    text = _ask(
        questionary.text(
            f"Range (e.g. 3-7, or 1,4,9) within 1-{unlocked[-1]}:",
            validate=lambda v: (
                True if parse_days(v, unlocked[-1]) else "Use formats like 3-7 or 1,4,9"
            ),
            style=STYLE,
        )
    )
    return DaySelection(days=parse_days(text, unlocked[-1]))


def parse_days(spec: str, limit: int) -> list[int]:
    """Parse "3-7", "1,4,9" or "2 5" into a sorted day list. [] when invalid."""
    days: set[int] = set()
    for chunk in spec.replace(",", " ").split():
        if "-" in chunk.lstrip("-"):
            start, _, end = chunk.partition("-")
            if not (start.strip().isdigit() and end.strip().isdigit()):
                return []
            lo, hi = int(start), int(end)
            if lo > hi:
                lo, hi = hi, lo
            days.update(range(lo, hi + 1))
        elif chunk.isdigit():
            days.add(int(chunk))
        else:
            return []
    valid = sorted(d for d in days if 1 <= d <= limit)
    return valid


# ------------------------------------------------------------------
# Language selection
# ------------------------------------------------------------------


@dataclass
class LanguageSelection:
    langs: list[str] = field(default_factory=list)
    random: bool = False
    random_pool: list[str] = field(default_factory=list)
    no_repeat: bool = False


def _lang_choices(available: list[str], checked: list[str]) -> list[Choice]:
    return [
        Choice(
            title=languages.display_name(lang),
            value=lang,
            checked=lang in checked,
        )
        for lang in available
    ]


def ask_languages(available: list[str], defaults: list[str]) -> LanguageSelection:
    """Every language is listed; random is offered as its own mode."""
    pretty_defaults = ", ".join(languages.display_name(lang) for lang in defaults) or "none"

    mode = _ask(
        questionary.select(
            "Which language?",
            choices=[
                Choice(title=f"My defaults  ({pretty_defaults})", value="defaults"),
                Choice(title="Pick from the full list...", value="pick"),
                Separator(),
                Choice(title="Random  - one per day, any language", value="random"),
                Choice(
                    title="Random without repeats  - skip languages already used this year",
                    value="random-no-repeat",
                ),
                Choice(title="Random from a shortlist...", value="random-from"),
                Separator(),
                Choice(title="None  - just download, no template files", value="none"),
            ],
            style=STYLE,
        )
    )

    if mode == "defaults":
        return LanguageSelection(langs=list(defaults))

    if mode == "none":
        return LanguageSelection()

    if mode == "pick":
        picked = _ask(
            questionary.checkbox(
                "Languages (space to toggle, enter to confirm):",
                choices=_lang_choices(available, defaults),
                validate=lambda sel: True if sel else "Select at least one language",
                style=STYLE,
            )
        )
        return LanguageSelection(langs=list(picked))

    if mode == "random":
        return LanguageSelection(random=True, random_pool=list(available))

    if mode == "random-no-repeat":
        return LanguageSelection(random=True, random_pool=list(available), no_repeat=True)

    pool = _ask(
        questionary.checkbox(
            "Shortlist to draw from:",
            choices=_lang_choices(available, available),
            validate=lambda sel: True if len(sel) >= 1 else "Pick at least one language",
            style=STYLE,
        )
    )
    no_repeat = _ask(
        questionary.confirm("Avoid languages already used this year?", default=False, style=STYLE)
    )
    return LanguageSelection(random=True, random_pool=list(pool), no_repeat=no_repeat)


# ------------------------------------------------------------------
# Small shared prompts
# ------------------------------------------------------------------


def ask_action() -> str:
    return _ask(
        questionary.select(
            "What would you like to do?",
            choices=[
                Choice(title="Download puzzles", value="get"),
                Choice(title="Run a solution", value="run"),
                Choice(title="Race all languages for a day", value="bench"),
                Choice(title="Submit an answer", value="submit"),
                Choice(title="Show progress", value="status"),
                Separator(),
                Choice(title="Check toolchains", value="doctor"),
                Choice(title="Remove build artifacts", value="clean"),
                Separator(),
                Choice(title="Quit", value="quit"),
            ],
            style=STYLE,
        )
    )


def ask_extras(force_default: bool = False) -> dict[str, bool]:
    picked = _ask(
        questionary.checkbox(
            "Anything else?",
            choices=[
                Choice(
                    title="Extract example.txt from the puzzle text",
                    value="example",
                    checked=True,
                ),
                Choice(
                    title="Re-download files that already exist",
                    value="force",
                    checked=force_default,
                ),
            ],
            style=STYLE,
        )
    )
    return {"example": "example" in picked, "force": "force" in picked}


def ask_single_day(year: int, candidates: list[int], message: str = "Which day?") -> int:
    if not candidates:
        raise Cancelled
    today = schedule.today_day(year)
    default = next((c for c in [today] if c in candidates), candidates[-1])
    choices = [Choice(title=f"Day {d:>2}", value=d) for d in candidates]
    return int(
        _ask(
            questionary.select(
                message,
                choices=choices,
                default=next((c for c in choices if c.value == default), None),
                style=STYLE,
            )
        )
    )


def ask_one_language(available: list[str], default: str | None = None) -> str:
    choices = [Choice(title=languages.display_name(lang), value=lang) for lang in available]
    return str(
        _ask(
            questionary.select(
                "Which language?",
                choices=choices,
                default=next((c for c in choices if c.value == default), None),
                style=STYLE,
            )
        )
    )


def ask_part(solved: list[int]) -> int:
    choices = []
    for part in (1, 2):
        done = " (already solved)" if part in solved else ""
        choices.append(Choice(title=f"Part {part}{done}", value=part))
    return int(_ask(questionary.select("Which part?", choices=choices, style=STYLE)))


def ask_answer(previous: list[str]) -> str:
    hint = f"  already tried: {', '.join(previous)}" if previous else ""
    return str(
        _ask(
            questionary.text(
                f"Answer{hint}:",
                validate=lambda v: True if v.strip() else "Enter an answer",
                style=STYLE,
            )
        )
    ).strip()


def confirm(message: str, default: bool = True) -> bool:
    return bool(_ask(questionary.confirm(message, default=default, style=STYLE)))
