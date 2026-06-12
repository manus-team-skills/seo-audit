#!/usr/bin/env python3
"""Validate Executive Summary paragraph count, word range, and bold opening headline.

Usage:
  python validate_exec_summary.py /path/to/report.md
  python validate_exec_summary.py /path/to/report.md --paragraphs 1
  python validate_exec_summary.py /path/to/report.md --min-words 150 --max-words 200
  python validate_exec_summary.py /path/to/report.md --target-words 180 --tolerance 30
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HEADING_RE = re.compile(r"^##\s+\d*\.?\s*Executive Summary\s*$", re.I | re.M)
NEXT_HEADING_RE = re.compile(r"^##\s+", re.M)


def word_count(text: str) -> int:
    clean = re.sub(r"[*_`#>\[\]()]", " ", text)
    clean = re.sub(r"https?://\S+", " ", clean)
    return len(re.findall(r"\b[\w’%.,-]+\b", clean))


def extract_summary(markdown: str) -> str:
    match = HEADING_RE.search(markdown)
    if not match:
        raise ValueError("Could not find a level-2 heading named 'Executive Summary'.")
    start = match.end()
    next_match = NEXT_HEADING_RE.search(markdown, start)
    end = next_match.start() if next_match else len(markdown)
    return markdown[start:end].strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", help="Path to Markdown report")
    parser.add_argument("--paragraphs", type=int, default=1, help="Expected Executive Summary paragraph count")
    parser.add_argument("--min-words", type=int, default=150, help="Minimum words per paragraph; default 150")
    parser.add_argument("--max-words", type=int, default=200, help="Maximum words per paragraph; default 200")
    parser.add_argument("--target-words", type=int, default=None, help="Optional expected words per paragraph; overrides min/max when set")
    parser.add_argument("--tolerance", type=int, default=0, help="Allowed +/- word tolerance when --target-words is set")
    args = parser.parse_args()

    path = Path(args.report)
    text = path.read_text(encoding="utf-8")
    summary = extract_summary(text)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", summary) if p.strip()]

    ok = True
    if len(paragraphs) != args.paragraphs:
        print(f"FAIL: Executive Summary has {len(paragraphs)} paragraphs; expected {args.paragraphs}.")
        ok = False
    else:
        print(f"PASS: Executive Summary has exactly {args.paragraphs} paragraph(s).")

    for idx, paragraph in enumerate(paragraphs, 1):
        count = word_count(paragraph)
        if args.target_words is not None:
            lower = args.target_words - args.tolerance
            upper = args.target_words + args.tolerance
            label = f"expected {args.target_words} +/- {args.tolerance}"
        else:
            lower = args.min_words
            upper = args.max_words
            label = f"expected {args.min_words}-{args.max_words}"
        status = "PASS" if lower <= count <= upper else "FAIL"
        print(f"{status}: Paragraph {idx} has {count} words; {label}.")
        if status == "FAIL":
            ok = False

    if paragraphs:
        first = paragraphs[0]
        if not first.startswith("**"):
            print("FAIL: Paragraph 1 should start with a bold audit headline.")
            ok = False
        else:
            print("PASS: Paragraph 1 starts with a bold audit headline.")

    forbidden = [
        "## 2. Scope and Data Used",
        "## Scope and Data Used",
        "## Robots, Indexation, and Canonical Control",
        "## Structured Data",
    ]
    for heading in forbidden:
        if heading.lower() in text.lower():
            print(f"FAIL: Forbidden standalone section found: {heading}")
            ok = False

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
