"""Focused tests for the PenguEats desktop interface shell."""

import unittest

from ui.pages import PAGE_CLASSES
from ui.theme import NAV_ITEMS, THEME


class UIShellTests(unittest.TestCase):
    def test_navigation_contains_all_required_modules(self) -> None:
        names = [name for name, _icon in NAV_ITEMS]
        self.assertEqual(
            names,
            [
                "Dashboard",
                "Inventory",
                "Customers",
                "Orders",
                "Finance",
                "Recipes",
                "Preferences",
                "Reports",
            ],
        )
        self.assertEqual(set(names), set(PAGE_CLASSES))

    def test_arctic_modern_tokens_are_available(self) -> None:
        self.assertEqual(THEME.navy, "#142B45")
        self.assertEqual(THEME.snow_white, "#F8FBFD")
        self.assertEqual(THEME.warm_orange, "#F29B38")


if __name__ == "__main__":
    unittest.main()
