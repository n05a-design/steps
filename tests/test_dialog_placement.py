"""Dialogs keep their lower edge above the taskbar on small screens (E07A, stage A)."""

import re
import unittest

from app.ui.theme import TITLE_BAR, place_dialog
from glide_shell.window_geometry import SCREEN_RESERVE

class _Window:
    """The part of a Tk window that dialog placement reads and writes."""

    def __init__(self, screen, rect=(0, 0, 100, 100), dpi=96):
        self.screen, self.rect, self.dpi = screen, rect, dpi
        self.applied = None

    def update_idletasks(self):
        pass

    def winfo_rootx(self):
        return self.rect[0]

    def winfo_rooty(self):
        return self.rect[1]

    def winfo_width(self):
        return self.rect[2]

    def winfo_height(self):
        return self.rect[3]

    def winfo_vrootx(self):
        return 0

    winfo_vrooty = winfo_vrootx

    def winfo_screenwidth(self):
        return self.screen[0]

    def winfo_screenheight(self):
        return self.screen[1]

    def winfo_fpixels(self, _distance):
        return self.dpi

    def maxsize(self):
        return self.screen

    def geometry(self, value):
        self.applied = value


def _placed(screen, size, maximum=None, **owner):
    dialog = _Window(screen)
    if maximum:
        dialog.maxsize = lambda: maximum
    place_dialog(dialog, _Window(screen, **owner), *size)
    return tuple(int(value) for value in re.findall(r"-?\d+", dialog.applied))


class DialogPlacementTests(unittest.TestCase):
    def test_tall_dialog_stays_above_the_taskbar(self):
        for screen in ((1280, 720), (1366, 768), (1024, 600)):
            with self.subTest(screen=screen):
                width, height, x, y = _placed(screen, (900, 690), rect=(0, 0, *screen))
                self.assertEqual(height, min(690, screen[1] - SCREEN_RESERVE))
                self.assertGreaterEqual(min(x, y), 0)
                self.assertLessEqual(y + TITLE_BAR + height, screen[1] - (SCREEN_RESERVE - TITLE_BAR))
                self.assertLessEqual(x + width, screen[0])

    def test_reserve_follows_the_display_scale(self):
        _width, height, _x, y = _placed((1920, 1080), (900, 1000), rect=(0, 0, 1920, 1080), dpi=144)
        self.assertEqual((height, y), (1080 - SCREEN_RESERVE * 3 // 2, 0))

    def test_dialog_that_fits_is_centred_over_its_owner(self):
        self.assertEqual(_placed((1920, 1080), (900, 690), rect=(400, 100, 1100, 800)), (900, 690, 500, 155))

    def test_owner_at_the_lower_edge_does_not_push_the_dialog_out(self):
        _width, height, _x, y = _placed((1280, 720), (575, 460), rect=(100, 500, 800, 200))
        self.assertLessEqual(y + TITLE_BAR + height, 720 - (SCREEN_RESERVE - TITLE_BAR))

    def test_owner_on_another_monitor_keeps_the_dialog_there(self):
        placed = _placed((1280, 720), (900, 690), maximum=(3840, 1440), rect=(1500, 100, 1200, 900))
        self.assertEqual(placed, (900, 690, 1650, 205))


if __name__ == "__main__":
    unittest.main()
