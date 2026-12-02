"""Command line interface.

Run `aoc` with no arguments for the interactive wizard, or use the
subcommands directly for scripting.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from . import languages, prompts, runner, schedule, status
from .client import AocClient, AocError, NotLoggedIn, Verdict
from .config import Config
from .core import (
    EXAMPLE_NAME,
    INPUT_NAME,
    DayReport,
    download_day,
    ensure_gitignore,
    wait_for_unlock,
)
from .prompts import Cancelled
from .state import DayState

console = Console()
err_console = Console(stderr=True)


def info(message: str) -> None:
    console.print(f"[blue][*][/blue] {message}")


def success(message: str) -> None:
    console.print(f"[green][+][/green] {message}")


def warning(message: str) -> None:
    console.print(f"[yellow][!][/yellow] {message}")


def error(message: str) -> None:
    err_console.print(f"[red][-][/red] {message}")


class UsageError(Exception):
    """A problem with what the user asked for, reported without a traceback."""


# ------------------------------------------------------------------
# Shared helpers
# ------------------------------------------------------------------


def make_client(config: Config) -> AocClient:
    if not config.session:
        raise UsageError(
            "No session cookie. Copy .env.example to .env and set AOC_SESSION "
            "(browser devtools -> Application -> Cookies -> session)."
        )
    return AocClient(config.session, config.user_agent, config.base_url)


def resolve_year(config: Config, value: int | None) -> int:
    year = value if value is not None else config.year
    if year not in schedule.valid_years():
        raise UsageError(
            f"Invalid year: {year} "
            f"(Advent of Code runs from {schedule.FIRST_YEAR} to {schedule.current_year()})."
        )
    return year


def available_languages(config: Config) -> list[str]:
    available = languages.discover(config.templates_dir)
    if not available:
        raise UsageError(f"No templates found in {config.templates_dir}")
    return available


def default_languages(config: Config, available: list[str]) -> list[str]:
    """Languages from AOC_LANG, ignoring any that have no template."""
    normalized = (languages.normalize(lang) for lang in config.langs)
    return [lang for lang in normalized if lang in available]


def countdown_to(year: int, day: int) -> None:
    label = f"Day {day} of {year} unlocks at 06:00 Polish time"
    with Live(console=console, refresh_per_second=4, transient=True) as live:

        def tick(remaining: float) -> None:
            delta = schedule.time_until_unlock(year, day)
            live.update(
                Text.assemble(
                    ("[*] ", "blue"),
                    (f"{label} - ", ""),
                    (schedule.format_countdown(delta), "bold yellow"),
                )
            )

        wait_for_unlock(year, day, on_tick=tick)
    success(f"Day {day} is live.")


def report_day(report: DayReport) -> None:
    console.print()
    info(f"[bold]Advent of Code {report.year} - Day {report.day}[/bold]")

    if not report.ok:
        error(report.error or "unknown error")
        return

    if report.input_downloaded:
        success("Input downloaded.")
    elif report.input_skipped:
        warning("Input already exists. Skipping.")

    if report.readme_written:
        both = report.readme_parts >= 2
        success(f"Problem description saved ({'parts 1 and 2' if both else 'part 1'}).")
    elif report.readme_skipped:
        if report.readme_parts >= 2:
            warning("Description already has both parts. Skipping.")
        else:
            info("Description is up to date (part 2 not unlocked yet).")

    if report.example_written:
        success(f"Example input saved to {EXAMPLE_NAME}.")

    if report.random_pick:
        info(f"Random language: [bold]{languages.display_name(report.random_pick)}[/bold]")

    for name in report.created_files:
        success(f"Created {name}.")
    for name in report.skipped_files:
        warning(f"{name} already exists. Skipping.")

    if report.langs:
        pretty = ", ".join(languages.display_name(lang) for lang in report.langs)
        info(f"Languages: {pretty}")


# ------------------------------------------------------------------
# get
# ------------------------------------------------------------------


def command_get(config: Config, args: argparse.Namespace) -> int:
    available = available_languages(config)
    year = resolve_year(config, args.year)

    selection: prompts.LanguageSelection | None = None
    wait_for: int | None = None

    if args.interactive:
        year = prompts.ask_year(year)
        day_selection = prompts.ask_days(year)
        days = day_selection.days
        wait_for = day_selection.wait_for
        selection = prompts.ask_languages(available, default_languages(config, available))
        extras = prompts.ask_extras(force_default=args.force)
        args.force = extras["force"]
        args.no_example = not extras["example"]
    else:
        days = resolve_days(args, year)

    # Languages
    if selection is None:
        selection = languages_from_args(config, args, available)

    picker: languages.RandomPicker | None = None
    if selection.random:
        picker = languages.RandomPicker(
            pool=selection.random_pool or available,
            no_repeat=selection.no_repeat,
            seed=args.seed,
            used=languages.used_langs(config.year_dir(year)) if selection.no_repeat else None,
        )

    if args.wait and not args.interactive:
        wait_for = max(days) if days else schedule.last_unlocked(year) + 1

    if wait_for is not None and not schedule.is_unlocked(year, wait_for):
        if wait_for > schedule.max_day(year):
            raise UsageError(f"Advent of Code {year} has no day {wait_for}.")
        countdown_to(year, wait_for)

    # Drop days that are still locked.
    runnable: list[int] = []
    for day in days:
        if day < 1 or day > schedule.max_day(year):
            warning(
                f"Invalid day: {day} (Advent of Code {year} has "
                f"days 1-{schedule.max_day(year)}, skipping)"
            )
        elif not schedule.is_unlocked(year, day):
            warning(f"Day {day} is not unlocked yet (skipping)")
        else:
            runnable.append(day)

    if not runnable:
        if not schedule.unlocked_days(year):
            warning(f"Advent of Code {year} has not started yet.")
            return 0
        raise UsageError("No days to download.")

    added = ensure_gitignore(config.root)
    for pattern in added:
        info(f"Added '{pattern}' to .gitignore")

    failed = 0
    with make_client(config) as client:
        for day in runnable:
            report = download_day(
                config,
                client,
                year,
                day,
                langs=list(selection.langs),
                picker=picker,
                force=args.force,
                want_example=not args.no_example,
            )
            report_day(report)
            if report.ok:
                success(f"Day {day} completed!")
            else:
                failed += 1

    if picker is not None and picker.wrapped:
        warning("Every language in the pool had a turn - starting a new round.")

    console.print()
    console.rule(style="dim")
    if failed:
        warning(f"Finished with {failed} error(s).")
        return 1
    success("Advent of Code download finished!")
    return 0


def resolve_days(args: argparse.Namespace, year: int) -> list[int]:
    unlocked = schedule.unlocked_days(year)

    if args.days:
        days: list[int] = []
        for item in args.days:
            parsed = prompts.parse_days(item, schedule.max_day(year))
            if not parsed:
                raise UsageError(f"Cannot read day {item!r}. Use formats like 5, 3-7 or 1,4,9.")
            days.extend(parsed)
        return sorted(set(days))

    if args.today:
        today = schedule.today_day(year)
        if today is None:
            raise UsageError(f"No Advent of Code puzzle unlocks today for {year}.")
        return [today]

    # Default, like the old script: every unlocked day.
    return unlocked


def languages_from_args(
    config: Config, args: argparse.Namespace, available: list[str]
) -> prompts.LanguageSelection:
    chosen: list[str] = []
    for spec in args.lang or []:
        for lang in languages.parse_list(spec, available):
            if lang not in chosen:
                chosen.append(lang)

    if args.random or args.random_from:
        pool = languages.parse_list(args.random_from, available) if args.random_from else available
        return prompts.LanguageSelection(
            langs=chosen, random=True, random_pool=pool, no_repeat=args.no_repeat
        )

    if chosen:
        return prompts.LanguageSelection(langs=chosen)

    if args.no_lang:
        return prompts.LanguageSelection()

    return prompts.LanguageSelection(langs=default_languages(config, available))


# ------------------------------------------------------------------
# run / bench
# ------------------------------------------------------------------


def pick_day_dir(config: Config, year: int, day: int) -> Path:
    day_dir = config.day_dir(day, year)
    if not day_dir.is_dir():
        raise UsageError(f"No folder for day {day} of {year}. Try: aoc get {day}")
    return day_dir


def input_for(day_dir: Path, use_example: bool) -> Path:
    name = EXAMPLE_NAME if use_example else INPUT_NAME
    path = day_dir / name
    if not path.is_file():
        hint = "aoc get --force" if use_example else "aoc get"
        raise UsageError(f"Missing {path}. Try: {hint}")
    return path


def days_with_folders(config: Config, year: int) -> list[int]:
    year_dir = config.year_dir(year)
    if not year_dir.is_dir():
        return []
    return sorted(int(p.name) for p in year_dir.iterdir() if p.is_dir() and p.name.isdigit())


def command_run(config: Config, args: argparse.Namespace) -> int:
    year = resolve_year(config, args.year)

    day = args.day
    if day is None:
        if args.interactive:
            day = prompts.ask_single_day(year, days_with_folders(config, year))
        else:
            day = schedule.today_day(year) or schedule.last_unlocked(year)
    if not day:
        raise UsageError("No day to run. Pass a day number.")

    day_dir = pick_day_dir(config, year, day)
    present = runner.present_languages(day_dir)
    if not present:
        raise UsageError(f"No solution source in {day_dir}. Try: aoc get {day}")

    if args.lang:
        lang = languages.normalize(args.lang)
        if lang not in present:
            raise UsageError(
                f"No {languages.display_name(lang)} source in {day_dir}. "
                f"Present: {', '.join(languages.display_name(x) for x in present)}"
            )
    elif args.interactive:
        lang = prompts.ask_one_language(present, default=_preferred(day_dir, present))
    else:
        lang = _preferred(day_dir, present) or present[0]

    input_path = input_for(day_dir, args.example)

    console.print(
        f"[bold]==>[/bold] {day_dir.relative_to(config.root)} "
        f"[[bold green]{languages.display_name(lang)}[/bold green]]"
        + ("  [dim](example)[/dim]" if args.example else "")
    )

    try:
        if args.build_only:
            seconds = runner.build(day_dir, lang)
            success(f"Built in {seconds:.2f}s." if seconds else "Nothing to build.")
            return 0
        outcome = runner.run(day_dir, lang, input_path, capture=False)
    except runner.RunError as exc:
        raise UsageError(str(exc)) from exc

    if outcome.build_seconds:
        info(f"Built in {outcome.build_seconds:.2f}s.")
    if outcome.ok:
        success(f"Finished in {outcome.seconds:.3f}s.")
    else:
        error(f"Exited with code {outcome.returncode} after {outcome.seconds:.3f}s.")
    return outcome.returncode


def _preferred(day_dir: Path, present: list[str]) -> str | None:
    """First language declared in .lang that actually has a source file."""
    return next((lang for lang in languages.read_langs(day_dir) if lang in present), None)


def command_bench(config: Config, args: argparse.Namespace) -> int:
    year = resolve_year(config, args.year)

    day = args.day
    if day is None:
        if args.interactive:
            day = prompts.ask_single_day(year, days_with_folders(config, year))
        else:
            day = schedule.today_day(year) or schedule.last_unlocked(year)
    if not day:
        raise UsageError("No day to benchmark. Pass a day number.")

    day_dir = pick_day_dir(config, year, day)
    present = runner.present_languages(day_dir)
    if args.lang:
        wanted = languages.parse_list(",".join(args.lang), present)
    else:
        wanted = present
    if not wanted:
        raise UsageError(f"No solution source in {day_dir}. Try: aoc get {day}")

    input_path = input_for(day_dir, args.example)
    info(f"Racing {len(wanted)} language(s) on {day_dir.relative_to(config.root)}")

    results: list[tuple[str, runner.RunOutcome | str]] = []
    for lang in wanted:
        console.print(f"  [dim]running[/dim] {languages.display_name(lang)}...")
        try:
            results.append((lang, runner.run(day_dir, lang, input_path, capture=True)))
        except runner.RunError as exc:
            results.append((lang, str(exc)))

    table = Table(title=f"Day {day} of {year}", header_style="bold", title_style="bold yellow")
    table.add_column("Language")
    table.add_column("Run", justify="right")
    table.add_column("Build", justify="right")
    table.add_column("Output")

    ok = [(lang, out) for lang, out in results if isinstance(out, runner.RunOutcome) and out.ok]
    fastest = min((out.seconds for _, out in ok), default=None)

    def sort_key(item: tuple[str, runner.RunOutcome | str]) -> tuple[int, float]:
        _, out = item
        if isinstance(out, runner.RunOutcome) and out.ok:
            return (0, out.seconds)
        return (1, 0.0)

    for lang, out in sorted(results, key=sort_key):
        name = languages.display_name(lang)
        if isinstance(out, str):
            table.add_row(name, "[red]error[/red]", "-", f"[red]{out.splitlines()[0]}[/red]")
            continue
        if not out.ok:
            table.add_row(
                name,
                f"[red]{out.seconds:.3f}s[/red]",
                f"{out.build_seconds:.2f}s" if out.build_seconds else "-",
                f"[red]exit {out.returncode}[/red]",
            )
            continue
        marker = " [yellow](fastest)[/yellow]" if out.seconds == fastest else ""
        answer = " / ".join(
            line.strip() for line in out.stdout.strip().splitlines() if line.strip()
        )
        table.add_row(
            name,
            f"{out.seconds:.3f}s{marker}",
            f"{out.build_seconds:.2f}s" if out.build_seconds else "-",
            answer[:60] or "[dim](no output)[/dim]",
        )

    console.print()
    console.print(table)

    answers = {
        tuple(line.strip() for line in out.stdout.strip().splitlines() if line.strip())
        for _, out in ok
    }
    if len(answers) > 1:
        warning("The languages disagree on the answer.")
        return 1
    return 0


# ------------------------------------------------------------------
# submit
# ------------------------------------------------------------------


def command_submit(config: Config, args: argparse.Namespace) -> int:
    year = resolve_year(config, args.year)

    day = args.day
    if day is None:
        candidates = days_with_folders(config, year) or schedule.unlocked_days(year)
        if args.interactive:
            day = prompts.ask_single_day(year, candidates, "Submit for which day?")
        else:
            day = schedule.today_day(year) or schedule.last_unlocked(year)
    if not day:
        raise UsageError("No day to submit for. Pass a day number.")

    day_dir = config.day_dir(day, year)
    state = DayState.load(day_dir)

    part = args.part
    if part is None:
        if args.interactive:
            part = prompts.ask_part(state.solved)
        else:
            part = 2 if 1 in state.solved else 1
        info(f"Submitting part {part}.")

    answer = args.answer
    if answer is None:
        if not args.interactive:
            raise UsageError("No answer given. Pass it as an argument or run `aoc` interactively.")
        answer = prompts.ask_answer(state.wrong_answers(part))
    answer = answer.strip()

    known = state.verdict_for(part, answer)
    if known and not args.force:
        if known == "correct":
            warning(f"{answer!r} was already accepted for part {part}.")
            return 0
        raise UsageError(
            f"{answer!r} was already submitted for part {part} and judged {known!r}. "
            "Use --force to send it again."
        )

    # Submitting is rate limited by the site and cannot be taken back.
    if not args.yes:
        if not sys.stdin.isatty():
            raise UsageError("Refusing to submit without confirmation. Pass --yes.")
        if not prompts.confirm(
            f"Submit {answer!r} as the answer to {year} day {day} part {part}?", default=True
        ):
            info("Not submitted.")
            return 0

    with make_client(config) as client:
        result = client.submit(year, day, part, answer)

    if result.conclusive:
        day_dir.mkdir(parents=True, exist_ok=True)
        state.record(part, answer, result.verdict.value, solved=result.ok)

    if result.verdict is Verdict.CORRECT:
        success(f"Correct! Part {part} of day {day} is done.")
    elif result.verdict is Verdict.TOO_HIGH:
        error(f"Wrong - {answer} is too high.")
    elif result.verdict is Verdict.TOO_LOW:
        error(f"Wrong - {answer} is too low.")
    elif result.verdict is Verdict.WRONG:
        error(f"Wrong answer: {answer}")
    elif result.verdict is Verdict.RATE_LIMITED:
        wait = result.wait_seconds
        warning(
            f"Submitted too recently - wait {wait}s and try again."
            if wait
            else "Submitted too recently - wait a bit and try again."
        )
    elif result.verdict is Verdict.ALREADY_SOLVED:
        warning("That part does not need an answer (already solved, or the other part is open).")
    else:
        warning("Could not read the response.")

    console.print(f"[dim]{result.message[:400]}[/dim]")
    return 0 if result.ok else 1


# ------------------------------------------------------------------
# status / langs
# ------------------------------------------------------------------


def command_status(config: Config, args: argparse.Namespace) -> int:
    year = resolve_year(config, args.year)

    stars: dict[int, int] | None = None
    if not args.offline and config.session:
        try:
            with make_client(config) as client:
                stars = client.stars(year)
        except (AocError, UsageError) as exc:
            warning(f"Could not read stars from the site: {exc}")

    status.print_status(config, year, stars, console=console)
    return 0


def command_langs(config: Config, args: argparse.Namespace) -> int:
    available = available_languages(config)
    if args.plain:
        for lang in available:
            print(lang)
        return 0

    used = languages.used_langs(config.year_dir(resolve_year(config, args.year)))
    table = Table(header_style="bold", title="Template languages", title_style="bold yellow")
    table.add_column("Name")
    table.add_column("Key")
    table.add_column("Aliases")
    table.add_column("Used this year", justify="right")

    aliases: dict[str, list[str]] = {}
    for alias, target in languages.ALIASES.items():
        aliases.setdefault(target, []).append(alias)

    for lang in available:
        count = used.count(lang)
        table.add_row(
            languages.display_name(lang),
            lang,
            ", ".join(sorted(aliases.get(lang, []))) or "-",
            str(count) if count else "[dim]0[/dim]",
        )
    console.print(table)
    return 0


# ------------------------------------------------------------------
# doctor / clean
# ------------------------------------------------------------------


def command_doctor(config: Config, args: argparse.Namespace) -> int:
    available = available_languages(config)
    statuses = runner.check_toolchains([lang for lang in runner.SOURCE_NAMES if lang in available])

    table = Table(header_style="bold", title="Toolchains", title_style="bold yellow")
    table.add_column("Language")
    table.add_column("Tool")
    table.add_column("Status")
    table.add_column("Version")

    for status_row in statuses:
        if status_row.ok:
            state = "[green]ok[/green]"
            version = status_row.version or "[dim]unknown[/dim]"
        else:
            state = "[red]missing[/red]"
            version = "[dim]-[/dim]"
        table.add_row(languages.display_name(status_row.lang), status_row.tool, state, version)

    console.print(table)

    missing = [s.lang for s in statuses if not s.ok]
    if missing:
        names = ", ".join(languages.display_name(lang) for lang in missing)
        warning(f"Not installed: {names}")
        info("Those languages can still be scaffolded, they just cannot be run here.")
        return 1

    success("Every language can be built and run here.")
    return 0


def command_clean(config: Config, args: argparse.Namespace) -> int:
    year = resolve_year(config, args.year)
    artifacts = runner.find_artifacts(config.year_dir(year))

    if not artifacts:
        info(f"Nothing to clean in {config.year_dir(year).name}.")
        return 0

    total = sum(path.stat().st_size for path in artifacts)
    console.print(f"[bold]{len(artifacts)} build artifact(s)[/bold], {total / 1024:.0f} KiB:")
    for path in artifacts:
        console.print(f"  [dim]{path.relative_to(config.root)}[/dim]")

    if not args.yes:
        if not sys.stdin.isatty():
            raise UsageError("Refusing to delete without confirmation. Pass --yes.")
        if not prompts.confirm("Delete these?", default=True):
            info("Nothing deleted.")
            return 0

    removed = 0
    for path in artifacts:
        try:
            path.unlink()
            removed += 1
        except OSError as exc:
            error(f"Could not remove {path.name}: {exc}")

    success(f"Removed {removed} file(s).")
    return 0


# ------------------------------------------------------------------
# Interactive wizard
# ------------------------------------------------------------------


def wizard(config: Config) -> int:
    console.print("[bold yellow]Advent of Code[/bold yellow]\n")

    action = prompts.ask_action()
    if action == "quit":
        return 0

    args = argparse.Namespace(
        year=None,
        days=[],
        today=False,
        all=False,
        lang=[],
        no_lang=False,
        random=False,
        random_from=None,
        no_repeat=False,
        seed=None,
        force=False,
        no_example=False,
        wait=False,
        interactive=True,
        day=None,
        example=False,
        build_only=False,
        part=None,
        answer=None,
        yes=False,
        offline=False,
        plain=False,
    )

    if action == "get":
        return command_get(config, args)
    if action == "run":
        return command_run(config, args)
    if action == "bench":
        return command_bench(config, args)
    if action == "submit":
        return command_submit(config, args)
    if action == "status":
        return command_status(config, args)
    if action == "doctor":
        return command_doctor(config, args)
    if action == "clean":
        return command_clean(config, args)
    return 0


# ------------------------------------------------------------------
# Argument parsing
# ------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aoc",
        description="Advent of Code helper. Run with no arguments for the interactive wizard.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""examples:
  aoc                            interactive wizard
  aoc get                        every unlocked day, default languages
  aoc get 5                      day 5
  aoc get 1 3-7                  days 1 and 3 to 7
  aoc get --today -l rust        today's puzzle with a Rust template
  aoc get --random --no-repeat   one new random language per day
  aoc get --wait                 wait for the next unlock, then download
  aoc run 5 --lang rust          build and run day 5
  aoc run 5 --example            run against example.txt
  aoc bench 5                    race every language present for day 5
  aoc submit 5 --part 1 12345    send an answer
  aoc status                     progress table
  aoc doctor                     which toolchains are installed
  aoc clean                      remove build artifacts
""",
    )
    parser.add_argument("-y", "--year", type=int, help="event year (default: AOC_YEAR)")
    sub = parser.add_subparsers(dest="command")

    # get
    get = sub.add_parser("get", help="download puzzles and create templates")
    get.add_argument("days", nargs="*", help="day numbers, ranges like 3-7, or lists like 1,4,9")
    get.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    get.add_argument("--today", action="store_true", help="only today's puzzle")
    get.add_argument("--all", action="store_true", help="every unlocked day (the default)")
    get.add_argument(
        "-l",
        "--lang",
        action="append",
        metavar="LANGS",
        help="languages for the templates, comma separated; repeatable",
    )
    get.add_argument("--no-lang", action="store_true", help="download only, no template files")
    get.add_argument("-r", "--random", action="store_true", help="one random language per day")
    get.add_argument(
        "--random-from", metavar="LANGS", help="draw the random language from this list"
    )
    get.add_argument(
        "--no-repeat",
        action="store_true",
        help="with random: skip languages used this year",
    )
    get.add_argument("--seed", type=int, help="make the random choice reproducible")
    get.add_argument("-f", "--force", action="store_true", help="re-download existing files")
    get.add_argument("--no-example", action="store_true", help="do not write example.txt")
    get.add_argument("--wait", action="store_true", help="wait for the unlock, then download")
    get.add_argument("-i", "--interactive", action="store_true", help="ask instead of using flags")

    # run
    run_cmd = sub.add_parser("run", help="build and run a solution")
    run_cmd.add_argument("day", nargs="?", type=int)
    run_cmd.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    run_cmd.add_argument("-l", "--lang", help="language to run (default: from .lang)")
    run_cmd.add_argument("--example", action="store_true", help="use example.txt as the input")
    run_cmd.add_argument("--build-only", action="store_true", help="compile without running")
    run_cmd.add_argument("-i", "--interactive", action="store_true")

    # bench
    bench = sub.add_parser("bench", help="race the languages present for a day")
    bench.add_argument("day", nargs="?", type=int)
    bench.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    bench.add_argument("-l", "--lang", action="append", help="limit to these languages")
    bench.add_argument("--example", action="store_true", help="use example.txt as the input")
    bench.add_argument("-i", "--interactive", action="store_true")

    # submit
    submit = sub.add_parser("submit", help="send an answer to adventofcode.com")
    submit.add_argument("day", nargs="?", type=int)
    submit.add_argument("answer", nargs="?")
    submit.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    submit.add_argument("-p", "--part", type=int, choices=(1, 2))
    submit.add_argument("--yes", action="store_true", help="skip the confirmation")
    submit.add_argument("-f", "--force", action="store_true", help="resend a known-wrong answer")
    submit.add_argument("-i", "--interactive", action="store_true")

    # status
    st = sub.add_parser("status", help="show progress for the year")
    st.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    st.add_argument("--offline", action="store_true", help="do not fetch stars from the site")

    # doctor
    doc = sub.add_parser("doctor", help="check which toolchains are installed")
    doc.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)

    # clean
    cl = sub.add_parser("clean", help="remove build artifacts")
    cl.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    cl.add_argument("--yes", action="store_true", help="skip the confirmation")

    # langs
    lg = sub.add_parser("langs", help="list the template languages")
    lg.add_argument("-y", "--year", type=int, default=argparse.SUPPRESS)
    lg.add_argument("--plain", action="store_true", help="one name per line, for scripts")

    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = Config.load()
    except Exception as exc:  # noqa: BLE001
        error(f"Could not read the configuration: {exc}")
        return 2

    handlers = {
        "get": command_get,
        "run": command_run,
        "bench": command_bench,
        "submit": command_submit,
        "status": command_status,
        "doctor": command_doctor,
        "clean": command_clean,
        "langs": command_langs,
    }

    try:
        if args.command is None:
            if not sys.stdin.isatty():
                parser.print_help()
                return 0
            return wizard(config)
        return handlers[args.command](config, args)
    except Cancelled:
        console.print()
        info("Cancelled.")
        return 130
    except KeyboardInterrupt:
        console.print()
        info("Interrupted.")
        return 130
    except (UsageError, languages.UnknownLanguage) as exc:
        error(str(exc))
        return 2
    except NotLoggedIn as exc:
        error(str(exc))
        return 3
    except AocError as exc:
        error(str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
