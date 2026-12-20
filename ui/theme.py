"""Arctic Modern theme values for PenguEats CustomTkinter widgets."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    navy: str = "#142B45"
    arctic_blue: str = "#DCEFF7"
    ice_blue: str = "#75B9D5"
    snow_white: str = "#F8FBFD"
    warm_orange: str = "#F29B38"
    success: str = "#2E8B70"
    warning: str = "#D99A2B"
    error: str = "#C94C4C"
    soft_text: str = "#62798A"
    line: str = "#DCE7EE"
    pale_navy: str = "#1C3A57"
    page_title_px: int = 26
    section_title_px: int = 18
    body_px: int = 13
    small_px: int = 11
    spacing_xs: int = 4
    spacing_sm: int = 8
    spacing_md: int = 16
    spacing_lg: int = 24
    spacing_xl: int = 32
    radius_sm: int = 6
    radius_md: int = 8


THEME = Theme()

NAV_ITEMS = (
    ("Dashboard", "▦"),
    ("Inventory", "▣"),
    ("Customers", "♙"),
    ("Orders", "▥"),
    ("Finance", "▤"),
    ("Recipes", "♨"),
    ("Preferences", "♡"),
    ("Reports", "▥"),
)
