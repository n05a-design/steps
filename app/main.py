"""
STEPS Desktop Application Entrypoint (ADR-001 / ADR-002 / Prompt 01).

Launches the STEPS Desktop UI adhering to the 2-Pane architectural specification.
Supports headless execution mode for automated testing and CI verification.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import TYPE_CHECKING, Optional

from app.i18n import LocaleManager, SUPPORTED_LANGUAGES
from app.ui.session_controller import ProgressionSessionController

if TYPE_CHECKING:
    from glide_shell.app_host import AppHost


def build_parser(i18n: Optional[LocaleManager] = None) -> argparse.ArgumentParser:
    i18n = i18n or LocaleManager()
    parser = argparse.ArgumentParser(
        prog="steps",
        description=i18n.translate("cli.description")
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help=i18n.translate("cli.headless.help")
    )
    parser.add_argument(
        "--theme",
        choices=[
            "dark",
            "light",
            "glass-dark",
            "glass-light",
            "dopamine",
            "pixel",
            "contrast-dark",
            "contrast-light",
            "minimal-dark",
            "minimal-light",
            "system",
        ],
        default=None,
        help=i18n.translate("cli.theme.help"),
    )
    parser.add_argument(
        "--export-midi",
        type=str,
        default=None,
        help=i18n.translate("cli.export.help")
    )
    parser.add_argument(
        "--language",
        choices=SUPPORTED_LANGUAGES,
        default=None,
        help=i18n.translate("cli.language.help"),
    )
    music = parser.add_mutually_exclusive_group()
    music.add_argument("--music-request", help=i18n.translate("cli.music.request"))
    music.add_argument("--music-query", help=i18n.translate("cli.music.query"))
    parser.add_argument("--music-notation", choices=("INT", "DE"), default="INT",
                        help=i18n.translate("cli.music.notation"))
    parser.add_argument("--workspace", action="store_true", help=i18n.translate("home.cli.workspace"))
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    command_line = sys.argv[1:] if argv is None else argv
    i18n = LocaleManager()
    language_parser = argparse.ArgumentParser(add_help=False)
    language_parser.add_argument("--language")
    language_args, _ = language_parser.parse_known_args(command_line)
    if language_args.language is not None:
        i18n.set_preference(language_args.language, persist=False)

    parser = build_parser(i18n)
    args = parser.parse_args(command_line)

    if args.music_request is not None or args.music_query is not None:
        from app.music_cli import run_music_request
        if args.export_midi is not None:
            parser.error(i18n.translate("cli.music.conflict"))
        return run_music_request(i18n, path=args.music_request, phrase=args.music_query, notation=args.music_notation)

    is_headless = args.headless or (sys.platform.startswith("linux") and not os.environ.get("DISPLAY"))
    if is_headless or args.export_midi:
        controller = ProgressionSessionController()
    else:
        from src.steps.progression.session import ProgressionSession

        controller = ProgressionSessionController(ProgressionSession(initial_chords=[]))

    if args.export_midi:
        out_path = controller.export_midi(args.export_midi)
        print(i18n.translate("cli.midi.success", path=out_path))
        return 0


    if is_headless:
        state = controller.get_state_summary()
        print(i18n.translate("cli.headless.active"))
        print(i18n.translate("cli.progression", chords=" -> ".join(state["chords"])))
        print(i18n.translate("cli.key", key=state["key"]))
        print(i18n.translate("cli.tempo", bpm=state["bpm"]))
        print(i18n.translate("cli.ready"))
        return 0

    from app.settings import load_settings
    from app.ui.main_window import StepsMainWindow
    from app.ui.theme import ThemeManager
    preference = args.theme or load_settings()["theme_preference"]
    initial_theme_mode = (
        ThemeManager.resolve_system_mode(fallback="dark")
        if preference == "system"
        else preference
    )
    theme = ThemeManager(mode=initial_theme_mode)
    host = create_desktop_host(theme)
    def create_window(root):
        window = StepsMainWindow(
            root,
            controller=controller,
            theme=theme,
            locale_manager=i18n,
            startup_workspace="workspace" if args.workspace else "home",
            shutdown=host.shutdown,
        )
        host.add_shutdown(window.workspace_host.close)
        return window

    host.run(create_window)
    return 0


def create_desktop_host(theme) -> "AppHost":
    """Create the productive Glide AppHost configured with STEPS theme providers."""
    from glide_shell.app_host import AppHost

    return AppHost(
        on_ready=lambda root: theme.configure_shell_providers(root),
    )


if __name__ == "__main__":
    sys.exit(main())
