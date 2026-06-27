"""Kivy mobile application for the FactoryFlow manufacturing demo.

This module keeps the UI self-contained: reusable widgets live near the screens
that use them, while data and authentication stay behind service classes.
"""

from __future__ import annotations

import os
import calendar
from dataclasses import replace
from datetime import date
from functools import partial

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform

from factoryflow.models import Client, Employee, Order
from factoryflow.permissions import can_access
from factoryflow.services.auth import AuthService
from factoryflow.services.repository import DemoRepository

BLUE = "#0B5ED7"
INK = "#152238"
MUTED = "#697386"
CANVAS = "#F3F6FB"
LINE = "#DDE5F0"
GREEN = "#08A64A"
ORANGE = "#F47A21"
RED = "#E54343"
SPLASH_LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "factoryflow-splash-logo.png")
ANDROID_LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "android-logo-on-transparent-background-free-vector.jpg")
IOS_LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "ios-apple-logo.jpg")


def rgba(value: str):
    """Convert a hex color constant into Kivy's RGBA tuple format."""

    return get_color_from_hex(value)


class Surface(BoxLayout):
    """Reusable card container that keeps its rounded background synced to layout changes."""

    color = ListProperty(rgba("#FFFFFF"))
    radius = NumericProperty(dp(12))

    def __init__(self, **kwargs):
        """Initialize the card and attach its background drawing instructions."""

        super().__init__(**kwargs)
        with self.canvas.before:
            self._color = Color(*self.color)
            self._shape = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._sync_canvas, size=self._sync_canvas, color=self._sync_color)

    def _sync_canvas(self, *_):
        """Keep the rounded rectangle aligned with the widget bounds."""

        self._shape.pos, self._shape.size = self.pos, self.size

    def _sync_color(self, *_):
        """Apply runtime color changes to the canvas background."""

        self._color.rgba = self.color


class FieldShell(Surface):
    """Rounded input container styled like the browser app form fields."""

    border_color = ListProperty(rgba("#DDE5F0"))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.after:
            self._border_color = Color(*self.border_color)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius), width=1)
        self.bind(pos=self._sync_border, size=self._sync_border, border_color=self._sync_border_color)

    def _sync_border(self, *_):
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)

    def _sync_border_color(self, *_):
        self._border_color.rgba = self.border_color


class CardShell(Surface):
    """White bordered card styled after the browser app panels."""

    border_color = ListProperty(rgba(LINE))

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.after:
            self._border_color = Color(*self.border_color)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self.radius), width=1)
        self.bind(pos=self._sync_border, size=self._sync_border, border_color=self._sync_border_color)

    def _sync_border(self, *_):
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, self.radius)

    def _sync_border_color(self, *_):
        self._border_color.rgba = self.border_color


class TapSurface(ButtonBehavior, Surface):
    """Clickable version of Surface used for cards and shortcut tiles."""

    pass


class TapCard(ButtonBehavior, CardShell):
    """Clickable bordered card."""

    pass


class IconButton(Button):
    """Compact text-icon button used by the mobile bottom navigation."""

    icon = ListProperty([])
    icon_color = ListProperty(rgba(BLUE))
    stroke = NumericProperty(dp(1.5))

    def __init__(self, icon, icon_color=None, **kwargs):
        self.icon = icon
        if icon_color is not None:
            self.icon_color = icon_color
        super().__init__(background_normal="", background_down="", **kwargs)
        self.bind(pos=self._sync_icon, size=self._sync_icon, icon=self._sync_icon, icon_color=self._sync_icon)

    def _sync_icon(self, *_):
        self.canvas.after.clear()
        if not self.icon:
            return
        cx = self.center_x
        top = self.y + self.height - dp(8)
        scale = dp(20) / 24
        with self.canvas.after:
            Color(*self.icon_color)
            for segment in self.icon:
                points = []
                for x, y in segment:
                    points.extend([cx + (x - 12) * scale, top - y * scale])
                Line(points=points, width=self.stroke, cap="round", joint="round")


class LineIcon(Widget):
    """Centered reusable line icon for report tiles."""

    icon = ListProperty([])
    icon_color = ListProperty(rgba(BLUE))
    stroke = NumericProperty(dp(1.8))

    def __init__(self, icon, icon_color=None, **kwargs):
        self.icon = icon
        if icon_color is not None:
            self.icon_color = icon_color
        super().__init__(**kwargs)
        self.bind(pos=self._draw_icon, size=self._draw_icon, icon=self._draw_icon, icon_color=self._draw_icon)

    def _draw_icon(self, *_):
        self.canvas.clear()
        if not self.icon or self.width <= 0 or self.height <= 0:
            return
        scale = min(self.width, self.height) / 34
        cx, cy = self.center
        with self.canvas:
            Color(*self.icon_color)
            for segment in self.icon:
                points = []
                for x, y in segment:
                    points.extend([cx + (x - 12) * scale, cy - (y - 12) * scale])
                Line(points=points, width=self.stroke, cap="round", joint="round")


class CalendarIcon(Widget):
    """Small calendar glyph for date fields."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._draw, size=self._draw)

    def _draw(self, *_):
        self.canvas.clear()
        if self.width <= 0 or self.height <= 0:
            return
        x = self.center_x - dp(7)
        y = self.center_y - dp(7)
        with self.canvas:
            Color(*rgba(INK))
            Line(rounded_rectangle=(x, y, dp(14), dp(14), dp(2)), width=1.4)
            Line(points=[x, y + dp(10), x + dp(14), y + dp(10)], width=1.2)
            Line(points=[x + dp(4), y + dp(15), x + dp(4), y + dp(11)], width=1.4)
            Line(points=[x + dp(10), y + dp(15), x + dp(10), y + dp(11)], width=1.4)


class CalendarButton(Button):
    """Transparent icon button that opens date fields."""

    def __init__(self, **kwargs):
        super().__init__(background_normal="", background_down="", background_color=(0, 0, 0, 0), **kwargs)
        self.bind(pos=self._draw_icon, size=self._draw_icon)

    def _draw_icon(self, *_):
        self.canvas.after.clear()
        if self.width <= 0 or self.height <= 0:
            return
        x = self.center_x - dp(7)
        y = self.center_y - dp(7)
        with self.canvas.after:
            Color(*rgba(INK))
            Line(rounded_rectangle=(x, y, dp(14), dp(14), dp(2)), width=1.4)
            Line(points=[x, y + dp(10), x + dp(14), y + dp(10)], width=1.2)
            Line(points=[x + dp(4), y + dp(15), x + dp(4), y + dp(11)], width=1.4)
            Line(points=[x + dp(10), y + dp(15), x + dp(10), y + dp(11)], width=1.4)


class ChevronButton(Button):
    """Transparent chevron button used inside dropdown fields."""

    def __init__(self, **kwargs):
        super().__init__(background_normal="", background_down="", background_color=(0, 0, 0, 0), **kwargs)
        self.bind(pos=self._draw_icon, size=self._draw_icon)

    def _draw_icon(self, *_):
        self.canvas.after.clear()
        if self.width <= 0 or self.height <= 0:
            return
        cx, cy = self.center
        with self.canvas.after:
            Color(*rgba(INK))
            Line(points=[cx - dp(5), cy + dp(2), cx, cy - dp(3), cx + dp(5), cy + dp(2)], width=1.7, cap="round", joint="round")


class FilterButton(Button):
    """Small funnel button for stock detail filtering."""

    active = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(background_normal="", background_down="", background_color=(0, 0, 0, 0), **kwargs)
        self.bind(pos=self._draw_icon, size=self._draw_icon, active=self._draw_icon)

    def _draw_icon(self, *_):
        self.canvas.after.clear()
        if self.width <= 0 or self.height <= 0:
            return
        cx, cy = self.center
        color = ORANGE if self.active else BLUE
        with self.canvas.after:
            Color(*rgba(color))
            Line(points=[cx - dp(9), cy + dp(7), cx + dp(9), cy + dp(7), cx + dp(3), cy, cx + dp(3), cy - dp(6), cx - dp(3), cy - dp(9), cx - dp(3), cy, cx - dp(9), cy + dp(7)], width=1.8, cap="round", joint="round")


class StepperButton(Button):
    """Transparent up/down control for numeric form fields."""

    def __init__(self, direction: str, **kwargs):
        self.direction = direction
        super().__init__(background_normal="", background_down="", background_color=(0, 0, 0, 0), **kwargs)
        self.bind(pos=self._draw_icon, size=self._draw_icon)

    def _draw_icon(self, *_):
        self.canvas.after.clear()
        if self.width <= 0 or self.height <= 0:
            return
        cx, cy = self.center
        with self.canvas.after:
            Color(*rgba("#8A93A3"))
            if self.direction == "up":
                Line(points=[cx - dp(4), cy - dp(1), cx, cy + dp(3), cx + dp(4), cy - dp(1)], width=1.7, cap="round", joint="round")
            else:
                Line(points=[cx - dp(4), cy + dp(1), cx, cy - dp(3), cx + dp(4), cy + dp(1)], width=1.7, cap="round", joint="round")


def open_date_picker(target):
    """Open a lightweight month picker and write dd-mm-yyyy into target."""

    today = date.today()
    root = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(12))
    root.add_widget(Label(text=f"[b]{today.strftime('%B %Y')}[/b]", markup=True, color=rgba(INK), font_size="16sp", size_hint_y=None, height=dp(34)))
    days = GridLayout(cols=7, spacing=dp(4), size_hint_y=None, height=dp(252))
    for weekday in ["M", "T", "W", "T", "F", "S", "S"]:
        days.add_widget(Label(text=weekday, color=rgba(MUTED), font_size="11sp", bold=True))
    popup = Popup(title="", content=root, size_hint=(None, None), size=(dp(330), dp(370)), auto_dismiss=True, separator_height=0)

    def choose(day):
        target.text = f"{day:02d}-{today.month:02d}-{today.year}"
        popup.dismiss()

    for week in calendar.monthcalendar(today.year, today.month):
        for day in week:
            if day == 0:
                days.add_widget(Label())
            else:
                button = Button(text=str(day), background_normal="", background_down="", background_color=rgba(BLUE if day == today.day else "#F8FAFD"), color=rgba("#FFFFFF" if day == today.day else INK), font_size="12sp")
                button.bind(on_release=lambda _, selected=day: choose(selected))
                days.add_widget(button)
    root.add_widget(days)
    popup.open()


class PrimaryButton(Button):
    """Consistent blue call-to-action button used in forms."""

    def __init__(self, text: str, **kwargs):
        """Create a fixed-height primary button with FactoryFlow styling."""

        super().__init__(text=text, size_hint_y=None, height=dp(46), background_normal="", background_down="", background_color=(0, 0, 0, 0), color=(1, 1, 1, 1), font_size="14sp", bold=True, **kwargs)
        with self.canvas.before:
            self._button_color = Color(*rgba(BLUE))
            self._button_shape = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.height / 2])
        self.bind(pos=self._sync_button_shape, size=self._sync_button_shape)

    def _sync_button_shape(self, *_):
        self._button_shape.pos = self.pos
        self._button_shape.size = self.size
        self._button_shape.radius = [self.height / 2]


class SelectOption(Button):
    """Dropdown option row styled to match FactoryFlow form controls."""

    def __init__(self, **kwargs):
        super().__init__(
            background_normal="",
            background_down="",
            background_color=rgba("#FFFFFF"),
            color=rgba(INK),
            font_size="12sp",
            size_hint_y=None,
            height=dp(38),
            halign="left",
            valign="middle",
            **kwargs,
        )
        self.bind(size=lambda inst, _: setattr(inst, "text_size", (inst.width - dp(18), inst.height)))


def text(value: str, size=13, color=INK, bold=False, **kwargs):
    """Create a left-aligned Kivy label with project colors and markup enabled."""

    return Label(text=value, markup=True, color=rgba(color), font_size=f"{size}sp", bold=bold, halign="left", valign="middle", size_hint_y=None, text_size=(None, None), **kwargs)


def fit_label(value: str, size=13, color=INK, bold=False, height=dp(22)):
    """Create a fixed-height label that wraps to its available width."""

    label = text(value, size, color, bold)
    label.height = height
    label.bind(size=lambda inst, _: setattr(inst, "text_size", (inst.width, None)))
    return label


def badge(value: str):
    """Render status text with operational colors used across orders, quality, and dispatch."""

    palette = {"In Production": "#E5F7EC", "Completed": "#E5F7EC", "Delivered": "#E5F7EC", "Passed": "#E5F7EC", "Dispatched": "#E5F7EC", "Ready": "#E5F7EC", "Ready for Dispatch": "#E5F7EC", "Pending": "#FFF1DE", "In Transit": "#FFF1DE", "Rework": "#FFF1DE", "Open": "#E8F0FF", "Quality Check": "#FFF1DE", "Rejected": "#FFE8E8"}
    colors = {"Rejected": RED, "Pending": ORANGE, "Rework": ORANGE, "In Transit": ORANGE, "Quality Check": ORANGE}
    b = Surface(orientation="horizontal", size_hint=(None, None), size=(dp(max(58, len(value) * 6.5)), dp(21)), padding=(dp(6), 0), color=rgba(palette.get(value, "#E8F0FF")), radius=dp(5))
    b.add_widget(Label(text=value, color=rgba(colors.get(value, GREEN)), font_size="8sp", bold=True))
    return b


def divider():
    """Return a one-pixel separator matching the app's card border color."""

    return Surface(size_hint_y=None, height=dp(1), color=rgba(LINE), radius=0)


