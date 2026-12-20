"""Main CustomTkinter application window and navigation shell."""

import customtkinter as ctk

from ui.pages import DashboardPage, PAGE_CLASSES
from ui.theme import NAV_ITEMS, THEME


class PenguEatsApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("PenguEats")
        self.geometry("1280x800")
        self.minsize(760, 600)
        self.configure(fg_color=THEME.snow_white)

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, fg_color=THEME.navy, corner_radius=0, width=220)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=THEME.spacing_lg, pady=(THEME.spacing_xl, THEME.spacing_xl))
        self.brand_title = ctk.CTkLabel(
            brand,
            text="PenguEats",
            text_color="white",
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        self.brand_title.pack(anchor="w")
        self.brand_subtitle = ctk.CTkLabel(
            brand,
            text="ARCTIC RESTAURANT MANAGER",
            text_color=THEME.arctic_blue,
            font=ctk.CTkFont(size=10),
        )
        self.brand_subtitle.pack(anchor="w", pady=(2, 0))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for name, icon in NAV_ITEMS:
            button = ctk.CTkButton(
                self.sidebar,
                text=f"  {icon}   {name}",
                anchor="w",
                height=48,
                corner_radius=THEME.radius_sm,
                fg_color="transparent",
                hover_color="#244663",
                text_color=THEME.arctic_blue,
                font=ctk.CTkFont(size=14),
                command=lambda page_name=name: self.show_page(page_name),
            )
            button.pack(fill="x", padx=THEME.spacing_md, pady=(0, THEME.spacing_xs))
            self.nav_buttons[name] = button

        self.content = ctk.CTkFrame(self, fg_color=THEME.snow_white, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.active_page_name = "Dashboard"
        self.show_page("Dashboard")
        self.bind("<Configure>", self._handle_resize)

    def show_page(self, name: str) -> None:
        for page_name, button in self.nav_buttons.items():
            if page_name == name:
                button.configure(fg_color=THEME.pale_navy, text_color="white", border_width=1, border_color="#315572")
            else:
                button.configure(fg_color="transparent", text_color=THEME.arctic_blue, border_width=0)

        for child in self.content.winfo_children():
            child.destroy()

        page_class = PAGE_CLASSES[name]
        if page_class is DashboardPage:
            page = page_class(self.content)
        else:
            page = page_class(self.content, name)
        page.pack(fill="both", expand=True)
        self.active_page_name = name
        if hasattr(page, "reflow"):
            page.reflow(self.winfo_width())

    def _handle_resize(self, _event) -> None:
        width = self.winfo_width()
        if width < 900:
            self.sidebar.configure(width=72)
            self.brand_title.configure(text="PE")
            self.brand_subtitle.configure(text="")
            for name, icon in NAV_ITEMS:
                self.nav_buttons[name].configure(text=f"  {icon}", anchor="center")
        else:
            self.sidebar.configure(width=220)
            self.brand_title.configure(text="PenguEats")
            self.brand_subtitle.configure(text="ARCTIC RESTAURANT MANAGER")
            for name, icon in NAV_ITEMS:
                self.nav_buttons[name].configure(text=f"  {icon}   {name}", anchor="w")
        for child in self.content.winfo_children():
            if hasattr(child, "reflow"):
                child.reflow(width)


def run_app() -> None:
    app = PenguEatsApp()
    app.mainloop()
