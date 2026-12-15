"""Audit the distributed book's text, bookmarks, links and displayed answers."""

import re
import sys
import subprocess

import pymupdf as fitz

from .content import CHAPTERS, DEST, PAGES, START
from .exhibits import SOURCES, EXCEPTIONS


def compact(value):
    return re.sub(r"\s+", "", value)


def verify():
    with fitz.open(DEST / "learning_handbook.pdf") as pdf:
        assert len(pdf) == len(PAGES) == 100
        assert START == [1, 6, 13, 19, 25, 32, 40, 47, 53, 60, 68, 76, 83, 89, 94]
        outline = pdf.get_toc()
        assert [page for level, _, page in outline if level == 1] == START
        assert [page for level, _, page in outline if level == 2] == list(range(1, 101))
        results = {}
        if "--execute" in sys.argv:
            log = subprocess.check_output(
                [sys.executable, "-m", "reports.learning_examples"], text=True
            )
            for line in log.splitlines():
                p, output = line.split(" ", 1)
                results[int(p)] = output
            assert len(results) == 100
        links, refs = 0, 0
        for i, (ch, _, fields) in enumerate(PAGES):
            p = i + 1
            page = pdf[i]
            content = compact(page.get_text())
            assert "\ufffd" not in content and "\x00" not in content
            for field in fields:
                assert compact(field) in content, (p, field)
            assert "#" in fields[6] and "EXERCISE/SOLUTION" in content
            assert "INTERVIEW/MODELANSWER" in content
            if results:
                assert compact("OUTPUT" + results[p]) in content, (p, results[p])
            expected = ([n - 1 for n in START] if p == 1 else []) + [0]
            if i:
                expected.append(i - 1)
            if p < 100:
                expected.append(i + 1)
            jumps = [l["page"] for l in page.get_links() if l["kind"] == fitz.LINK_GOTO]
            assert jumps == expected, (p, jumps, expected)
            urls = [l["uri"] for l in page.get_links() if l["kind"] == fitz.LINK_URI]
            assert urls == [u for _, u in EXCEPTIONS.get(p, SOURCES[ch])], p
            links += len(jumps)
            refs += len(urls)
            for word in page.get_text("words"):
                assert page.rect.contains(fitz.Rect(*word[:4])), (p, word)
        print(
            f"Verified {len(pdf)} pages in {len(CHAPTERS)} chapters, {len(outline)} bookmarks, "
            f"{links} internal links, {refs} reference annotations and {len(results)} computed outputs."
        )


if __name__ == "__main__":
    verify()
