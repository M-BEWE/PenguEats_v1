"""Reusable presentation components for the PenguEats desktop interface."""

from collections.abc import Sequence

import customtkinter as ctk

from ui.theme import THEME


class PageHeader(ctk.CTkFrame):
    def __init__(self, master, title: str, subtitle: str = "") -> None:
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self,
            text=title,
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.page_title_px, weight="bold"),
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                self,
                text=subtitle,
                text_color=THEME.soft_text,
                font=ctk.CTkFont(size=THEME.body_px),
            ).pack(anchor="w", pady=(THEME.spacing_xs, 0))


class MetricCard(ctk.CTkFrame):
    def __init__(
        self,
        master,
        label: str,
        value: str,
        accent: str | None = None,
        supporting_text: str = "",
    ) -> None:
        super().__init__(master, fg_color="white", corner_radius=THEME.radius_md, border_width=1, border_color=THEME.line)
        ctk.CTkFrame(self, fg_color=accent or THEME.ice_blue, corner_radius=3, width=4, height=38).place(x=0, y=THEME.spacing_lg)

        ctk.CTkLabel(
            self,
            text=label,
            text_color=THEME.soft_text,
            font=ctk.CTkFont(size=THEME.body_px),
        ).pack(anchor="w", padx=(THEME.spacing_lg, THEME.spacing_md), pady=(THEME.spacing_lg, THEME.spacing_xs))
        ctk.CTkLabel(
            self,
            text=value,
            text_color=accent or THEME.navy,
            font=ctk.CTkFont(size=26, weight="bold"),
        ).pack(anchor="w", padx=(THEME.spacing_lg, THEME.spacing_md), pady=(0, THEME.spacing_xs))
        if supporting_text:
            ctk.CTkLabel(
                self,
                text=supporting_text,
                text_color=THEME.soft_text,
                font=ctk.CTkFont(size=THEME.small_px),
            ).pack(anchor="w", padx=(THEME.spacing_lg, THEME.spacing_md), pady=(0, THEME.spacing_lg))


class PrimaryButton(ctk.CTkButton):
    def __init__(self, master, text: str, command=None) -> None:
        super().__init__(
            master,
            text=text,
            command=command,
            fg_color=THEME.warm_orange,
            hover_color="#D9842B",
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.body_px, weight="bold"),
            corner_radius=6,
            height=38,
        )


class SecondaryButton(ctk.CTkButton):
    def __init__(self, master, text: str, command=None) -> None:
        super().__init__(
            master,
            text=text,
            command=command,
            fg_color="white",
            hover_color=THEME.arctic_blue,
            text_color=THEME.navy,
            border_width=1,
            border_color=THEME.line,
            font=ctk.CTkFont(size=THEME.body_px),
            corner_radius=6,
            height=38,
        )


class StatusBadge(ctk.CTkFrame):
    def __init__(self, master, text: str, status: str = "neutral") -> None:
        colours = {
            "success": (THEME.success, "white"),
            "warning": ("#FFF4D6", "#8A6315"),
            "error": (THEME.error, "white"),
            "neutral": (THEME.arctic_blue, THEME.navy),
        }
        background, foreground = colours.get(status, colours["neutral"])
        super().__init__(master, fg_color=background, corner_radius=6)
        ctk.CTkLabel(
            self,
            text=text,
            text_color=foreground,
            font=ctk.CTkFont(size=11, weight="bold"),
        ).pack(padx=10, pady=(5, 6))


class EmptyState(ctk.CTkFrame):
    def __init__(self, master, title: str, message: str) -> None:
        super().__init__(master, fg_color=THEME.snow_white, corner_radius=THEME.radius_md)
        ctk.CTkLabel(
            self,
            text=title,
            text_color=THEME.navy,
            font=ctk.CTkFont(size=THEME.section_title_px, weight="bold"),
        ).pack(pady=(THEME.spacing_lg, THEME.spacing_xs))
        ctk.CTkLabel(
            self,
            text=message,
            text_color=THEME.soft_text,
            font=ctk.CTkFont(size=THEME.body_px),
            justify="center",
        ).pack(padx=THEME.spacing_lg, pady=(0, THEME.spacing_lg))


class DataTable(ctk.CTkFrame):
    def __init__(
        self,
        master,
        columns: Sequence[str],
        rows: Sequence[Sequence[str]],
        empty_message: str = "No records yet.",
    ) -> None:
        super().__init__(master, fg_color="white", corner_radius=THEME.radius_md, border_width=1, border_color=THEME.line)
        for column_index in range(len(columns)):
            self.grid_columnconfigure(column_index, weight=1)

        for column_index, name in enumerate(columns):
            ctk.CTkLabel(
                self,
                text=name.upper(),
                text_color=THEME.soft_text,
                font=ctk.CTkFont(size=THEME.small_px, weight="bold"),
            ).grid(row=0, column=column_index, sticky="ew", padx=THEME.spacing_md, pady=(THEME.spacing_md, THEME.spacing_sm))

        if not rows:
            ctk.CTkLabel(
                self,
                text=empty_message,
                text_color=THEME.soft_text,
                font=ctk.CTkFont(size=THEME.body_px),
            ).grid(row=1, column=0, columnspan=len(columns), sticky="w", padx=THEME.spacing_lg, pady=(THEME.spacing_md, THEME.spacing_lg))
            return

        for row_index, row in enumerate(rows, start=1):
            for column_index, value in enumerate(row):
                ctk.CTkLabel(
                    self,
                    text=str(value),
                    text_color=THEME.navy,
                    font=ctk.CTkFont(size=12),
                ).grid(row=row_index, column=column_index, sticky="ew", padx=14, pady=(5, 12))


class FormField(ctk.CTkFrame):
    def __init__(self, master, label: str, placeholder: str = "") -> None:
        super().__init__(master, fg_color="transparent")
        ctk.CTkLabel(
            self,
            text=label,
            text_color=THEME.navy,
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(anchor="w", pady=(0, 6))
        self.entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            fg_color="white",
            border_color=THEME.line,
            text_color=THEME.navy,
            height=42,
            corner_radius=6,
        )
        self.entry.pack(fill="x")