def next_code(prefix: str, existing: list[str], width: int = 3) -> str:
    """Generate the next readable demo identifier for local mobile writes."""

    numbers = [int(code.rsplit("-", 1)[-1]) for code in existing if code.rsplit("-", 1)[-1].isdigit()]
    return f"{prefix}-{(max(numbers) + 1 if numbers else 1):0{width}}"


def form_field(label: str, hint: str = "", value: str = "", input_filter=None, trailing_icon: str | None = None, stepper=False):
    """Create a compact mobile form field with a consistent label."""

    wrap = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(5))
    wrap.add_widget(fit_label(f"[b]{label}[/b]", 10, MUTED, height=dp(18)))
    shell = FieldShell(size_hint_y=None, height=dp(44), padding=(dp(10), 0), color=rgba("#FFFFFF"), radius=dp(8))
    field = TextInput(
        text=value,
        hint_text=hint,
        multiline=False,
        input_filter=input_filter,
        font_size="13sp",
        padding=(0, dp(12)),
        background_normal="",
        background_active="",
        background_color=(0, 0, 0, 0),
        foreground_color=rgba(INK),
        hint_text_color=rgba("#A2AAB8"),
    )
    shell.add_widget(field)
    if trailing_icon == "calendar":
        field.bind(focus=lambda inst, active: open_date_picker(inst) if active else None)
        icon = CalendarButton(size_hint=(None, 1), width=dp(30))
        icon.bind(on_release=lambda _: open_date_picker(field))
        shell.add_widget(icon)
    if stepper:
        controls = BoxLayout(orientation="vertical", size_hint=(None, None), size=(dp(28), dp(24)), spacing=-dp(2), pos_hint={"center_y": .5})
        up = StepperButton("up", size_hint_y=None, height=dp(13))
        down = StepperButton("down", size_hint_y=None, height=dp(13))

        def adjust(delta):
            try:
                current = int(field.text or 0)
            except ValueError:
                current = 0
            field.text = str(max(0, current + delta))

        up.bind(on_release=lambda _: adjust(1))
        down.bind(on_release=lambda _: adjust(-1))
        controls.add_widget(up)
        controls.add_widget(down)
        shell.add_widget(controls)
    wrap.add_widget(shell)
    return wrap, field


def form_select(label: str, options: list[str], value: str):
    """Create a compact dropdown field with the same form rhythm as text inputs."""

    wrap = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(5))
    wrap.add_widget(fit_label(f"[b]{label}[/b]", 10, MUTED, height=dp(18)))
    shell = FieldShell(size_hint_y=None, height=dp(44), padding=(dp(10), 0), color=rgba("#FFFFFF"), radius=dp(8))
    field = Spinner(
        text=value,
        values=options,
        background_normal="",
        background_down="",
        background_color=(0, 0, 0, 0),
        color=rgba(INK),
        font_size="13sp",
        bold=True,
        option_cls=SelectOption,
        sync_height=True,
    )
    shell.add_widget(field)
    chevron = ChevronButton(size_hint=(None, 1), width=dp(28))
    chevron.bind(on_release=lambda _: field._toggle_dropdown())
    shell.add_widget(chevron)
    wrap.add_widget(shell)
    return wrap, field


def field_value(field) -> str:
    """Return a clean form value from a text input or styled spinner."""

    return field.text.replace("  ▾", "").strip()


class LineChartWidget(Widget):
    """Small dependency-free line chart for the mobile production dashboard."""

    def __init__(self, values, color=BLUE, fill="#E9F1FF", **kwargs):
        """Store chart values and redraw whenever Kivy lays out the widget."""

        super().__init__(**kwargs)
        self.values = values
        self.stroke = rgba(color)
        self.fill = rgba(fill)
        self.bind(pos=self.draw_chart, size=self.draw_chart)

    def draw_chart(self, *_):
        """Draw the grid, trend fill, line, and data points on the widget canvas."""

        self.canvas.clear()
        if not self.values or self.width <= 0 or self.height <= 0:
            return
        # Recompute points whenever Kivy changes the widget size so the chart
        # remains responsive on desktop preview and mobile screens.
        pad_x, pad_y = dp(12), dp(16)
        chart_w = max(1, self.width - pad_x * 2)
        chart_h = max(1, self.height - pad_y * 2)
        low, high = min(self.values), max(self.values)
        span = max(1, high - low)
        step = chart_w / max(1, len(self.values) - 1)
        points = []
        for index, value in enumerate(self.values):
            x = self.x + pad_x + index * step
            y = self.y + pad_y + ((value - low) / span) * chart_h
            points.extend([x, y])
        with self.canvas:
            Color(*rgba("#EDF2FA"))
            for i in range(4):
                y = self.y + pad_y + i * chart_h / 3
                Line(points=[self.x + pad_x, y, self.right - pad_x, y], width=1)
            Color(*self.fill)
            fill_points = [self.x + pad_x, self.y + pad_y] + points + [self.right - pad_x, self.y + pad_y]
            Line(points=fill_points, width=1.2)
            Color(*self.stroke)
            Line(points=points, width=2.2)
            for x, y in zip(points[::2], points[1::2]):
                Ellipse(pos=(x - dp(3), y - dp(3)), size=(dp(6), dp(6)))


