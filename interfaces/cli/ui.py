"""Terminal UI helpers: colored output (rich if installed, plain text otherwise) and numbered prompts."""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Callable, Sequence

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    RICH = True
except ImportError:  # the CLI still works without rich, just without color
    RICH = False


class Back(Exception):
    """Raised when the user types 'b' (back) or input ends."""


class UI:
    def __init__(self, input_fn: Callable[[str], str] = input, console: Any = None, clear: bool | None = None):
        self.input_fn = input_fn
        self.console = console if console is not None else (Console() if RICH else None)
        self.clear_enabled = sys.stdout.isatty() if clear is None else clear

    # ----------------------------------------------------------------- output
    def say(self, text: str = "", style: str | None = None) -> None:
        if self.console is not None:
            self.console.print(text, style=style, highlight=False, markup=False, soft_wrap=True)
        else:
            print(text)

    def ok(self, text: str) -> None:
        self.say(f"✔ {text}", "bold green")

    def warn(self, text: str) -> None:
        self.say(f"⚠ {text}", "yellow")

    def err(self, text: str) -> None:
        self.say(f"✖ {text}", "bold red")

    def title(self, text: str, subtitle: str = "") -> None:
        if self.console is not None:
            self.console.print(Panel.fit(f"[bold cyan]{_esc(text)}[/]" + (f"\n[dim]{_esc(subtitle)}[/]" if subtitle else ""),
                                         border_style="cyan"))
        else:
            print("=" * 48)
            print(text + (f"  ({subtitle})" if subtitle else ""))
            print("=" * 48)

    def clear(self) -> None:
        if self.clear_enabled:
            os.system("cls" if os.name == "nt" else "clear")

    def table(self, headers: Sequence[str], rows: Sequence[Sequence[Any]], styles: Sequence[str] | None = None) -> None:
        if not rows:
            self.warn("Nothing to show.")
            return
        if self.console is not None:
            t = Table(show_header=True, header_style="bold cyan", border_style="dim")
            for i, h in enumerate(headers):
                t.add_column(h, style=(styles[i] if styles and i < len(styles) else None), overflow="fold")
            for row in rows:
                t.add_row(*[_esc(str(c)) for c in row])
            self.console.print(t)
        else:
            widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
            print("  ".join(str(h).ljust(widths[i]) for i, h in enumerate(headers)))
            print("  ".join("-" * w for w in widths))
            for row in rows:
                print("  ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)))

    def json(self, data: Any) -> None:
        text = json.dumps(data, indent=2, ensure_ascii=False)
        self.say(text)

    # ----------------------------------------------------------------- input
    def ask(self, prompt: str, default: str | None = None) -> str:
        suffix = f" [{default}]" if default else ""
        try:
            value = self.input_fn(f"{prompt}{suffix}: ").strip().strip('"')
        except (EOFError, KeyboardInterrupt):
            raise Back()
        return value or (default or "")

    def confirm(self, prompt: str, default: bool = True) -> bool:
        hint = "Y/n" if default else "y/N"
        answer = self.ask(f"{prompt} ({hint})").lower()
        if not answer:
            return default
        return answer in ("y", "yes")

    def pause(self) -> None:
        try:
            self.input_fn("\nPress Enter to continue...")
        except (EOFError, KeyboardInterrupt):
            pass

    def menu(self, heading: str, options: Sequence[tuple[str, str]], back_label: str = "Back") -> str | None:
        """Show a numbered menu; return the chosen key, or None for back/exit (0)."""
        self.say("")
        self.say(heading, "bold")
        for i, (_, label) in enumerate(options, 1):
            self.say(f"  [{i}] {label}", "cyan")
        self.say(f"  [0] {back_label}", "dim")
        while True:
            raw = self.ask("Select")
            if raw in ("0", "b", "q", ""):
                return None
            if raw.isdigit() and 1 <= int(raw) <= len(options):
                return options[int(raw) - 1][0]
            self.warn(f"Enter a number from 0 to {len(options)}.")

    def pick(self, heading: str, labels: Sequence[str]) -> int | None:
        """Pick one item from a numbered list; return its index or None for back."""
        if not labels:
            self.warn("Nothing to choose from.")
            return None
        self.say("")
        self.say(heading, "bold")
        for i, label in enumerate(labels, 1):
            self.say(f"  [{i}] {label}", "cyan")
        self.say("  [0] Back", "dim")
        while True:
            raw = self.ask("Select")
            if raw in ("0", "b", "q", ""):
                return None
            if raw.isdigit() and 1 <= int(raw) <= len(labels):
                return int(raw) - 1
            self.warn(f"Enter a number from 0 to {len(labels)}.")


def _esc(text: str) -> str:
    return text.replace("[", "\\[") if RICH else text


STATUS_STYLE = {"succeeded": "green", "failed": "red", "running": "yellow", "queued": "yellow", "interrupted": "magenta"}
