"""Build and run a day's solution in any of the template languages.

Mirrors the Makefile's language table so both entry points behave the same.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

BINARY_NAME = "solution"


def _tool(env_var: str, default: str) -> str:
    return os.environ.get(env_var) or default


def _node() -> str:
    """Newest nvm node, else whatever is on PATH.

    A distro node is often too old to run .ts directly (that needs >= 22.18),
    and nvm's shell function does not exist in a non-interactive shell.
    """
    nvm = Path.home() / ".nvm" / "versions" / "node"
    if nvm.is_dir():
        versions = sorted(
            (p for p in nvm.iterdir() if (p / "bin" / "node").is_file()),
            key=lambda p: [int(x) if x.isdigit() else 0 for x in p.name.lstrip("v").split(".")],
        )
        if versions:
            return str(versions[-1] / "bin" / "node")
    return shutil.which("node") or "node"


@dataclass(frozen=True)
class LangSpec:
    source: str
    run: list[str]
    build: list[str] | None = None
    #: True when `run` ends with the compiled binary rather than a source file.
    compiled: bool = False


def lang_specs() -> dict[str, LangSpec]:
    cxxflags = (os.environ.get("CXXFLAGS") or "-std=c++20 -Wall -Wextra -Wpedantic -O2").split()
    cflags = (os.environ.get("CFLAGS") or "-std=c17 -Wall -Wextra -Wpedantic -O2").split()
    rustflags = (os.environ.get("RUSTFLAGS") or "-O").split()
    node = _node()

    return {
        "python": LangSpec("main.py", [_tool("PYTHON", "python3")]),
        "cpp": LangSpec("main.cpp", [], [_tool("CXX", "g++"), *cxxflags], compiled=True),
        "c": LangSpec("main.c", [], [_tool("CC", "gcc"), *cflags], compiled=True),
        "rust": LangSpec("main.rs", [], [_tool("RUSTC", "rustc"), *rustflags], compiled=True),
        "go": LangSpec("main.go", [_tool("GO", "go"), "run"]),
        "java": LangSpec("Main.java", [_tool("JAVA", "java")]),
        "javascript": LangSpec("main.js", [_tool("NODE", node)]),
        "typescript": LangSpec("main.ts", [_tool("NODE", node)]),
        "ruby": LangSpec("main.rb", [_tool("RUBY", "ruby")]),
        "lua": LangSpec("main.lua", [_tool("LUA", "lua")]),
        "haskell": LangSpec("Main.hs", [_tool("RUNGHC", "runghc")]),
    }


SOURCE_NAMES = {
    "python": "main.py",
    "cpp": "main.cpp",
    "c": "main.c",
    "rust": "main.rs",
    "go": "main.go",
    "java": "Main.java",
    "javascript": "main.js",
    "typescript": "main.ts",
    "ruby": "main.rb",
    "lua": "main.lua",
    "haskell": "Main.hs",
}


class RunError(RuntimeError):
    pass


@dataclass
class RunOutcome:
    lang: str
    returncode: int
    stdout: str
    seconds: float
    build_seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.returncode == 0


def present_languages(day_dir: Path) -> list[str]:
    """Languages whose source file actually exists in the day folder."""
    return [lang for lang, name in SOURCE_NAMES.items() if (day_dir / name).is_file()]


def build(day_dir: Path, lang: str) -> float:
    """Compile if the language needs it. Returns seconds spent."""
    spec = lang_specs().get(lang)
    if spec is None or not spec.build:
        return 0.0

    source = day_dir / spec.source
    if not source.is_file():
        raise RunError(f"Missing {source}")
    compiler = spec.build[0]
    if not shutil.which(compiler):
        raise RunError(f"{compiler!r} is not installed")

    cmd = [*spec.build, str(source), "-o", str(day_dir / BINARY_NAME)]
    started = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.perf_counter() - started
    if proc.returncode != 0:
        raise RunError(f"Build failed:\n{proc.stderr.strip()}")
    return elapsed


def run(day_dir: Path, lang: str, input_path: Path, *, capture: bool = True) -> RunOutcome:
    """Build if needed, then run. The input is passed as argv[1] and on stdin,
    so both template styles work - exactly what the Makefile does."""
    spec = lang_specs().get(lang)
    if spec is None:
        raise RunError(f"Unknown language {lang!r}")
    source = day_dir / spec.source
    if not source.is_file():
        raise RunError(f"No {spec.source} in {day_dir}")
    if not input_path.is_file():
        raise RunError(f"Missing input file {input_path}")

    build_seconds = build(day_dir, lang)

    if spec.compiled:
        cmd = [str(day_dir / BINARY_NAME)]
    else:
        launcher = spec.run[0]
        if not Path(launcher).is_absolute() and not shutil.which(launcher):
            raise RunError(f"{launcher!r} is not installed")
        cmd = [*spec.run, str(source)]

    cmd.append(str(input_path))

    started = time.perf_counter()
    with input_path.open("rb") as stdin:
        proc = subprocess.run(
            cmd,
            stdin=stdin,
            capture_output=capture,
            text=True,
        )
    elapsed = time.perf_counter() - started

    stdout = proc.stdout or ""
    if capture and proc.returncode != 0:
        stdout = (stdout + "\n" + (proc.stderr or "")).strip()

    return RunOutcome(
        lang=lang,
        returncode=proc.returncode,
        stdout=stdout,
        seconds=elapsed,
        build_seconds=build_seconds,
    )


#: Files a build leaves behind in a day folder. Narrow on purpose: puzzle
#: data and sources must never match.
ARTIFACT_NAMES = (BINARY_NAME, "a.out")
ARTIFACT_SUFFIXES = (".o", ".obj", ".class", ".hi", ".dyn_hi", ".dyn_o", ".exe")

#: Tools that do not understand --version.
VERSION_ARGS = {"go": ["version"]}


def toolchain_for(lang: str) -> str | None:
    """The executable that builds or runs this language."""
    spec = lang_specs().get(lang)
    if spec is None:
        return None
    if spec.build:
        return spec.build[0]
    return spec.run[0] if spec.run else None


@dataclass
class ToolStatus:
    lang: str
    tool: str
    path: str | None
    version: str | None

    @property
    def ok(self) -> bool:
        return self.path is not None


def tool_version(executable: str, lang: str) -> str | None:
    args = VERSION_ARGS.get(lang, ["--version"])
    try:
        proc = subprocess.run([executable, *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    output = (proc.stdout or proc.stderr or "").strip()
    if not output:
        return None
    return output.splitlines()[0][:60]


def check_toolchains(langs: list[str] | None = None) -> list[ToolStatus]:
    results: list[ToolStatus] = []
    for lang in langs or list(SOURCE_NAMES):
        tool = toolchain_for(lang)
        if tool is None:
            continue
        path = tool if Path(tool).is_absolute() and Path(tool).is_file() else shutil.which(tool)
        results.append(
            ToolStatus(
                lang=lang,
                tool=tool,
                path=path,
                version=tool_version(path, lang) if path else None,
            )
        )
    return results


def find_artifacts(year_dir: Path) -> list[Path]:
    """Build leftovers under a year's day folders."""
    if not year_dir.is_dir():
        return []
    found: list[Path] = []
    for day_dir in sorted(year_dir.iterdir()):
        if not (day_dir.is_dir() and day_dir.name.isdigit()):
            continue
        for path in sorted(day_dir.iterdir()):
            if not path.is_file():
                continue
            if path.name in ARTIFACT_NAMES or path.suffix in ARTIFACT_SUFFIXES:
                found.append(path)
    return found