class BarChartWidget(Widget):
    """Compact bar chart used for work-center output comparisons."""

    def __init__(self, values, colors, **kwargs):
        """Store bar values and colors for responsive canvas drawing."""

        super().__init__(**kwargs)
        self.values = values
        self.colors = colors
        self.bind(pos=self.draw_chart, size=self.draw_chart)

    def draw_chart(self, *_):
        """Draw proportional vertical bars for the configured values."""

        self.canvas.clear()
        if not self.values or self.width <= 0 or self.height <= 0:
            return
        max_value = max(self.values)
        gap = dp(14)
        chart_w = self.width - gap * (len(self.values) + 1)
        bar_w = max(dp(18), chart_w / len(self.values))
        with self.canvas:
            for index, value in enumerate(self.values):
                height = max(dp(8), (value / max_value) * (self.height - dp(22)))
                x = self.x + gap + index * (bar_w + gap)
                Color(*rgba("#EEF2F8"))
                Rectangle(pos=(x, self.y + dp(6)), size=(bar_w, self.height - dp(12)))
                Color(*rgba(self.colors[index]))
                Rectangle(pos=(x, self.y + dp(6)), size=(bar_w, height))


class DonutChartWidget(Widget):
    """Simple donut visualization for quality split data."""

    def __init__(self, values, colors, **kwargs):
        """Store segment values and colors for the donut chart."""

        super().__init__(**kwargs)
        self.values = values
        self.colors = colors
        self.bind(pos=self.draw_chart, size=self.draw_chart)

    def draw_chart(self, *_):
        """Draw colored pie segments and a white center cutout."""

        self.canvas.clear()
        total = sum(self.values)
        if total <= 0 or self.width <= 0 or self.height <= 0:
            return
        size = min(self.width, self.height) - dp(10)
        x = self.center_x - size / 2
        y = self.center_y - size / 2
        start = 0
        with self.canvas:
            for value, color in zip(self.values, self.colors):
                extent = 360 * value / total
                Color(*rgba(color))
                Ellipse(pos=(x, y), size=(size, size), angle_start=start, angle_end=start + extent)
                start += extent
            Color(*rgba("#FFFFFF"))
            inset = size * .58
            Ellipse(pos=(self.center_x - inset / 2, self.center_y - inset / 2), size=(inset, inset))


class FactoryScreen(Screen):
    """Base screen that provides the shared header, body, and bottom navigation."""

    def __init__(self, app_ref, title: str, **kwargs):
        """Build the shared shell and leave `self.body` for child screen content."""

        super().__init__(**kwargs)
        self.app_ref = app_ref
        root = BoxLayout(orientation="vertical", padding=(dp(16), dp(8), dp(16), dp(8)), spacing=dp(8))
        root.add_widget(self._header(title))
        self.body = BoxLayout(orientation="vertical")
        root.add_widget(self.body)
        root.add_widget(self._bottom_nav())
        self.add_widget(root)

    def _header(self, title):
        """Build the mobile header with back navigation and the current title."""

        header = BoxLayout(size_hint_y=None, height=dp(48))
        back = Button(text="<", font_size="20sp", color=rgba(INK), background_normal="", size_hint_x=None, width=dp(42))
        back.bind(on_release=lambda _: self.app_ref.go("dashboard"))
        header.add_widget(back if title != "Dashboard" else Label(size_hint_x=None, width=dp(42)))
        header.add_widget(Label(text=f"[b]{title}[/b]", markup=True, color=rgba(INK), font_size="15sp"))
        header.add_widget(Label(size_hint_x=None, width=dp(42)))
        return header

    def _bottom_nav(self):
        """Build the persistent bottom navigation used by all app screens."""

        row = Surface(orientation="horizontal", size_hint_y=None, height=dp(58), padding=(0, dp(3)), color=rgba("#FFFFFF"), radius=dp(8))
        icons = {
            "dashboard": [[(4, 11), (12, 4), (20, 11)], [(7, 10), (7, 20), (17, 20), (17, 10)], [(10, 20), (10, 14), (14, 14), (14, 20)]],
            "orders": [[(7, 4), (17, 4), (17, 20), (7, 20), (7, 4)], [(10, 8), (14, 8)], [(10, 12), (14, 12)], [(10, 16), (14, 16)]],
            "production": [[(12, 5), (12, 8)], [(12, 16), (12, 19)], [(5, 12), (8, 12)], [(16, 12), (19, 12)], [(16, 8), (8, 16)], [(8, 8), (16, 16)], [(8, 12), (10, 8), (14, 8), (16, 12), (14, 16), (10, 16), (8, 12)]],
            "reports": [[(5, 19), (19, 19)], [(7, 19), (7, 12)], [(12, 19), (12, 7)], [(17, 19), (17, 10)]],
        }
        icon_colors = {"dashboard": BLUE, "orders": ORANGE, "production": GREEN, "reports": "#7C3AED"}
        for label, screen in [("Home", "dashboard"), ("Orders", "orders"), ("Production", "production"), ("More", "reports")]:
            if not self.app_ref.allowed(screen):
                continue
            button = IconButton(icons[screen], icon_color=rgba(icon_colors[screen]), text=f"\n\n{label}", font_size="10sp", color=rgba(BLUE if self.name == screen else MUTED), halign="center", valign="bottom")
            button.bind(size=lambda inst, _: setattr(inst, "text_size", inst.size))
            button.bind(on_release=partial(lambda s, _, dest: s.app_ref.go(dest), self, dest=screen))
            row.add_widget(button)
        return row

    def scroll(self):
        """Create a vertical scroll container for screen-specific content."""

        content = GridLayout(cols=1, size_hint_y=None, spacing=dp(10), padding=(0, dp(4), 0, dp(4)))
        content.bind(minimum_height=content.setter("height"))
        view = ScrollView(bar_width=dp(3), scroll_type=["bars", "content"])
        view.add_widget(content)
        self.body.add_widget(view)
        return content


class SplashScreen(Screen):
    """Brand-first loading screen shown before the login form."""

    def __init__(self, app_ref, **kwargs):
        """Create the centered splash layout with logo, title, and progress dots."""

        super().__init__(**kwargs)
        self.app_ref = app_ref
        root = BoxLayout(orientation="vertical", padding=(dp(28), dp(72), dp(28), dp(22)))
        root.add_widget(Label(size_hint_y=.9))
        root.add_widget(Image(source=SPLASH_LOGO_PATH, size_hint_y=None, height=dp(165), fit_mode="contain"))
        root.add_widget(Label(text="[b]FactoryFlow[/b]", markup=True, color=rgba("#0B3A80"), font_size="27sp", size_hint_y=None, height=dp(44)))
        root.add_widget(Label(text="Manufacturing Excellence\nStreamlined", color=rgba(MUTED), font_size="12sp", halign="center", size_hint_y=None, height=dp(44)))
        root.add_widget(Label(size_hint_y=1.4))
        dots = BoxLayout(size_hint=(None, None), size=(dp(72), dp(18)), spacing=dp(5), pos_hint={"center_x": .5})
        for width, color in [(5, "#D7E1EF"), (5, "#D7E1EF"), (22, BLUE), (5, "#D7E1EF"), (5, "#D7E1EF")]:
            dots.add_widget(Surface(size_hint=(None, None), size=(dp(width), dp(5)), color=rgba(color), radius=dp(3)))
        root.add_widget(dots)
        root.add_widget(Label(size_hint_y=.5))
        self.add_widget(root)

    def on_enter(self, *_):
        # Keep the splash lightweight: no auth work happens here, only a timed
        # transition that mirrors a native mobile app launch.
        Clock.schedule_once(lambda _: self.app_ref.go("login"), 1.6)


