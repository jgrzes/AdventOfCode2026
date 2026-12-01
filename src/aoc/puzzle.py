"""Turn an Advent of Code puzzle page into Markdown and pull out the example input."""

from __future__ import annotations

import re
from html.parser import HTMLParser

PART_TWO_MARKER = "--- Part Two ---"


class _ArticleParser(HTMLParser):
    """Collect the <article> blocks of a puzzle page as Markdown."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active = False
        self.depth = 0
        self.skip = 0
        self.parts: list[str] = []
        self.pre = False
        self.code = False

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        if tag == "article":
            if self.active:
                self.depth += 1
            else:
                self.active = True
                self.depth = 1
            return

        if not self.active:
            return

        if tag in ("script", "style"):
            self.skip += 1
            return
        if self.skip:
            return

        if tag == "pre":
            self.parts.append("\n\n```\n")
            self.pre = True
        elif tag == "code":
            if not self.pre:
                self.parts.append("`")
            self.code = True
        elif tag in ("h2", "h3"):
            self.parts.append("\n\n## ")
        elif tag == "p":
            self.parts.append("\n\n")
        elif tag in ("em", "strong"):
            # Markdown emphasis does not work inside code spans.
            if not self.code and not self.pre:
                self.parts.append("**" if tag == "strong" else "*")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if not self.active:
            return

        if tag == "article":
            self.depth -= 1
            if self.depth == 0:
                self.active = False
            return

        if tag in ("script", "style") and self.skip:
            self.skip -= 1
            return
        if self.skip:
            return

        if tag == "pre":
            if self.parts and not self.parts[-1].endswith("\n"):
                self.parts.append("\n")
            self.parts.append("```\n")
            self.pre = False
        elif tag == "code":
            if not self.pre:
                self.parts.append("`")
            self.code = False
        elif tag in ("em", "strong"):
            if not self.code and not self.pre:
                self.parts.append("**" if tag == "strong" else "*")
        elif tag in ("p", "h2", "h3", "ul", "ol"):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.active and not self.skip:
            self.parts.append(data)


class _PreParser(HTMLParser):
    """Collect the text of every <pre> block inside the first <article>."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_article = False
        self.seen_article = False
        self.in_pre = False
        self.blocks: list[str] = []
        self._current: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        if tag == "article" and not self.seen_article:
            self.in_article = True
            self.seen_article = True
        elif tag == "pre" and self.in_article:
            self.in_pre = True
            self._current = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "article" and self.in_article:
            self.in_article = False
        elif tag == "pre" and self.in_pre:
            self.in_pre = False
            self.blocks.append("".join(self._current))

    def handle_data(self, data: str) -> None:
        if self.in_pre:
            self._current.append(data)


def count_articles(html: str) -> int:
    """Number of puzzle parts present (1 = part one only, 2 = both)."""
    return len(re.findall(r"<article", html))


def to_markdown(html: str, year: int, day: int, base_url: str) -> str:
    parser = _ArticleParser()
    parser.feed(html)

    body = re.sub(r"\n{3,}", "\n\n", "".join(parser.parts).strip())
    if not body:
        raise ValueError("Could not extract puzzle description from HTML.")

    header = (
        f"# Advent of Code {year} - Day {day}\n\n"
        f"**[Open original puzzle]({base_url}/{year}/day/{day})**\n\n"
        "---\n\n"
    )
    return header + body + "\n"


def extract_example(html: str) -> str | None:
    """Best guess at the sample input: the largest multi-line <pre> block in part one.

    Puzzles present the example as a <pre><code> block. Short single-line blocks
    are usually inline illustrations rather than the input, so prefer the biggest
    block that spans several lines, falling back to the first block.
    """
    parser = _PreParser()
    parser.feed(html)
    blocks = [block.strip("\n") for block in parser.blocks if block.strip()]
    if not blocks:
        return None

    multiline = [block for block in blocks if block.count("\n") >= 1]
    best = max(multiline, key=len) if multiline else blocks[0]
    return best.rstrip("\n") + "\n"


def has_part_two(text: str) -> bool:
    return PART_TWO_MARKER in text
