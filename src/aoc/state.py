"""Per-day memory of submitted answers, so a known-wrong answer is never resent."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

STATE_FILE = ".aoc.json"


@dataclass
class DayState:
    path: Path
    answers: dict[str, dict[str, str]] = field(default_factory=dict)
    solved: list[int] = field(default_factory=list)

    @classmethod
    def load(cls, day_dir: Path) -> DayState:
        path = day_dir / STATE_FILE
        if not path.is_file():
            return cls(path=path)
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return cls(path=path)
        return cls(
            path=path,
            answers={str(k): dict(v) for k, v in (raw.get("answers") or {}).items()},
            solved=sorted({int(p) for p in (raw.get("solved") or [])}),
        )

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"answers": self.answers, "solved": sorted(set(self.solved))}
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def verdict_for(self, part: int, answer: str) -> str | None:
        return self.answers.get(str(part), {}).get(answer.strip())

    def record(self, part: int, answer: str, verdict: str, *, solved: bool = False) -> None:
        self.answers.setdefault(str(part), {})[answer.strip()] = verdict
        if solved and part not in self.solved:
            self.solved.append(part)
        self.save()

    def wrong_answers(self, part: int) -> list[str]:
        return [a for a, v in self.answers.get(str(part), {}).items() if v != "correct"]
