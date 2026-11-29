"""Write docs/COMMANDS.md: the stable command reference, generated from the real argparse parser so it can never drift.
Run: python scripts/gen_commands.py   (tests fail if the file is out of date)"""
import argparse, io, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from o1montage import cli, __version__


def build():
    import contextlib
    holder = {}
    orig = argparse.ArgumentParser.parse_args
    def grab(self, *a, **k):
        holder["ap"] = self
        raise SystemExit(0)
    argparse.ArgumentParser.parse_args = grab
    try:
        cli.main([])
    except SystemExit:
        pass
    finally:
        argparse.ArgumentParser.parse_args = orig
    return holder["ap"]


def render():
    ap = build()
    sub = next(a for a in ap._actions if isinstance(a, argparse._SubParsersAction))
    out = [f"# Command reference (v{__version__})", "", "Generated from the program itself by `scripts/gen_commands.py`. Every command: `python -m o1montage <command> --help` (Windows: `.\\01world-montage.cmd <command> --help`).", ""]
    out.append("| Command | What it does |\n|---|---|")
    helps = {a.dest: (a.help or "") for a in sub._choices_actions}
    for name in sub.choices:
        out.append(f"| `{name}` | {helps.get(name, '').replace(chr(10), ' ')} |")
    out.append("")
    for name, p in sub.choices.items():
        p.prog = f"01world-montage {name}"
        out += [f"## {name}", "", "```", p.format_help().rstrip(), "```", ""]
    return "\n".join(out)


if __name__ == "__main__":
    Path(__file__).resolve().parent.parent.joinpath("docs", "COMMANDS.md").write_text(render(), encoding="utf-8")
    print("docs/COMMANDS.md written")
