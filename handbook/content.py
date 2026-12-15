from pathlib import Path
import ast
import textwrap

ROOT = Path(__file__).resolve().parent
DEST = ROOT.parent / "reports"
CHAPTERS = [
    ("Indian capital markets", "Capital markets", 5),
    ("IPO mechanisms and equity capital markets", "The IPO process", 7),
    ("Grey market premiums and their limitations", "GMP and its limits", 6),
    ("Investor behaviour and subscription dynamics", "Investor demand", 6),
    ("Corporate financial statements", "Financial statements", 7),
    ("Corporate valuation", "Valuation", 8),
    ("Probability and financial statistics", "Probability and statistics", 7),
    ("Market momentum and behavioural finance", "Market momentum", 6),
    ("Quantitative factor modelling", "Factor models", 7),
    ("Machine learning", "Machine learning", 8),
    ("CNN, LSTM and Transformers", "Neural networks", 8),
    ("Python implementation", "Python implementation", 7),
    ("Backtesting and model validation", "Model validation", 6),
    ("GitHub and dashboard deployment", "GitHub and deployment", 5),
    ("Glossary and interview preparation", "Glossary and interviews", 7),
]
PAGES = []
START = []
for ch, (name, short, n) in enumerate(CHAPTERS, 1):
    START.append(len(PAGES) + 1)
    lessons = (ROOT / "lessons" / f"{ch:02}.txt").read_text(encoding="utf-8").strip().splitlines()
    assert len(lessons) == n
    for j, line in enumerate(lessons, 1):
        fields = line.split("|")
        assert len(fields) == 11 and all(fields), fields
        fields[6] = fields[6].replace("~", "\n")
        PAGES.append((ch, j, fields))
assert len(PAGES) == 100


def examples():
    """Execute each complete example in its own scope and emit the exact runnable source."""
    import json

    dest = DEST / "learning_examples.py"
    snippets = [
        '"""Examples from Price Discovery in Indian IPOs. Run from the repository root.',
        "Use python -m reports.learning_examples or append a page number, e.g. 39.",
        "Use --offline to run the 98 examples that need no local archive.",
        "Pages 79 and 82 read the local database and forecast file. Numerical examples",
        "are illustrative unless identified as archive or study results in the book.",
        '"""',
        "import sys",
        "",
        "",
    ]
    for p, (_, _, fields) in enumerate(PAGES, 1):
        code = fields[6]
        lines = code.splitlines()
        assert isinstance(ast.parse(lines[-1]).body[0], ast.Expr)
        lines[-1] = (
            "return "
            + lines[-1].split("  #")[0]
            + ("  #" + lines[-1].split("  #")[1] if "  #" in lines[-1] else "")
        )
        snippets += [
            f"def page_{p:03}():",
            '    """' + fields[0] + '."""',
            textwrap.indent("\n".join(lines), "    "),
            "",
            "",
        ]
    snippets.extend(
        [
            'if __name__ == "__main__":',
            "    offline = sys.argv[1:] == ['--offline']",
            "    selected = range(1, 101) if offline or len(sys.argv) == 1 else [int(sys.argv[1])]",
            "    for page in selected:",
            "        if offline and page in (79, 82):",
            "            continue",
            "        if not 1 <= page <= 100:",
            '            raise SystemExit("Choose a page from 1 through 100")',
            '        print(page, globals()[f"page_{page:03}"]())',
        ]
    )
    DEST.mkdir(exist_ok=True)
    dest.write_text("\n".join(snippets) + "\n", encoding="utf8")
    scope = {"__name__": "examples"}
    exec(compile(dest.read_bytes(), str(dest), "exec"), scope)
    results = []
    for p in range(1, 101):
        value = scope[f"page_{p:03}"]()
        print(p, str(value), flush=True)
        results.append(str(value))
    cache = ROOT.parent / "tmp" / "pdfs"
    cache.mkdir(exist_ok=True, parents=True)
    (cache / "outputs.json").write_text(json.dumps(results))
    return results


if __name__ == "__main__":
    examples()
