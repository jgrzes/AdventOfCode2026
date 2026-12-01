"""HTTP access to adventofcode.com.

Follows the site's automation guidelines: a User-Agent carrying the user's own
contact details, requests throttled to one per second, and responses cached on
disk by the caller so a puzzle is never fetched twice.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from enum import Enum

import httpx

#: Minimum delay between two requests to the site.
THROTTLE_SECONDS = 1.0
TIMEOUT_SECONDS = 30.0
RETRIES = 2


class AocError(RuntimeError):
    """Any failure talking to the site."""


class NotLoggedIn(AocError):
    """The session cookie is missing, expired or rejected."""


class Verdict(Enum):
    CORRECT = "correct"
    WRONG = "wrong"
    TOO_HIGH = "too high"
    TOO_LOW = "too low"
    RATE_LIMITED = "wait"
    ALREADY_SOLVED = "already solved"
    UNKNOWN = "unknown"


@dataclass
class SubmitResult:
    verdict: Verdict
    message: str
    wait_seconds: int | None = None

    @property
    def ok(self) -> bool:
        return self.verdict is Verdict.CORRECT

    @property
    def conclusive(self) -> bool:
        """True when the answer itself was judged, so it is worth remembering."""
        return self.verdict in (
            Verdict.CORRECT,
            Verdict.WRONG,
            Verdict.TOO_HIGH,
            Verdict.TOO_LOW,
        )


def _looks_like_login_page(text: str) -> bool:
    lowered = text[:4000].lower()
    return "please log in" in lowered or "log in to get your puzzle input" in lowered


class AocClient:
    """Thin wrapper over httpx with the session cookie and polite pacing."""

    def __init__(self, session: str, user_agent: str, base_url: str) -> None:
        if not session:
            raise NotLoggedIn(
                "No session cookie. Put AOC_SESSION in .env "
                "(browser devtools -> Application -> Cookies -> session)."
            )
        self.base_url = base_url.rstrip("/")
        self._last_request = 0.0
        self._client = httpx.Client(
            cookies={"session": session},
            headers={"User-Agent": user_agent},
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
        )

    def __enter__(self) -> AocClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_request
        if 0 < elapsed < THROTTLE_SECONDS:
            time.sleep(THROTTLE_SECONDS - elapsed)
        self._last_request = time.monotonic()

    def _request(self, method: str, path: str, **kwargs: object) -> httpx.Response:
        url = f"{self.base_url}{path}"
        last_error: Exception | None = None

        for attempt in range(RETRIES + 1):
            self._throttle()
            try:
                response = self._client.request(method, url, **kwargs)  # type: ignore[arg-type]
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < RETRIES:
                    time.sleep(2**attempt)
                    continue
                raise AocError(f"Request to {path} failed: {exc}") from exc

            if response.status_code in (400, 401, 403):
                raise NotLoggedIn(
                    f"The site rejected the session cookie (HTTP {response.status_code}). "
                    "It has probably expired - log in again and update AOC_SESSION in .env."
                )
            if response.status_code == 404:
                raise AocError(f"Not found: {url} (is the puzzle unlocked?)")
            if response.status_code >= 500 and attempt < RETRIES:
                time.sleep(2**attempt)
                continue
            if response.status_code >= 400:
                raise AocError(f"HTTP {response.status_code} for {url}")
            return response

        raise AocError(f"Request to {path} failed: {last_error}")

    # -------------------------------------------------- reads

    def puzzle_html(self, year: int, day: int) -> str:
        text = self._request("GET", f"/{year}/day/{day}").text
        if _looks_like_login_page(text):
            raise NotLoggedIn("The site returned a login page - check AOC_SESSION.")
        if "<article" not in text:
            raise AocError("The page has no puzzle text (not unlocked, or bad cookie).")
        return text

    def puzzle_input(self, year: int, day: int) -> str:
        text = self._request("GET", f"/{year}/day/{day}/input").text
        if not text.strip():
            raise AocError("The site returned an empty input.")
        if _looks_like_login_page(text) or re.search(r"<html", text[:2000], re.I):
            raise NotLoggedIn("The site returned a page instead of the input - check AOC_SESSION.")
        return text

    def stars(self, year: int) -> dict[int, int]:
        """Stars per day from the calendar page: 1 = part one done, 2 = both."""
        html = self._request("GET", f"/{year}").text
        result: dict[int, int] = {}
        for match in re.finditer(r'class="calendar-day(\d+)([^"]*)"', html):
            day = int(match.group(1))
            classes = match.group(2)
            if "calendar-verycomplete" in classes:
                result[day] = 2
            elif "calendar-complete" in classes:
                result[day] = 1
        return result

    # -------------------------------------------------- writes

    def submit(self, year: int, day: int, level: int, answer: str) -> SubmitResult:
        response = self._request(
            "POST",
            f"/{year}/day/{day}/answer",
            data={"level": str(level), "answer": answer},
        )
        return parse_submit_response(response.text)


def parse_submit_response(html: str) -> SubmitResult:
    """Read the verdict out of the page the site returns after a submission."""
    match = re.search(r"<article[^>]*>(.*?)</article>", html, re.S)
    body = match.group(1) if match else html
    text = re.sub(r"<[^>]+>", " ", body)
    text = re.sub(r"\s+", " ", text).strip()
    lowered = text.lower()

    if "that's the right answer" in lowered:
        return SubmitResult(Verdict.CORRECT, text)

    if "answer too recently" in lowered or "you gave an answer too recently" in lowered:
        wait = None
        minutes = re.search(r"(\d+)\s*m(?:in)?", lowered)
        seconds = re.search(r"(\d+)\s*s(?:ec)?", lowered)
        if minutes or seconds:
            wait = int(minutes.group(1)) * 60 if minutes else 0
            wait += int(seconds.group(1)) if seconds else 0
        return SubmitResult(Verdict.RATE_LIMITED, text, wait_seconds=wait)

    if "not the right answer" in lowered:
        if "too high" in lowered:
            return SubmitResult(Verdict.TOO_HIGH, text)
        if "too low" in lowered:
            return SubmitResult(Verdict.TOO_LOW, text)
        return SubmitResult(Verdict.WRONG, text)

    if "don't seem to be solving the right level" in lowered:
        return SubmitResult(Verdict.ALREADY_SOLVED, text)

    return SubmitResult(Verdict.UNKNOWN, text or "The site returned no readable message.")
