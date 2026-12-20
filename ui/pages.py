"""Page views for the PenguEats desktop interface."""

import customtkinter as ctk

from ui.components import DataTable, EmptyState, MetricCard, PageHeader, PrimaryButton, StatusBadge
from ui.theme import THEME


class PlaceholderPage(ctk.CTkFrame):
    def __init__(self, master, title: str) -> None:
        super().__init__(master, fg_color=THEME.snow_white)

        PageHeader(self, title, "This module is ready for its business workflow.").pack(fill="x", padx=THEME.spacing_xl, pady=(THEME.spacing_xl, THEME.spacing_lg))

        panel = ctk.CTkFrame(
            self,
            fg_color="white",
            corner_radius=8,
            border_width=1,
            border_color=THEME.line,
        )
        panel.pack(fill="both", expand=True, padx=THEME.spacing_xl, pady=(0, THEME.spacing_xl))

        EmptyState(
            panel,
            f"{title} workspace",
            "No live records are shown in this milestone.",
        ).pack(fill="both", expand=True, padx=THEME.spacing_lg, pady=THEME.spacing_lg)


class DashboardPage(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(master, fg_color=THEME.snow_white)

        scroll_area = ctk.CTkScrollableFrame(
            self,
            fg_color=THEME.snow_white,
            corner_radius=0,
            scrollbar_fg_color=THEME.snow_white,
            scrollbar_button_color=THEME.line,
            scrollbar_button_hover_color=THEME.ice_blue,
        )
        scroll_area.pack(fill="both", expand=True)

        header = ctk.CTkFrame(scroll_area, fg_color="transparent")
        header.pack(fill="x", padx=THEME.spacing_xl, pady=(THEME.spacing_xl, THEME.spacing_lg))
        PageHeader(header, "Good morning, Pingu!", "Here is your restaurant overview for today.").pack(side="left", fill="x", expand=True)
        PrimaryButton(header, "Create order").pack(side="right", padx=(THEME.spacing_md, 0))

        metrics = ctk.CTkFrame(scroll_area, fg_color="transparent")
        metrics.pack(fill="x", padx=THEME.spacing_xl)
        for column in range(4):
            metrics.grid_columnconfigure(column, weight=1, uniform="metric")

        cards = (
            ("Today's sales", "ZMW 0.00", THEME.navy, "No live sales"),
            ("Completed orders", "0", THEME.navy, "No completed orders"),
            ("Low stock alerts", "0", THEME.warning, "No inventory data"),
            ("Net profit", "ZMW 0.00", THEME.success, "No finance data"),
        )
        self.metric_cards = []
        for index, (label, value, accent, supporting) in enumerate(cards):
            card = MetricCard(metrics, label, value, accent, supporting)
            card.configure(height=132)
            card.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else THEME.spacing_sm, THEME.spacing_sm if index < 3 else 0))
            self.metric_cards.append(card)

        lower = ctk.CTkFrame(scroll_area, fg_color="transparent")
        lower.pack(fill="x", padx=THEME.spacing_xl, pady=(THEME.spacing_lg, THEME.spacing_lg))
        lower.grid_columnconfigure(0, weight=2, uniform="overview")
        lower.grid_columnconfigure(1, weight=1, uniform="overview")

        sales_panel = ctk.CTkFrame(lower, fg_color="white", corner_radius=THEME.radius_md, border_width=1, border_color=THEME.line, height=220)
        sales_panel.grid(row=0, column=0, sticky="nsew", padx=(0, THEME.spacing_sm))
        ctk.CTkLabel(
            sales_panel,
            text="Sales overview",
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.section_title_px, weight="bold"),
        ).pack(anchor="w", padx=THEME.spacing_lg, pady=(THEME.spacing_lg, THEME.spacing_xs))
        ctk.CTkLabel(
            sales_panel,
            text="Sales data will appear after completed paid orders are recorded.",
            text_color=THEME.soft_text,
            font=ctk.CTkFont(size=THEME.body_px),
        ).pack(anchor="w", padx=THEME.spacing_lg)
        EmptyState(sales_panel, "No sales to display", "Live chart data is not available in this milestone.").pack(padx=THEME.spacing_lg, pady=THEME.spacing_lg, fill="both", expand=True)

        alerts_panel = ctk.CTkFrame(lower, fg_color="white", corner_radius=THEME.radius_md, border_width=1, border_color=THEME.line, height=220)
        alerts_panel.grid(row=0, column=1, sticky="nsew", padx=(THEME.spacing_sm, 0))
        ctk.CTkLabel(
            alerts_panel,
            text="Inventory alerts",
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.section_title_px, weight="bold"),
        ).pack(anchor="w", padx=THEME.spacing_lg, pady=(THEME.spacing_lg, THEME.spacing_md))
        StatusBadge(alerts_panel, "Near expiry - no data", "warning").pack(fill="x", padx=THEME.spacing_lg, pady=(0, THEME.spacing_sm))
        StatusBadge(alerts_panel, "Low stock - no data", "neutral").pack(fill="x", padx=THEME.spacing_lg)

        recent = ctk.CTkFrame(scroll_area, fg_color="transparent")
        recent.pack(fill="x", padx=THEME.spacing_xl, pady=(0, THEME.spacing_xl))
        ctk.CTkLabel(
            recent,
            text="Recent orders",
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.section_title_px, weight="bold"),
        ).pack(anchor="w", pady=(0, THEME.spacing_sm))
        DataTable(
            recent,
            ("Order", "Customer", "Total", "Status"),
            (),
            "No orders yet - completed orders will appear here.",
        ).pack(fill="x")

        self.metrics = metrics
        self.lower = lower
        self.sales_panel = sales_panel
        self.alerts_panel = alerts_panel

    def reflow(self, window_width: int) -> None:
        if window_width < 1050:
            columns = 2
            for card_index, card in enumerate(self.metric_cards):
                card.grid(row=card_index // columns, column=card_index % columns, sticky="ew", padx=THEME.spacing_sm, pady=(0, THEME.spacing_sm))
            for column in range(4):
                self.metrics.grid_columnconfigure(column, weight=0)
            for column in range(columns):
                self.metrics.grid_columnconfigure(column, weight=1, uniform="metric")
            self.lower.grid_columnconfigure(0, weight=1)
            self.lower.grid_columnconfigure(1, weight=0)
            self.sales_panel.grid(row=0, column=0, sticky="nsew", padx=0, pady=(0, THEME.spacing_sm))
            self.alerts_panel.grid(row=1, column=0, sticky="nsew", padx=0, pady=(THEME.spacing_sm, 0))
        else:
            for card_index, card in enumerate(self.metric_cards):
                card.grid(row=0, column=card_index, sticky="ew", padx=(0 if card_index == 0 else THEME.spacing_sm, THEME.spacing_sm if card_index < 3 else 0), pady=0)
            for column in range(4):
                self.metrics.grid_columnconfigure(column, weight=1, uniform="metric")
            self.lower.grid_columnconfigure(0, weight=2, uniform="overview")
            self.lower.grid_columnconfigure(1, weight=1, uniform="overview")
            self.sales_panel.grid(row=0, column=0, sticky="nsew", padx=(0, THEME.spacing_sm), pady=0)
            self.alerts_panel.grid(row=0, column=1, sticky="nsew", padx=(THEME.spacing_sm, 0), pady=0)


PAGE_CLASSES = {
    "Dashboard": DashboardPage,
    "Inventory": PlaceholderPage,
    "Customers": PlaceholderPage,
    "Orders": PlaceholderPage,
    "Finance": PlaceholderPage,
    "Recipes": PlaceholderPage,
    "Preferences": PlaceholderPage,
    "Reports": PlaceholderPage,
}