class LoginScreen(Screen):
    """Email/password login form shown after the splash screen."""

    def __init__(self, app_ref, **kwargs):
        """Create the mobile login form and platform sign-in options."""

        super().__init__(**kwargs)
        self.app_ref = app_ref
        layout = BoxLayout(orientation="vertical", padding=(dp(28), dp(70), dp(28), dp(34)), spacing=dp(12))
        layout.add_widget(Label(size_hint_y=.35))
        layout.add_widget(Label(text="[b]Welcome Back![/b]", markup=True, font_size="23sp", color=rgba(INK), size_hint_y=None, height=dp(36)))
        layout.add_widget(Label(text="Login to continue", font_size="12sp", color=rgba(MUTED), size_hint_y=None, height=dp(22)))
        layout.add_widget(Label(size_hint_y=.08))
        self.email = self._field("Email", "Enter your email", value="admin@factoryflow.com")
        self.password = self._field("Password", "Enter your password", value="factory123", password=True)
        layout.add_widget(self.email)
        layout.add_widget(self.password)
        layout.add_widget(Label(text="Forgot Password?", color=rgba(BLUE), font_size="11sp", halign="right", size_hint_y=None, height=dp(25)))
        self.message = Label(text="", color=rgba(RED), font_size="11sp", size_hint_y=None, height=dp(20))
        layout.add_widget(self.message)
        submit = PrimaryButton("Login")
        submit.bind(on_release=self.login)
        layout.add_widget(submit)
        layout.add_widget(Label(size_hint_y=.08))
        layout.add_widget(Label(text="or continue with", color=rgba(MUTED), font_size="11sp", size_hint_y=None, height=dp(24)))
        socials = BoxLayout(size_hint=(None, None), size=(dp(126), dp(54)), spacing=dp(18), pos_hint={"center_x": .5})
        android = TapSurface(size_hint=(None, None), size=(dp(54), dp(54)), color=rgba("#FFFFFF"), radius=dp(8), padding=dp(10))
        android.add_widget(Image(source=ANDROID_LOGO_PATH, fit_mode="contain"))
        socials.add_widget(android)
        ios = TapSurface(size_hint=(None, None), size=(dp(54), dp(54)), color=rgba("#FFFFFF"), radius=dp(8), padding=dp(5))
        ios.add_widget(Image(source=IOS_LOGO_PATH, fit_mode="contain"))
        socials.add_widget(ios)
        layout.add_widget(socials)
        layout.add_widget(Label(text="Don't have an account? [color=0757C9]Sign Up[/color]", markup=True, color=rgba(MUTED), font_size="11sp", size_hint_y=None, height=dp(25)))
        self.add_widget(layout)

    def _field(self, label, hint, value="", password=False):
        """Create a labeled text input matching the mobile form style."""

        wrap = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(75), spacing=dp(3))
        wrap.add_widget(fit_label(label, 11, INK, height=dp(19)))
        field = TextInput(text=value, hint_text=hint, password=password, multiline=False, font_size="12sp", padding=(dp(12), dp(11)), background_normal="", background_active="", background_color=rgba("#F8FAFD"), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"))
        wrap.add_widget(field)
        return wrap

    def login(self, *_):
        """Validate credentials through AuthService and move to the dashboard."""

        ok, message = self.app_ref.auth.login(self.email.children[0].text, self.password.children[0].text)
        self.message.text = message
        if ok:
            self.app_ref.go("dashboard")


class FactoryFlowApp(App):
    """Application root that wires services, screens, and navigation together."""

    title = "FactoryFlow"

    def build(self):
        """Create the screen manager and register every navigable screen."""

        # Keep desktop development faithful to the target mobile viewport.
        if platform in ("win", "linux", "macosx"):
            Window.size = (390, 844)
        Window.clearcolor = rgba(CANVAS)
        self.repo = DemoRepository()
        self.auth = AuthService()
        self.clients_store = self.repo.clients()
        self.orders_store = self.repo.orders()
        self.employees_store = self.repo.employees()
        self.tasks_store = self.repo.tasks()
        self.quality_store = self.repo.quality_checks()
        self.dispatch_store = self.repo.dispatches()
        self.inventory_store = {
            "raw_materials": 120,
            "finished_goods": 80,
            "low_stock_alerts": 5,
            "total_items": 200,
            "total_value": "₹25,40,000",
            "stock_in_today": 120,
            "stock_out_today": 80,
        }
        self.manager = ScreenManager(transition=SlideTransition(duration=.18))

        # Register every route-like screen in one place so bottom navigation,
        # report tiles, and deep links can use the same stable screen names.
        self.manager.add_widget(SplashScreen(self, name="splash"))
        self.manager.add_widget(LoginScreen(self, name="login"))
        self.manager.add_widget(DashboardScreen(self, name="dashboard"))
        self.manager.add_widget(ListScreen(self, name="clients", title="Clients", kind="clients"))
        self.manager.add_widget(ListScreen(self, name="orders", title="Orders", kind="orders"))
        self.manager.add_widget(ProductionScreen(self, name="production"))
        self.manager.add_widget(ProductionEntryScreen(self, name="production_entry"))
        self.manager.add_widget(InventoryScreen(self, name="inventory"))
        self.manager.add_widget(RawMaterialsScreen(self, name="raw_materials"))
        self.manager.add_widget(ListScreen(self, name="employees", title="Employees", kind="employees"))
        self.manager.add_widget(ListScreen(self, name="tasks", title="Tasks", kind="tasks"))
        self.manager.add_widget(ListScreen(self, name="quality", title="Quality Checks", kind="quality"))
        self.manager.add_widget(ListScreen(self, name="dispatches", title="Dispatches", kind="dispatches"))
        self.manager.add_widget(ReportsScreen(self, name="reports"))
        self.manager.add_widget(ProfileScreen(self, name="profile"))
        if os.getenv("FACTORYFLOW_DEMO_BYPASS") == "1":
            self.manager.current = "dashboard"
        else:
            self.manager.current = "splash"
        return self.manager

    def go(self, name: str):
        """Navigate to a named screen with a simple directional slide."""

        if name not in {"splash", "login"} and not self.allowed(name):
            self.manager.current = "dashboard" if self.allowed("dashboard") else "login"
            return
        self.manager.transition.direction = "left" if name != "dashboard" else "right"
        self.manager.current = name

    def allowed(self, screen: str) -> bool:
        """Check whether the signed-in mobile user may open a screen."""

        user = self.auth.current_user
        if not user:
            return True
        permission = "inventory" if screen == "raw_materials" else screen
        return can_access(str(user["role"]), permission)

    def can_write(self) -> bool:
        """Match the web demo rule: clients can view but cannot edit records."""

        user = self.auth.current_user
        return not user or user.get("role") != "client"

    def data_for(self, kind: str):
        """Return mutable mobile demo data for a list screen."""

        return {
            "clients": self.clients_store,
            "orders": self.orders_store,
            "employees": self.employees_store,
            "tasks": self.tasks_store,
            "quality": self.quality_store,
            "dispatches": self.dispatch_store,
        }[kind]

    def add_client(self, values: dict[str, str]) -> None:
        self.clients_store.append(Client(next_code("C", [item.code for item in self.clients_store], 4), values["name"], values["contact"], values["phone"], values["email"], values.get("gst", ""), values.get("address", "")))

    def add_employee(self, values: dict[str, str]) -> None:
        self.employees_store.append(Employee(next_code("EMP", [item.employee_id for item in self.employees_store]), values["name"], values["designation"], values["department"], values["phone"], values["email"], values["joined"]))

    def add_order(self, values: dict[str, str]) -> None:
        self.orders_store.insert(0, Order(next_code("ORD", [item.number for item in self.orders_store], 6), values["client"], values["product"], int(values["quantity"]), values["due_date"], values.get("status", "Pending"), int(values["value"])))

    def update_order(self, number: str, values: dict[str, str]) -> bool:
        for index, order in enumerate(self.orders_store):
            if order.number == number:
                updates = {key: value for key, value in values.items() if value and value != "No change"}
                for key in ("quantity", "value"):
                    if key in updates:
                        updates[key] = int(updates[key])
                self.orders_store[index] = replace(order, **updates)
                return True
        return False

    def order_by_number(self, number: str):
        """Find an order in the local mobile demo store."""

        lookup = number.strip().upper()
        for order in self.orders_store:
            if order.number.upper() == lookup:
                return order
        return None

    def update_task(self, task_index: int, values: dict[str, str]) -> bool:
        if task_index < 0 or task_index >= len(self.tasks_store):
            return False
        updates = {key: value for key, value in values.items() if value}
        self.tasks_store[task_index] = replace(self.tasks_store[task_index], **updates)
        return True

    def update_task_by_title(self, title: str, values: dict[str, str]) -> bool:
        for index, task in enumerate(self.tasks_store):
            if task.title == title:
                return self.update_task(index, values)
        return False

    def task_by_title(self, title: str):
        """Find a task in the local mobile demo store."""

        for task in self.tasks_store:
            if task.title == title:
                return task
        return None


class DashboardScreen(FactoryScreen):
    """Home screen showing KPIs, quick actions, and recent orders."""

    def __init__(self, app_ref, **kwargs):
        """Populate dashboard cards from deterministic demo metrics and orders."""

        super().__init__(app_ref, "Dashboard", **kwargs)
        content = self.scroll()
        hero = Surface(orientation="vertical", size_hint_y=None, height=dp(215), padding=dp(14), spacing=dp(10), color=rgba(BLUE), radius=dp(12))
        hero.add_widget(fit_label("[b]Today's Overview[/b]", 14, "#FFFFFF", height=dp(25)))
        grid = GridLayout(cols=2, size_hint_y=None, height=dp(148), spacing=dp(8))
        for title, value, tone in [("Active Orders", "18", "#E9F1FF"), ("In Production", "12", "#E9F1FF"), ("Completed", "25", "#E9F8EE"), ("Delayed", "5", "#FFE9E7")]:
            tile = Surface(orientation="vertical", padding=dp(8), spacing=dp(2), color=rgba(tone), radius=dp(8))
            tile.add_widget(fit_label(title, 9, MUTED, height=dp(18)))
            tile.add_widget(fit_label(f"[b]{value}[/b]", 20, RED if title == "Delayed" else "#0B4A9A", height=dp(32)))
            grid.add_widget(tile)
        hero.add_widget(grid); content.add_widget(hero)
        content.add_widget(fit_label("[b]Quick Actions[/b]", 14, INK, height=dp(28)))
        actions = GridLayout(cols=4, size_hint_y=None, height=dp(78), spacing=dp(8))
        for icon, title, dest in [("18", "Orders", "orders"), ("12", "Production", "production"), ("200", "Inventory", "inventory"), ("4", "Tasks", "tasks")]:
            item = TapSurface(orientation="vertical", padding=(0, dp(8)), color=rgba("#FFFFFF"), radius=dp(9))
            item.add_widget(Label(text=icon, font_size="22sp", color=rgba(BLUE)))
            item.add_widget(Label(text=title, font_size="9sp", color=rgba(INK)))
            item.bind(on_release=lambda _, d=dest: app_ref.go(d)); actions.add_widget(item)
        content.add_widget(actions)
        content.add_widget(fit_label("[b]Recent Orders[/b]                                  [color=0757C9]See All[/color]", 14, INK, height=dp(30)))
        for order in app_ref.orders_store[:3]:
            content.add_widget(order_card(order, lambda _: app_ref.go("orders")))


def order_card(order, action):
    """Build the compact order summary card reused by dashboard and order lists."""

    row = TapSurface(orientation="horizontal", size_hint_y=None, height=dp(92), padding=(dp(12), dp(9)), color=rgba("#FFFFFF"), radius=dp(10))
    left = BoxLayout(orientation="vertical")
    left.add_widget(fit_label(f"[b]{order.number}[/b]", 11, INK, height=dp(22)))
    left.add_widget(fit_label(order.client, 10, MUTED, height=dp(18)))
    left.add_widget(fit_label(f"Due: {order.due_date}", 9, MUTED, height=dp(18)))
    row.add_widget(left)
    right = BoxLayout(orientation="vertical", size_hint_x=.55)
    right.add_widget(fit_label(f"{order.quantity} Units", 10, INK, height=dp(22)))
    right.add_widget(fit_label(f"Value: ₹{order.value:,}", 9, INK, height=dp(20)))
    right.add_widget(badge(order.status))
    row.add_widget(right); row.bind(on_release=action)
    return row


class ListScreen(FactoryScreen):
    """Shared searchable list screen for simple repository-backed datasets."""

    def __init__(self, app_ref, title, kind, **kwargs):
        """Create a search box and result list for the selected repository kind."""

        self.kind = kind
        super().__init__(app_ref, title, **kwargs)
        content = self.scroll()
        self.notice = fit_label("", 11, GREEN, height=dp(0))
        if self.kind == "orders" and app_ref.can_write():
            self._add_order_controls(content)
            content.add_widget(self.notice)
        else:
            search_shell = FieldShell(size_hint_y=None, height=dp(44), padding=(dp(12), 0), color=rgba("#FFFFFF"), radius=dp(9))
            search = TextInput(hint_text=f"Search {title.lower()}…", multiline=False, padding=(0, dp(12)), background_normal="", background_active="", background_color=(0, 0, 0, 0), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"), font_size="13sp")
            search.bind(text=self.filter_items); search_shell.add_widget(search); content.add_widget(search_shell)
            content.add_widget(Surface(size_hint_y=None, height=dp(2), color=rgba(CANVAS), radius=0))
        if app_ref.can_write() and self.kind != "orders":
            self._add_controls(content)
            content.add_widget(self.notice)
        self.results = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
        self.results.bind(minimum_height=self.results.setter("height")); content.add_widget(self.results)
        self.populate("")

    def filter_items(self, _, value):
        """Refresh the visible rows whenever the search field changes."""

        self.populate(value.lower())

    def populate(self, query):
        """Load repository records and keep only rows matching the search query."""

        self.results.clear_widgets()
        # Map the UI's stable list kinds to repository methods instead of
        # branching through separate near-identical screen classes.
        data = self.app_ref.data_for(self.kind)
        for index, item in enumerate(data):
            haystack = " ".join(str(v) for v in item.__dict__.values()).lower()
            if query in haystack:
                self.results.add_widget(self._card(item, index))

    def _values(self, field_names):
        """Read text values from a field dictionary."""

        return {name: field_value(self.fields[name]) for name in field_names}

    def _set_notice(self, message: str, tone=GREEN):
        self.notice.height = dp(24)
        self.notice.color = rgba(tone)
        self.notice.text = message

    def _add_controls(self, content):
        """Add mobile equivalents of the web app write forms."""

        if self.kind not in {"clients", "employees", "orders", "tasks"}:
            return
        if self.kind == "orders":
            self._add_order_controls(content)
            return
        if self.kind == "tasks":
            self._add_task_controls(content)
            return
        if self.kind == "employees":
            self._add_employee_controls(content)
            return
        self.fields = {}
        panel = Surface(orientation="vertical", size_hint_y=None, padding=dp(12), spacing=dp(7), color=rgba("#FFFFFF"), radius=dp(10))
        title = {"clients": "Client onboarding", "employees": "Employee onboarding", "orders": "Add order", "tasks": "Task update"}[self.kind]
        panel.add_widget(fit_label(f"[b]{title}[/b]", 13, INK, height=dp(24)))

        fields = {
            "clients": [("name", "Company", ""), ("contact", "Contact person", ""), ("phone", "Phone", ""), ("email", "Email", ""), ("gst", "GST", ""), ("address", "Address", "")],
            "employees": [("name", "Name", ""), ("designation", "Designation", ""), ("department", "Department", ""), ("phone", "Phone", ""), ("email", "Email", ""), ("joined", "Joined date", "")],
            "orders": [("client", "Client", ""), ("product", "Product", ""), ("quantity", "Quantity", "", "int"), ("due_date", "Due date", ""), ("status", "Status", "Pending"), ("value", "Value", "", "int")],
            "tasks": [("task_title", "Task", ""), ("assignee", "Assignee", ""), ("due_date", "Due date", ""), ("priority", "Priority", ""), ("status", "Status", "")],
        }[self.kind]
        for spec in fields:
            name, label, default = spec[:3]
            input_filter = spec[3] if len(spec) > 3 else None
            if self.kind == "tasks" and name == "task_title":
                task_titles = [task.title for task in self.app_ref.tasks_store]
                wrap, field = form_select(label, task_titles, task_titles[0] if task_titles else "")
            elif self.kind == "tasks" and name == "due_date":
                wrap, field = form_field(label, hint="dd-mm-yyyy", value=default, trailing_icon="calendar")
            elif self.kind == "tasks" and name == "priority":
                wrap, field = form_select(label, ["No change", "High", "Medium", "Low"], "No change")
            elif self.kind == "tasks" and name == "status":
                wrap, field = form_select(label, ["No change", "Open", "In Progress", "Completed", "Delayed"], "No change")
            else:
                wrap, field = form_field(label, value=default, input_filter=input_filter)
            self.fields[name] = field
            panel.add_widget(wrap)

        button_text = {"clients": "Add Client", "employees": "Add Employee", "orders": "Add Order", "tasks": "Update Task"}[self.kind]
        save = PrimaryButton(button_text)
        save.bind(on_release=self._save_form)
        panel.add_widget(save)

        if self.kind == "orders":
            panel.add_widget(divider())
            panel.add_widget(fit_label("[b]Edit order[/b]", 13, INK, height=dp(24)))
            self.edit_fields = {}
            for name, label, default, *rest in [("number", "Order number", "ORD-000123"), ("status", "Status", ""), ("due_date", "Due date", ""), ("quantity", "Quantity", "", "int"), ("value", "Value", "", "int")]:
                wrap, field = form_field(label, value=default, input_filter=rest[0] if rest else None)
                self.edit_fields[name] = field
                panel.add_widget(wrap)
            update = PrimaryButton("Update Order")
            update.bind(on_release=self._update_order)
            panel.add_widget(update)

        panel.height = dp(92 + (len(fields) * 68) + (340 if self.kind == "orders" else 0))
        content.add_widget(panel)

    def _add_task_controls(self, content):
        """Render the task update form in a polished mobile card."""

        panel = CardShell(orientation="vertical", size_hint_y=None, height=dp(520), padding=(dp(14), dp(14)), spacing=dp(10), color=rgba("#FFFFFF"), radius=dp(12))
        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(50), spacing=dp(2))
        header.add_widget(fit_label("[b]Task update[/b]", 14, INK, height=dp(24)))
        header.add_widget(fit_label("Choose a task and update its workflow details.", 12, MUTED, height=dp(22)))
        panel.add_widget(header)

        self.fields = {}
        task_titles = [task.title for task in self.app_ref.tasks_store]
        controls = [
            ("task_title", lambda: form_select("Task", task_titles, task_titles[0] if task_titles else "")),
            ("assignee", lambda: form_field("Assignee")),
            ("due_date", lambda: form_field("Due date", hint="dd-mm-yyyy", trailing_icon="calendar")),
            ("priority", lambda: form_select("Priority", ["No change", "High", "Medium", "Low"], "No change")),
            ("status", lambda: form_select("Status", ["No change", "Open", "In Progress", "Completed", "Delayed"], "No change")),
        ]
        for name, factory in controls:
            wrap, field = factory()
            self.fields[name] = field
            panel.add_widget(wrap)
        self.fields["task_title"].bind(text=self._fill_task_details)
        if task_titles:
            self._fill_task_details(None, task_titles[0])

        save = PrimaryButton("Update Task", size_hint_x=None, width=dp(220), pos_hint={"center_x": .5})
        save.bind(on_release=self._save_form)
        panel.add_widget(save)
        content.add_widget(panel)

    def _add_employee_controls(self, content):
        """Render employee onboarding with aligned card spacing."""

        panel = CardShell(orientation="vertical", size_hint_y=None, height=dp(635), padding=(dp(14), dp(16)), spacing=dp(10), color=rgba("#FFFFFF"), radius=dp(12))
        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(50), spacing=dp(2))
        header.add_widget(fit_label("[b]Employee onboarding[/b]", 14, INK, height=dp(24)))
        header.add_widget(fit_label("Complete employee details and save the record.", 12, MUTED, height=dp(22)))
        panel.add_widget(header)

        self.fields = {}
        for name, label in [("name", "Name"), ("designation", "Designation"), ("department", "Department"), ("phone", "Phone"), ("email", "Email"), ("joined", "Joined date")]:
            if name == "joined":
                wrap, field = form_field(label, hint="dd-mm-yyyy", trailing_icon="calendar")
            else:
                wrap, field = form_field(label)
            self.fields[name] = field
            panel.add_widget(wrap)

        save = PrimaryButton("Add Employee", size_hint_x=None, width=dp(220), pos_hint={"center_x": .5})
        save.bind(on_release=self._save_form)
        panel.add_widget(save)
        content.add_widget(panel)

    def _fill_task_details(self, _, value):
        """Populate task update fields when a task is selected."""

        task = self.app_ref.task_by_title(field_value(self.fields["task_title"]) if hasattr(self, "fields") and "task_title" in self.fields else value)
        if not task:
            task = self.app_ref.task_by_title(value)
        if not task:
            return
        self.fields["assignee"].text = task.assignee
        self.fields["due_date"].text = task.due_date
        self.fields["priority"].text = task.priority
        self.fields["status"].text = task.status

    def _add_order_controls(self, content):
        """Render the Orders add/edit forms in a compact web-like layout."""

        panel = CardShell(orientation="vertical", size_hint_y=None, height=dp(790), padding=dp(14), spacing=dp(10), color=rgba("#FFFFFF"), radius=dp(12))
        accent = Surface(size_hint_y=None, height=dp(4), color=rgba(BLUE), radius=dp(2))
        panel.add_widget(accent)
        panel.add_widget(fit_label("[b]Orders[/b] [color=697386](%s)[/color]" % len(self.app_ref.orders_store), 15, INK, height=dp(28)))
        search_shell = FieldShell(size_hint_y=None, height=dp(44), padding=(dp(12), 0), color=rgba("#FFFFFF"), radius=dp(9))
        search = TextInput(hint_text="Search orders...", multiline=False, padding=(0, dp(12)), background_normal="", background_active="", background_color=(0, 0, 0, 0), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"), font_size="13sp")
        search.bind(text=self.filter_items)
        search_shell.add_widget(search)
        panel.add_widget(search_shell)
        panel.add_widget(fit_label("[b]Add order[/b]\n[color=697386]Complete the fields and save the record.[/color]", 14, INK, height=dp(46)))

        self.fields = {}
        add_grid = GridLayout(cols=2, size_hint_y=None, height=dp(218), spacing=(dp(10), dp(8)))
        for name, label, default, *rest in [
            ("client", "Client", ""),
            ("product", "Product", ""),
            ("quantity", "Quantity", "1", "int"),
            ("due_date", "Due date", ""),
            ("status", "Status", "Pending"),
            ("value", "Value", "", "int"),
        ]:
            if name == "status":
                wrap, field = form_select(label, ["Pending", "In Production", "Completed", "Ready for Dispatch"], default)
            elif name == "due_date":
                wrap, field = form_field(label, hint="dd-mm-yyyy", value=default, trailing_icon="calendar")
            elif name == "quantity":
                wrap, field = form_field(label, value=default, input_filter="int", stepper=True)
            else:
                wrap, field = form_field(label, value=default, input_filter=rest[0] if rest else None)
            self.fields[name] = field
            add_grid.add_widget(wrap)
        panel.add_widget(add_grid)

        add_button = PrimaryButton("Add Order", size_hint_x=None, width=dp(165))
        add_button.bind(on_release=self._save_form)
        panel.add_widget(add_button)
        panel.add_widget(divider())
        panel.add_widget(fit_label("[b]Edit order[/b]\n[color=697386]Complete the fields and save the record.[/color]", 14, INK, height=dp(46)))

        self.edit_fields = {}
        edit_grid = GridLayout(cols=2, size_hint_y=None, height=dp(218), spacing=(dp(10), dp(8)))
        for name, label, default, *rest in [
            ("number", "Order number", "ORD-000123"),
            ("status", "Status", ""),
            ("due_date", "Due date", ""),
            ("quantity", "Quantity", "", "int"),
            ("value", "Value", "", "int"),
        ]:
            if name == "status":
                wrap, field = form_select(label, ["No change", "Pending", "In Production", "Completed", "Ready for Dispatch", "Delivered"], "No change")
            elif name == "due_date":
                wrap, field = form_field(label, hint="dd-mm-yyyy", value=default, trailing_icon="calendar")
            elif name == "quantity":
                wrap, field = form_field(label, value=default, input_filter="int", stepper=True)
            else:
                wrap, field = form_field(label, value=default, input_filter=rest[0] if rest else None)
            self.edit_fields[name] = field
            edit_grid.add_widget(wrap)
        self.edit_fields["number"].bind(text=self._fill_order_details)
        edit_grid.add_widget(Label())
        panel.add_widget(edit_grid)

        update_button = PrimaryButton("Update Order", size_hint_x=None, width=dp(165))
        update_button.bind(on_release=self._update_order)
        panel.add_widget(update_button)
        content.add_widget(panel)

    def _save_form(self, *_):
        try:
            if self.kind == "clients":
                required = ["name", "contact", "phone", "email"]
                values = self._values(["name", "contact", "phone", "email", "gst", "address"])
                if any(not values[name] for name in required):
                    raise ValueError("Complete company, contact, phone, and email.")
                self.app_ref.add_client(values)
            elif self.kind == "employees":
                required = ["name", "designation", "department", "phone", "email", "joined"]
                values = self._values(required)
                if any(not values[name] for name in required):
                    raise ValueError("Complete all employee fields.")
                self.app_ref.add_employee(values)
            elif self.kind == "orders":
                required = ["client", "product", "quantity", "due_date", "value"]
                values = self._values(["client", "product", "quantity", "due_date", "status", "value"])
                if any(not values[name] for name in required):
                    raise ValueError("Complete client, product, quantity, due date, and value.")
                self.app_ref.add_order(values)
            elif self.kind == "tasks":
                values = self._values(["task_title", "assignee", "due_date", "priority", "status"])
                task_title = values.pop("task_title")
                values = {key: value for key, value in values.items() if value and value != "No change"}
                if not self.app_ref.update_task_by_title(task_title, values):
                    raise ValueError("Task not found.")
            self._set_notice("Saved successfully.")
            self.populate("")
        except ValueError as exc:
            self._set_notice(str(exc), RED)

    def _update_order(self, *_):
        try:
            values = {name: field_value(field) for name, field in self.edit_fields.items()}
            number = values.pop("number")
            if not number:
                raise ValueError("Enter an order number.")
            if not self.app_ref.update_order(number, values):
                raise ValueError("Order number not found.")
            self._set_notice("Order updated successfully.")
            self.populate("")
        except ValueError as exc:
            self._set_notice(str(exc), RED)

    def _fill_order_details(self, _, value):
        """Populate edit fields when the user enters a known order number."""

        order = self.app_ref.order_by_number(value)
        if not order:
            return
        self.edit_fields["status"].text = order.status
        self.edit_fields["due_date"].text = order.due_date
        self.edit_fields["quantity"].text = str(order.quantity)
        self.edit_fields["value"].text = str(order.value)
        self._set_notice(f"Loaded {order.number}.")

    def _card(self, item, index=0):
        """Render one repository record as a tappable list card."""

        card = TapSurface(orientation="horizontal", size_hint_y=None, height=dp(75), padding=(dp(12), dp(9)), color=rgba("#FFFFFF"), radius=dp(10))
        if self.kind == "clients":
            initial = Surface(size_hint=(None, None), size=(dp(38), dp(38)), color=rgba("#EAF1FF"), radius=dp(19)); initial.add_widget(Label(text=item.name[:2].upper(), color=rgba(BLUE), font_size="11sp", bold=True)); card.add_widget(initial)
            details = BoxLayout(orientation="vertical", padding=(dp(10), 0)); details.add_widget(fit_label(f"[b]{item.name}[/b]", 11, INK, height=dp(22))); details.add_widget(fit_label(f"{item.contact}  •  {item.phone}", 9, MUTED, height=dp(19))); card.add_widget(details); card.add_widget(badge(item.status))
        elif self.kind == "orders": return order_card(item, lambda _: None)
        else:
            if self.kind == "tasks":
                main = item.title
                sub = f"{item.priority} priority  |  Due: {item.due_date}  |  {item.assignee}"
            elif self.kind in ("quality", "dispatches"):
                main = item.number
                sub = f"{item.order}  |  {item.date}"
            else:
                main = item.name
                sub = f"{item.designation}  |  {item.department}"
            status = item.status
            stack = BoxLayout(orientation="vertical"); stack.add_widget(fit_label(f"[b]{main}[/b]", 11, INK, height=dp(23))); stack.add_widget(fit_label(sub, 9, MUTED, height=dp(19))); card.add_widget(stack); card.add_widget(badge(status))
        return card


class ProductionScreen(FactoryScreen):
    """Production dashboard with KPIs, trend charts, and quality split."""

    def __init__(self, app_ref, **kwargs):
        """Build the production overview with metrics and canvas visualizations."""

        super().__init__(app_ref, "Production", **kwargs)
        content = self.scroll()
        hero = Surface(orientation="vertical", size_hint_y=None, height=dp(200), padding=dp(15), spacing=dp(7), color=rgba(BLUE), radius=dp(12))
        hero.add_widget(fit_label("[b]Today's Production[/b]", 14, "#FFFFFF", height=dp(25)))
        inner = Surface(orientation="vertical", padding=dp(12), color=rgba("#FFFFFF"), radius=dp(9)); inner.add_widget(fit_label("Total Produced", 10, MUTED, height=dp(22))); inner.add_widget(fit_label("[b]1,250[/b] [size=10]Units per Shift[/size]", 25, INK, height=dp(45))); inner.add_widget(fit_label("↑ 12% vs yesterday", 10, GREEN, height=dp(22))); hero.add_widget(inner); content.add_widget(hero)
        stats = GridLayout(cols=3, size_hint_y=None, height=dp(82), spacing=dp(8))
        for name, count, shade in [("In Progress", "12", "#E9F1FF"), ("Completed", "8", "#E7F8EE"), ("Delayed", "2", "#FFE9E7")]:
            tile = Surface(orientation="vertical", padding=dp(9), color=rgba(shade), radius=dp(9)); tile.add_widget(fit_label(name, 9, MUTED, height=dp(25))); tile.add_widget(fit_label(f"[b]{count}[/b]", 20, INK, height=dp(33))); stats.add_widget(tile)
        content.add_widget(stats)

        trend = Surface(orientation="vertical", size_hint_y=None, height=dp(168), padding=dp(12), spacing=dp(6), color=rgba("#FFFFFF"), radius=dp(10))
        trend.add_widget(fit_label("[b]Shift Output Trend[/b]", 13, INK, height=dp(24)))
        trend.add_widget(LineChartWidget([940, 1080, 1025, 1170, 1250], size_hint_y=1))
        labels = BoxLayout(size_hint_y=None, height=dp(20))
        for label in ["Mon", "Tue", "Wed", "Thu", "Fri"]:
            labels.add_widget(Label(text=label, color=rgba(MUTED), font_size="9sp"))
        trend.add_widget(labels)
        content.add_widget(trend)

        centers = Surface(orientation="vertical", size_hint_y=None, height=dp(175), padding=dp(12), spacing=dp(8), color=rgba("#FFFFFF"), radius=dp(10))
        centers.add_widget(fit_label("[b]Work Center Output[/b]", 13, INK, height=dp(24)))
        centers.add_widget(BarChartWidget([650, 400, 200], [BLUE, GREEN, ORANGE], size_hint_y=1))
        legend = GridLayout(cols=3, size_hint_y=None, height=dp(22))
        for label, value, hue in [("A", "650", BLUE), ("B", "400", GREEN), ("C", "200", ORANGE)]:
            legend.add_widget(Label(text=f"[color={hue[1:]}]{label}[/color]  {value}", markup=True, color=rgba(MUTED), font_size="9sp"))
        centers.add_widget(legend)
        content.add_widget(centers)

        quality = Surface(orientation="horizontal", size_hint_y=None, height=dp(132), padding=dp(12), spacing=dp(10), color=rgba("#FFFFFF"), radius=dp(10))
        quality.add_widget(DonutChartWidget([190, 10, 18], [GREEN, RED, ORANGE], size_hint_x=.42))
        details = BoxLayout(orientation="vertical", spacing=dp(3))
        details.add_widget(fit_label("[b]Quality Split[/b]", 13, INK, height=dp(24)))
        for label, value, hue in [("Passed", "190", GREEN), ("Rejected", "10", RED), ("Rework", "18", ORANGE)]:
            details.add_widget(fit_label(f"[color={hue[1:]}]■[/color] {label}  [b]{value}[/b]", 10, MUTED, height=dp(22)))
        quality.add_widget(details)
        content.add_widget(quality)
        add = PrimaryButton("+   New Production Entry"); add.bind(on_release=lambda _: self.app_ref.go("production_entry")); content.add_widget(add)


class ProductionEntryScreen(FactoryScreen):
    """Form for recording a production shift against an order."""

    def __init__(self, app_ref, **kwargs):
        """Create editable fields for a local production-entry draft."""

        super().__init__(app_ref, "Production Entry", **kwargs)
        content = self.scroll()
        content.add_widget(fit_label("Record a production shift against an approved order.", 12, MUTED, height=dp(33)))
        self.fields = {}
        for label, value in [("Order Number", "ORD-000123"), ("Work Center", "Work Center A"), ("Machine", "MC-01"), ("Operator", "John Doe"), ("Shift", "Morning Shift"), ("Start Time", "10 May 2024   08:00 AM"), ("End Time", "10 May 2024   04:00 PM"), ("Produced Quantity", "200"), ("Rejected Quantity", "10"), ("Remarks", "Smooth production")]:
            content.add_widget(fit_label(label, 10, MUTED, height=dp(18)))
            field = TextInput(text=value, multiline=False, size_hint_y=None, height=dp(42), padding=(dp(10), dp(9)), background_normal="", background_active="", background_color=rgba("#FFFFFF"), foreground_color=rgba(INK))
            self.fields[label] = field; content.add_widget(field)
        self.notice = fit_label("", 11, GREEN, height=dp(23)); content.add_widget(self.notice)
        save = PrimaryButton("Save Production Entry"); save.bind(on_release=self.save); content.add_widget(save)

    def save(self, *_):
        """Validate quantities and show a local-save confirmation message."""

        try:
            if int(self.fields["Produced Quantity"].text) < 0 or int(self.fields["Rejected Quantity"].text) < 0:
                raise ValueError
            self.notice.text = "Production entry saved locally. Ready to sync."
        except ValueError:
            self.notice.color = rgba(RED); self.notice.text = "Quantities must be whole numbers of zero or more."


class InventoryScreen(FactoryScreen):
    """Inventory summary screen for stock levels and daily movement."""

    def __init__(self, app_ref, **kwargs):
        """Render stock cards, low-stock alert, and inventory totals."""

        super().__init__(app_ref, "Inventory", **kwargs)
        self.content = self.scroll()
        self.render()

    def render(self):
        self.content.clear_widgets()
        data = self.app_ref.inventory_store
        cards = GridLayout(cols=2, size_hint_y=None, height=dp(108), spacing=dp(10))
        for title, count, note, shade in [("Raw materials", data["raw_materials"], "Items in stock", "#EAF1FF"), ("Finished goods", data["finished_goods"], "Items ready for dispatch", "#E8F8EF")]:
            tile_cls = TapCard if title == "Raw Materials" else CardShell
            tile = tile_cls(orientation="vertical", padding=dp(12), spacing=dp(3), color=rgba(shade), radius=dp(12)); tile.add_widget(fit_label(title, 10, BLUE if title == "Raw materials" else GREEN, True, height=dp(24))); tile.add_widget(fit_label(f"[b]{count}[/b]", 24, INK, height=dp(38))); tile.add_widget(fit_label(note, 10, MUTED, height=dp(18)))
            if title == "Raw materials":
                tile.bind(on_release=lambda _: self.app_ref.go("raw_materials"))
            cards.add_widget(tile)
        self.content.add_widget(cards)
        quick = GridLayout(cols=2, size_hint_y=None, height=dp(88), spacing=dp(10))
        alert = CardShell(orientation="horizontal", padding=(dp(16), dp(12)), spacing=dp(10), color=rgba("#FFF0F0"), radius=dp(12))
        alert_left = BoxLayout(orientation="vertical", size_hint_x=.65, spacing=dp(2))
        alert_left.add_widget(fit_label("[b]Low stock alerts[/b]", 12, RED, height=dp(24)))
        alert_left.add_widget(fit_label("Items need attention", 10, MUTED, height=dp(20)))
        alert_right = fit_label(f"[b]{data['low_stock_alerts']} Items[/b]", 18, RED, height=dp(44))
        alert_right.size_hint_x = .35
        alert_right.halign = "right"
        alert.add_widget(alert_left)
        alert.add_widget(alert_right)
        quick.add_widget(alert)
        details = TapCard(orientation="vertical", padding=dp(14), spacing=dp(4), color=rgba("#FFFFFF"), radius=dp(12))
        details.add_widget(fit_label("[b]Stock details[/b]", 12, BLUE, height=dp(24)))
        details.add_widget(fit_label("Open material ledger", 10, MUTED, height=dp(20)))
        details.add_widget(fit_label("View →", 12, BLUE, True, height=dp(24)))
        details.bind(on_release=lambda _: self.app_ref.go("raw_materials"))
        quick.add_widget(details)
        self.content.add_widget(quick)
        if self.app_ref.can_write():
            self._inventory_form(data)
        self.content.add_widget(fit_label("[b]Stock Summary[/b]", 15, INK, height=dp(35)))
        for key, val, hue in [("Total Items", data["total_items"], INK), ("Total Stock Value", data["total_value"], INK), ("Stock In (Today)", f"+{data['stock_in_today']} Items", GREEN), ("Stock Out (Today)", f"-{data['stock_out_today']} Items", RED)]:
            row = CardShell(orientation="horizontal", size_hint_y=None, height=dp(50), padding=(dp(14), 0), color=rgba("#FFFFFF"), radius=dp(10)); row.add_widget(fit_label(key, 11, MUTED)); row.add_widget(fit_label(str(val), 12, hue, True)); self.content.add_widget(row)

    def _inventory_form(self, data):
        panel = CardShell(orientation="vertical", size_hint_y=None, height=dp(520), padding=(dp(16), dp(14)), spacing=dp(12), color=rgba("#FFFFFF"), radius=dp(12))
        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(50), spacing=dp(2))
        header.add_widget(fit_label("[b]Inventory update[/b]", 14, INK, height=dp(24)))
        header.add_widget(fit_label("Adjust stock counts and daily movement.", 12, MUTED, height=dp(22)))
        panel.add_widget(header)
        self.fields = {}
        grid = GridLayout(cols=2, size_hint_y=None, height=dp(312), spacing=(dp(10), dp(10)))
        for key, label, input_filter in [
            ("raw_materials", "Raw materials", "int"),
            ("finished_goods", "Finished goods", "int"),
            ("low_stock_alerts", "Low stock alerts", "int"),
            ("total_items", "Total items", "int"),
            ("total_value", "Total value", None),
            ("stock_in_today", "Stock in today", "int"),
            ("stock_out_today", "Stock out today", "int"),
        ]:
            wrap, field = form_field(label, value=str(data[key]), input_filter=input_filter)
            self.fields[key] = field
            grid.add_widget(wrap)
        grid.add_widget(Label())
        panel.add_widget(grid)
        self.notice = fit_label("", 11, GREEN, height=dp(14))
        panel.add_widget(self.notice)
        save = PrimaryButton("Update Inventory", size_hint_x=None, width=dp(220), pos_hint={"center_x": .5})
        save.bind(on_release=self.save_inventory)
        panel.add_widget(save)
        self.content.add_widget(panel)

    def save_inventory(self, *_):
        try:
            for key, field in self.fields.items():
                value = field.text.strip()
                if not value:
                    continue
                self.app_ref.inventory_store[key] = int(value) if key != "total_value" else value
            self.notice.color = rgba(GREEN)
            self.notice.text = "Inventory updated successfully."
            Clock.schedule_once(lambda _: self.render(), .4)
        except ValueError:
            self.notice.color = rgba(RED)
            self.notice.text = "Inventory values must be valid numbers."


