"""Kivy mobile application for the FactoryFlow manufacturing demo.

This module keeps the UI self-contained: reusable widgets live near the screens
that use them, while data and authentication stay behind service classes.
"""

from __future__ import annotations

import os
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
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform

from factoryflow.services.auth import AuthService
from factoryflow.services.repository import DemoRepository

BLUE = "#0757C9"
INK = "#152238"
MUTED = "#697386"
CANVAS = "#F6F8FC"
LINE = "#E7EBF2"
GREEN = "#08A64A"
ORANGE = "#F47A21"
RED = "#E54343"
SPLASH_LOGO_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "factoryflow-splash-logo.png")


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


class TapSurface(ButtonBehavior, Surface):
    """Clickable version of Surface used for cards and shortcut tiles."""

    pass


class PrimaryButton(Button):
    """Consistent blue call-to-action button used in forms."""

    def __init__(self, text: str, **kwargs):
        """Create a fixed-height primary button with FactoryFlow styling."""

        super().__init__(text=text, size_hint_y=None, height=dp(48), background_normal="", background_down="", background_color=rgba(BLUE), color=(1, 1, 1, 1), font_size="14sp", **kwargs)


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
        header.add_widget(Button(text="...", font_size="16sp", color=rgba(INK), background_normal="", size_hint_x=None, width=dp(42)))
        return header

    def _bottom_nav(self):
        """Build the persistent bottom navigation used by all app screens."""

        row = Surface(orientation="horizontal", size_hint_y=None, height=dp(58), padding=(0, dp(3)), color=rgba("#FFFFFF"), radius=dp(8))
        for icon, label, screen in [("H", "Home", "dashboard"), ("O", "Orders", "orders"), ("P", "Production", "production"), ("M", "More", "reports")]:
            button = Button(text=f"{icon}\n{label}", markup=True, font_size="10sp", color=rgba(BLUE if self.name == screen else MUTED), background_normal="")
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
        self.email = self._field("Email", "Enter your email")
        self.password = self._field("Password", "Enter your password", password=True)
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
        socials = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(24), padding=(dp(42), 0))
        socials.add_widget(Button(text="Android", color=rgba("#1A8F45"), background_normal="", background_down="", background_color=rgba("#FFFFFF"), font_size="12sp"))
        socials.add_widget(Button(text="iOS", color=rgba(INK), background_normal="", background_down="", background_color=rgba("#FFFFFF"), font_size="13sp", bold=True))
        layout.add_widget(socials)
        layout.add_widget(Label(text="Don't have an account? [color=0757C9]Sign Up[/color]", markup=True, color=rgba(MUTED), font_size="11sp", size_hint_y=None, height=dp(25)))
        self.add_widget(layout)

    def _field(self, label, hint, password=False):
        """Create a labeled text input matching the mobile form style."""

        wrap = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(75), spacing=dp(3))
        wrap.add_widget(fit_label(label, 11, INK, height=dp(19)))
        field = TextInput(hint_text=hint, password=password, multiline=False, font_size="12sp", padding=(dp(12), dp(11)), background_normal="", background_active="", background_color=rgba("#F8FAFD"), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"))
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

        self.manager.transition.direction = "left" if name != "dashboard" else "right"
        self.manager.current = name


class DashboardScreen(FactoryScreen):
    """Home screen showing KPIs, quick actions, and recent orders."""

    def __init__(self, app_ref, **kwargs):
        """Populate dashboard cards from deterministic demo metrics and orders."""

        super().__init__(app_ref, "Dashboard", **kwargs)
        content = self.scroll()
        hero = Surface(orientation="vertical", size_hint_y=None, height=dp(190), padding=dp(14), spacing=dp(10), color=rgba(BLUE), radius=dp(12))
        hero.add_widget(fit_label("[b]Today's Overview[/b]", 14, "#FFFFFF", height=dp(25)))
        grid = GridLayout(cols=2, size_hint_y=None, height=dp(125), spacing=dp(8))
        for title, value, tone in [("Active Orders", "18", "#E9F1FF"), ("In Production", "12", "#E9F1FF"), ("Completed", "25", "#E9F8EE"), ("Delayed", "5", "#FFE9E7")]:
            tile = Surface(orientation="vertical", padding=dp(10), color=rgba(tone), radius=dp(8))
            tile.add_widget(fit_label(title, 9, MUTED, height=dp(23)))
            tile.add_widget(fit_label(f"[b]{value}[/b]", 21, RED if title == "Delayed" else "#0B4A9A", height=dp(38)))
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
        for order in app_ref.repo.orders()[:3]:
            content.add_widget(order_card(order, lambda _: app_ref.go("orders")))


def order_card(order, action):
    """Build the compact order summary card reused by dashboard and order lists."""

    row = TapSurface(orientation="horizontal", size_hint_y=None, height=dp(70), padding=(dp(12), dp(8)), color=rgba("#FFFFFF"), radius=dp(10))
    left = BoxLayout(orientation="vertical")
    left.add_widget(fit_label(f"[b]{order.number}[/b]", 11, INK, height=dp(22)))
    left.add_widget(fit_label(order.client, 10, MUTED, height=dp(18)))
    row.add_widget(left)
    right = BoxLayout(orientation="vertical", size_hint_x=.55)
    right.add_widget(fit_label(f"{order.quantity} Units", 10, INK, height=dp(25)))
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
        search = TextInput(hint_text=f"Search {title.lower()}…", multiline=False, size_hint_y=None, height=dp(42), padding=(dp(12), dp(10)), background_normal="", background_active="", background_color=rgba("#FFFFFF"), foreground_color=rgba(INK), hint_text_color=rgba("#A2AAB8"))
        search.bind(text=self.filter_items); content.add_widget(search)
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
        data = getattr(self.app_ref.repo, {"clients": "clients", "orders": "orders", "employees": "employees", "tasks": "tasks", "quality": "quality_checks", "dispatches": "dispatches"}[self.kind])()
        for item in data:
            haystack = " ".join(str(v) for v in item.__dict__.values()).lower()
            if query in haystack:
                self.results.add_widget(self._card(item))

    def _card(self, item):
        """Render one repository record as a tappable list card."""

        card = TapSurface(orientation="horizontal", size_hint_y=None, height=dp(75), padding=(dp(12), dp(9)), color=rgba("#FFFFFF"), radius=dp(10))
        if self.kind == "clients":
            initial = Surface(size_hint=(None, None), size=(dp(38), dp(38)), color=rgba("#EAF1FF"), radius=dp(19)); initial.add_widget(Label(text=item.name[:2].upper(), color=rgba(BLUE), font_size="11sp", bold=True)); card.add_widget(initial)
            details = BoxLayout(orientation="vertical", padding=(dp(10), 0)); details.add_widget(fit_label(f"[b]{item.name}[/b]", 11, INK, height=dp(22))); details.add_widget(fit_label(f"{item.contact}  •  {item.phone}", 9, MUTED, height=dp(19))); card.add_widget(details); card.add_widget(badge(item.status))
        elif self.kind == "orders": return order_card(item, lambda _: None)
        else:
            main = item.title if self.kind == "tasks" else (item.number if self.kind in ("quality", "dispatches") else item.name)
            sub = (f"Due: {item.due_date}  •  {item.assignee}" if self.kind == "tasks" else (f"{item.order}  •  {item.date}" if self.kind in ("quality", "dispatches") else f"{item.designation}  •  {item.department}"))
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
        content = self.scroll(); cards = GridLayout(cols=2, size_hint_y=None, height=dp(95), spacing=dp(8))
        for title, count, shade in [("Raw Materials", "120", "#EAF1FF"), ("Finished Goods", "80", "#E8F8EF")]:
            tile = Surface(orientation="vertical", padding=dp(12), color=rgba(shade), radius=dp(10)); tile.add_widget(fit_label(title, 10, BLUE if title == "Raw Materials" else GREEN, height=dp(24))); tile.add_widget(fit_label(f"[b]{count}[/b]", 23, INK, height=dp(36))); tile.add_widget(fit_label("Items", 10, MUTED, height=dp(18))); cards.add_widget(tile)
        content.add_widget(cards)
        alert = Surface(orientation="vertical", size_hint_y=None, height=dp(78), padding=dp(12), color=rgba("#FFF0F0"), radius=dp(10)); alert.add_widget(fit_label("Low Stock Alerts", 11, RED, True, dp(25))); alert.add_widget(fit_label("[b]5[/b] Items", 18, RED, height=dp(30))); content.add_widget(alert)
        content.add_widget(fit_label("[b]Stock Summary[/b]", 14, INK, height=dp(35)))
        for key, val, hue in [("Total Items", "200", INK), ("Total Stock Value", "₹25,40,000", INK), ("Stock In (Today)", "+120 Items", GREEN), ("Stock Out (Today)", "-80 Items", RED)]:
            row = Surface(orientation="horizontal", size_hint_y=None, height=dp(48), padding=(dp(12), 0), color=rgba("#FFFFFF"), radius=dp(8)); row.add_widget(fit_label(key, 11, MUTED)); row.add_widget(fit_label(val, 11, hue, True)); content.add_widget(row)


class ReportsScreen(FactoryScreen):
    """Report launcher that links to operational detail screens."""

    def __init__(self, app_ref, **kwargs):
        """Create report shortcut tiles that reuse existing detail screens."""

        super().__init__(app_ref, "Reports", **kwargs)
        content = self.scroll(); content.add_widget(fit_label("[b]Business intelligence[/b]\nChoose a report to view insights and export data.", 14, INK, height=dp(58)))
        reports = GridLayout(cols=2, size_hint_y=None, height=dp(360), spacing=dp(10))
        for icon, title, dest in [("S", "Sales Reports", "orders"), ("P", "Production Reports", "production"), ("I", "Inventory Reports", "inventory"), ("E", "Employee Reports", "employees"), ("Q", "Quality Reports", "quality"), ("D", "Dispatch Reports", "dispatches"), ("U", "My Profile", "profile")]:
            tile = TapSurface(orientation="vertical", padding=dp(15), color=rgba("#FFFFFF"), radius=dp(12)); tile.add_widget(Label(text=icon, font_size="28sp", color=rgba(BLUE))); tile.add_widget(Label(text=title, font_size="11sp", color=rgba(INK))); tile.bind(on_release=lambda _, d=dest: app_ref.go(d)); reports.add_widget(tile)
        content.add_widget(reports)


class ProfileScreen(FactoryScreen):
    """Static profile/settings screen for the current demo user."""

    def __init__(self, app_ref, **kwargs):
        """Render profile details, settings rows, and logout action."""

        super().__init__(app_ref, "Profile", **kwargs)
        content = self.scroll()
        avatar = Surface(size_hint_y=None, height=dp(112), color=rgba("#EAF1FF"), radius=dp(12))
        avatar.add_widget(Label(text="JD", font_size="30sp", color=rgba(BLUE), bold=True)); content.add_widget(avatar)
        content.add_widget(Label(text="[b]John Doe[/b]\n[size=11]Production Manager[/size]", markup=True, color=rgba(INK), font_size="18sp", size_hint_y=None, height=dp(58)))
        for label, value in [("Personal information", ""), ("Change password", ""), ("App settings", ""), ("Language", "English"), ("Help & support", ""), ("Version", "1.0.0")]:
            row = Surface(orientation="horizontal", size_hint_y=None, height=dp(51), padding=(dp(12), 0), color=rgba("#FFFFFF"), radius=dp(8)); row.add_widget(fit_label(label, 12, INK)); row.add_widget(fit_label(value + ("  ›" if label != "Version" else ""), 11, MUTED)); content.add_widget(row)
        logout = Button(text="Logout", color=rgba(RED), background_normal="", size_hint_y=None, height=dp(44)); logout.bind(on_release=lambda _: app_ref.go("login")); content.add_widget(logout)
