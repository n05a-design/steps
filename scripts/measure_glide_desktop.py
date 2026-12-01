"""Measure comparable desktop operations on a synthetic STEPS progression."""
from __future__ import annotations

import argparse
import inspect
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter
import tkinter as tk


def measure(repository: Path, repeats: int) -> dict:
    sys.path.insert(0, str(repository))
    from app.i18n import LocaleManager
    from app.ui.main_window import StepsMainWindow
    from app.ui.session_controller import ProgressionSessionController
    from app.ui.theme import ThemeManager
    from src.steps.progression.session import ProgressionSession

    samples = {"workspace_start_ms": [], "resize_ms": [], "theme_switch_ms": [], "keyboard_open_ms": []}

    def timed(name, operation):
        before = perf_counter()
        result = operation()
        root.update()
        samples[name].append(round(1000 * (perf_counter() - before), 3))
        return result

    desktop_routes = "startup_workspace" in inspect.signature(StepsMainWindow).parameters
    startup = {"startup_workspace": "workspace"} if desktop_routes else {}
    if desktop_routes:
        samples["first_home_ms"] = []
        samples["home_return_ms"] = []
    with tempfile.TemporaryDirectory(prefix="steps-glide-perf-") as profile:
        os.environ["STEPS_DATA_DIR"] = profile
        for _ in range(repeats):
            controller = ProgressionSessionController(ProgressionSession(
                initial_chords=["Dm7", "G7", "Cmaj7", "Am7"] * 8,
            ))
            root = tk.Tk()
            root.geometry("1160x760")
            root.update()
            tk_version = root.tk.call("info", "patchlevel")
            try:
                window = timed("workspace_start_ms", lambda: StepsMainWindow(
                    root, controller, ThemeManager("dark"), LocaleManager(preference="en"), **startup
                ))
                timed("resize_ms", lambda: root.geometry("880x650+20+20"))
                timed("theme_switch_ms", lambda: window.apply_theme("light"))
                keyboard = timed("keyboard_open_ms", window._on_open_keyboard)
                keyboard._close()
                if desktop_routes:
                    timed("first_home_ms", lambda: window._show_workspace("home"))
                    window._show_workspace("workspace")
                    root.update()
                    timed("home_return_ms", lambda: window._show_workspace("home"))
            finally:
                root.destroy()

    return {
        "commit": subprocess.check_output(
            ["git", "-C", repository, "rev-parse", "HEAD"], text=True
        ).strip(),
        "python": platform.python_version(),
        "tk": tk_version,
        "chords": 32,
        "samples": samples,
        "medians": {name: median(values) for name, values in samples.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--repeats", type=int, default=7)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    print(json.dumps(measure(args.repository.resolve(strict=True), args.repeats), indent=2))


if __name__ == "__main__":
    main()