class RawMaterialsScreen(FactoryScreen):
    """Raw materials drill-down details page."""

    def __init__(self, app_ref, **kwargs):
        super().__init__(app_ref, "Stock Details", **kwargs)
        content = self.scroll()
        tools = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        search = FieldShell(color=rgba("#FFFFFF"), radius=dp(10), padding=(dp(10), 0))
        search.add_widget(TextInput(hint_text="Search materials...", multiline=False, padding=(0, dp(12)), background_normal="", background_active="", background_color=(0, 0, 0, 0), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"), font_size="12sp"))
        tools.add_widget(search)
        filter_btn = CardShell(size_hint=(None, 1), width=dp(44), color=rgba("#FFFFFF"), radius=dp(10))
        self.filter_button = FilterButton(size_hint=(None, None), size=(dp(34), dp(34)), pos_hint={"center_x": .5, "center_y": .5})
        self.filter_button.bind(on_release=self.toggle_filters)
        filter_btn.add_widget(self.filter_button)
        tools.add_widget(filter_btn)
        content.add_widget(tools)

        details = CardShell(orientation="vertical", size_hint_y=None, height=dp(230), padding=dp(16), spacing=dp(10), color=rgba("#FFFFFF"), radius=dp(14))
        details.add_widget(fit_label("[b]MS Pipe 50[/b]", 14, INK, height=dp(24)))
        details.add_widget(fit_label("Raw Material", 10, MUTED, height=dp(18)))
        for label, value in [("Current Stock", "100 Kg"), ("Reorder Level", "50 Kg"), ("Unit", "Kg"), ("Last Updated", "10 May 2024 09:30 AM")]:
            row = BoxLayout(size_hint_y=None, height=dp(30))
            row.add_widget(fit_label(label, 10, MUTED))
            value_label = fit_label(value, 10, INK, True)
            value_label.halign = "right"
            row.add_widget(value_label)
            details.add_widget(row)
        content.add_widget(details)

        self.filter_note = fit_label("", 10, ORANGE, height=dp(0))
        content.add_widget(self.filter_note)
        content.add_widget(fit_label("[b][color=0B5ED7]Transaction History[/color][/b]", 12, BLUE, height=dp(34)))
        self.actions = GridLayout(cols=3, size_hint_y=None, height=dp(150), spacing=dp(10))
        for icon, color, title, qty, note in [
            ([[(12, 5), (12, 16)], [(7, 10), (12, 5), (17, 10)], [(6, 19), (18, 19)]], GREEN, "Stock In", "+25 Kg", "PO-204"),
            ([[(12, 5), (12, 16)], [(7, 12), (12, 17), (17, 12)], [(6, 19), (18, 19)]], ORANGE, "Stock Out", "-12 Kg", "ORD-123"),
            ([[(7, 8), (10, 5), (15, 5), (18, 8)], [(18, 8), (18, 5)], [(18, 8), (15, 8)], [(17, 16), (14, 19), (9, 19), (6, 16)], [(6, 16), (6, 19)], [(6, 16), (9, 16)]], "#7C3AED", "Adjust Stock", "+5 Kg", "Audit"),
        ]:
            tile = CardShell(orientation="vertical", padding=dp(10), spacing=dp(4), color=rgba("#FFFFFF"), radius=dp(14))
            tile.add_widget(Label(size_hint_y=.25))
            tile.add_widget(LineIcon(icon, rgba(color), size_hint=(None, None), size=(dp(38), dp(32)), pos_hint={"center_x": .5}))
            title_label = Label(text=title, color=rgba(INK), font_size="10sp", bold=True, size_hint_y=None, height=dp(20), halign="center", valign="middle")
            qty_label = Label(text=qty, color=rgba(color), font_size="11sp", bold=True, size_hint_y=None, height=dp(20), halign="center", valign="middle")
            note_label = Label(text=note, color=rgba(MUTED), font_size="8sp", size_hint_y=None, height=dp(18), halign="center", valign="middle")
            for label in (title_label, qty_label, note_label):
                label.bind(size=lambda inst, _: setattr(inst, "text_size", inst.size))
                tile.add_widget(label)
            tile.add_widget(Label(size_hint_y=.1))
            self.actions.add_widget(tile)
        content.add_widget(self.actions)

    def toggle_filters(self, *_):
        """Toggle a simple material filter state for the stock detail page."""

        active = not bool(self.filter_button.active)
        self.filter_button.active = 1 if active else 0
        self.filter_note.height = dp(22) if active else 0
        self.filter_note.text = "Showing raw material transactions only." if active else ""
        self.actions.opacity = .45 if active else 1


class ReportsScreen(FactoryScreen):
    """Report launcher that links to operational detail screens."""

    def __init__(self, app_ref, **kwargs):
        """Create report shortcut tiles that reuse existing detail screens."""

        super().__init__(app_ref, "Reports", **kwargs)
        content = self.scroll(); content.add_widget(fit_label("[b]Business intelligence[/b]\nChoose a report to view insights and export data.", 14, INK, height=dp(58)))
        reports = GridLayout(cols=2, size_hint_y=None, height=dp(360), spacing=dp(10))
        icons = {
            "orders": ([[ (7, 4), (17, 4), (17, 20), (7, 20), (7, 4) ], [(10, 8), (14, 8)], [(10, 12), (14, 12)], [(10, 16), (14, 16)]], ORANGE),
            "production": ([[ (12, 5), (12, 8)], [(12, 16), (12, 19)], [(5, 12), (8, 12)], [(16, 12), (19, 12)], [(8, 12), (10, 8), (14, 8), (16, 12), (14, 16), (10, 16), (8, 12)]], GREEN),
            "inventory": ([[ (4, 7), (12, 3), (20, 7), (12, 11), (4, 7)], [(4, 7), (4, 17), (12, 21), (20, 17), (20, 7)], [(12, 11), (12, 21)]], BLUE),
            "employees": ([[ (12, 12), (8, 12), (8, 8), (12, 6), (16, 8), (16, 12), (12, 12)], [(5, 21), (7, 16), (12, 14), (17, 16), (19, 21)], [(18, 8), (22, 8)], [(20, 6), (20, 10)]], "#7C3AED"),
            "quality": ([[ (12, 3), (19, 6), (19, 11), (17, 17), (12, 21), (7, 17), (5, 11), (5, 6), (12, 3)], [(9, 12), (11, 14), (15, 9)]], GREEN),
            "dispatches": ([[ (3, 7), (14, 7), (14, 17), (3, 17), (3, 7)], [(14, 11), (18, 11), (21, 14), (21, 17), (14, 17)], [(7, 20), (7, 17)], [(18, 20), (18, 17)]], "#0EA5E9"),
            "profile": ([[ (12, 12), (8, 12), (8, 8), (12, 6), (16, 8), (16, 12), (12, 12)], [(5, 21), (7, 16), (12, 14), (17, 16), (19, 21)]], BLUE),
        }
        for title, dest in [("Sales Reports", "orders"), ("Production Reports", "production"), ("Inventory Reports", "inventory"), ("Employee Reports", "employees"), ("Quality Reports", "quality"), ("Dispatch Reports", "dispatches"), ("My Profile", "profile")]:
            if not app_ref.allowed(dest):
                continue
            icon, color = icons[dest]
            tile = TapSurface(orientation="vertical", padding=dp(10), spacing=dp(2), color=rgba("#FFFFFF"), radius=dp(12))
            tile.add_widget(Label(size_hint_y=.35))
            tile.add_widget(LineIcon(icon, rgba(color), size_hint=(None, None), size=(dp(44), dp(36)), pos_hint={"center_x": .5}))
            tile.add_widget(Label(text=title, font_size="11sp", color=rgba(INK), size_hint_y=None, height=dp(24), halign="center", valign="middle"))
            tile.add_widget(Label(size_hint_y=.25))
            tile.bind(on_release=lambda _, d=dest: app_ref.go(d)); reports.add_widget(tile)
        content.add_widget(reports)


class ProfileScreen(FactoryScreen):
    """Static profile/settings screen for the current demo user."""

    def __init__(self, app_ref, **kwargs):
        """Render profile details, settings rows, and logout action."""

        super().__init__(app_ref, "Profile", **kwargs)
        self.content = self.scroll()
        self.render()

    def on_pre_enter(self, *_):
        self.render()

    def render(self):
        self.content.clear_widgets()
        user = self.app_ref.auth.current_user or {"name": "John Doe", "title": "Production Manager", "email": "manager@factoryflow.com", "role": "employee"}
        initials = "".join(part[0] for part in str(user["name"]).split())[:2].upper()
        avatar = Surface(size_hint_y=None, height=dp(112), color=rgba("#EAF1FF"), radius=dp(12))
        avatar.add_widget(Label(text=initials, font_size="30sp", color=rgba(BLUE), bold=True)); self.content.add_widget(avatar)
        self.content.add_widget(Label(text=f"[b]{user['name']}[/b]\n[size=11]{user.get('title', user.get('role', ''))}[/size]", markup=True, color=rgba(INK), font_size="18sp", size_hint_y=None, height=dp(58)))
        for label, value in [("Email", user.get("email", "")), ("Role", user.get("role", "")), ("Language", "English"), ("Workspace", "FactoryFlow Demo"), ("Version", "1.0.0")]:
            row = Surface(orientation="horizontal", size_hint_y=None, height=dp(51), padding=(dp(12), 0), color=rgba("#FFFFFF"), radius=dp(8)); row.add_widget(fit_label(label, 12, INK)); row.add_widget(fit_label(str(value), 11, MUTED)); self.content.add_widget(row)
        logout = Button(text="Logout", color=rgba(RED), background_normal="", size_hint_y=None, height=dp(44)); logout.bind(on_release=lambda _: self.app_ref.go("login")); self.content.add_widget(logout)
