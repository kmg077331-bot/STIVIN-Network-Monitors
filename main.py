from datetime import datetime
from threading import Thread
from urllib.parse import urlparse

import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

# Safe connectivity probe: it checks whether the network redirects to a
# captive portal. It does not submit credentials or attempt authentication.
PROBE_URL = "http://connectivitycheck.gstatic.com/generate_204"

BG = (0.035, 0.047, 0.075, 1)
PANEL = (0.075, 0.095, 0.14, 1)
PANEL_2 = (0.09, 0.12, 0.18, 1)
BLUE = (0.18, 0.48, 0.98, 1)
WHITE = (0.92, 0.95, 1, 1)
MUTED = (0.57, 0.64, 0.76, 1)
GREEN = (0.22, 0.82, 0.55, 1)
AMBER = (1.0, 0.68, 0.24, 1)
RED = (1.0, 0.34, 0.38, 1)


def make_label(text, size=14, color=WHITE, bold=False, height=None):
    label = Label(
        text=text,
        color=color,
        font_size=dp(size),
        bold=bold,
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=dp(height or 28),
        text_size=(None, None),
    )
    label.bind(size=lambda inst, value: setattr(inst, "text_size", (value[0], None)))
    return label


class InfoCard(BoxLayout):
    def __init__(self, title, value="—", **kwargs):
        super().__init__(
            orientation="vertical",
            padding=[dp(14), dp(10)],
            spacing=dp(5),
            size_hint_y=None,
            height=dp(82),
            **kwargs
        )
        from kivy.graphics import Color, RoundedRectangle
        with self.canvas.before:
            Color(*PANEL_2)
            self.bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(13)])
        self.bind(pos=self._sync, size=self._sync)
        self.add_widget(make_label(title.upper(), 10, MUTED, True, 18))
        self.value_label = make_label(value, 15, WHITE, True, 30)
        self.add_widget(self.value_label)

    def _sync(self, *_):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size


class StivinApp(App):
    def build(self):
        Window.clearcolor = BG
        self.title = "STIVIN Network Monitor"
        self.logs = []
        self.portal_url = "Not detected"
        self.status_text = "Waiting for check"
        self.last_checked = "Never"
        self.connected = False

        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(76), spacing=dp(2))
        header.add_widget(make_label("[b]STIVIN[/b]  /  NETWORK MONITOR", 20, WHITE, True, 34))
        header.add_widget(make_label("CAPTIVE PORTAL • SESSION INFO • ACTIVITY", 10, MUTED, True, 22))
        root.add_widget(header)

        scroll = ScrollView(do_scroll_x=False)
        content = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))

        # Captive Portal Status
        content.add_widget(make_label("01  CAPTIVE PORTAL STATUS", 13, BLUE, True, 26))
        self.status_card = InfoCard("Current status", "Not checked")
        content.add_widget(self.status_card)

        status_row = GridLayout(cols=2, spacing=dp(9), size_hint_y=None, height=dp(82))
        self.internet_card = InfoCard("Internet access", "Unknown")
        self.portal_card = InfoCard("Portal detected", "Unknown")
        status_row.add_widget(self.internet_card)
        status_row.add_widget(self.portal_card)
        content.add_widget(status_row)

        self.refresh_btn = Button(
            text="CHECK CONNECTION",
            size_hint_y=None,
            height=dp(48),
            background_normal="",
            background_color=BLUE,
            color=WHITE,
            bold=True,
            font_size=dp(13),
        )
        self.refresh_btn.bind(on_release=self.refresh_status)
        content.add_widget(self.refresh_btn)

        # Session Information
        content.add_widget(make_label("02  SESSION INFORMATION", 13, BLUE, True, 26))
        session_grid = GridLayout(cols=2, spacing=dp(9), size_hint_y=None, height=dp(164))
        self.portal_host_card = InfoCard("Portal host", "—")
        self.checked_card = InfoCard("Last checked", "Never")
        self.connection_card = InfoCard("Connection", "Unknown")
        self.session_state_card = InfoCard("Session state", "Unknown")
        for card in (self.portal_host_card, self.checked_card, self.connection_card, self.session_state_card):
            session_grid.add_widget(card)
        content.add_widget(session_grid)
        content.add_widget(make_label(
            "Privacy: this screen never displays or stores session tokens, passwords, or voucher codes.",
            10, MUTED, False, 38
        ))

        # Activity Logs
        content.add_widget(make_label("03  ACTIVITY LOGS", 13, BLUE, True, 26))
        log_panel = BoxLayout(
            orientation="vertical", padding=dp(10), spacing=dp(5),
            size_hint_y=None, height=dp(210)
        )
        from kivy.graphics import Color, RoundedRectangle
        with log_panel.canvas.before:
            Color(*PANEL)
            log_panel.bg_rect = RoundedRectangle(pos=log_panel.pos, size=log_panel.size, radius=[dp(13)])
        log_panel.bind(pos=lambda inst, val: setattr(inst.bg_rect, "pos", val))
        log_panel.bind(size=lambda inst, val: setattr(inst.bg_rect, "size", val))
        self.log_label = Label(
            text="No activity yet.\nTap CHECK CONNECTION to begin.",
            color=MUTED, font_size=dp(11), halign="left", valign="top",
            text_size=(None, None)
        )
        self.log_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        log_panel.add_widget(self.log_label)
        content.add_widget(log_panel)

        clear_btn = Button(
            text="CLEAR LOGS",
            size_hint_y=None, height=dp(40),
            background_normal="", background_color=PANEL_2,
            color=WHITE, font_size=dp(11), bold=True
        )
        clear_btn.bind(on_release=self.clear_logs)
        content.add_widget(clear_btn)
        content.add_widget(Widget(size_hint_y=None, height=dp(8)))

        scroll.add_widget(content)
        root.add_widget(scroll)
        self.add_log("App opened. Ready to check network.")
        return root

    def add_log(self, message):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{stamp}] {message}")
        self.logs = self.logs[-40:]
        if hasattr(self, "log_label"):
            self.log_label.text = "\n".join(self.logs[-12:])

    def clear_logs(self, *_):
        self.logs = []
        self.log_label.text = "Logs cleared."
        self.add_log("Activity log cleared by user.")

    def refresh_status(self, *_):
        self.refresh_btn.disabled = True
        self.refresh_btn.text = "CHECKING..."
        self.status_card.value_label.text = "Checking network…"
        self.add_log("Connectivity check started.")
        Thread(target=self._probe_network, daemon=True).start()

    def _probe_network(self):
        result = {
            "kind": "error",
            "portal_url": "",
            "internet": "Unavailable",
            "message": ""
        }
        try:
            response = requests.get(
                PROBE_URL,
                timeout=7,
                allow_redirects=False,
                headers={"Cache-Control": "no-cache", "Pragma": "no-cache"},
            )
            code = response.status_code
            location = response.headers.get("Location", "")
            if code == 204:
                result.update(kind="online", internet="Available", message="Internet access is available.")
            elif 300 <= code < 400 and location:
                result.update(
                    kind="portal",
                    portal_url=location,
                    internet="Restricted",
                    message="A captive portal redirect was detected."
                )
            elif code in (200, 401, 403):
                result.update(
                    kind="possible_portal",
                    portal_url=response.url,
                    internet="Restricted",
                    message=f"Network returned HTTP {code}; sign-in may be required."
                )
            else:
                result.update(
                    kind="limited",
                    internet="Unconfirmed",
                    message=f"Network returned HTTP {code}."
                )
        except requests.RequestException as exc:
            result.update(kind="error", message=f"Check failed: {exc.__class__.__name__}")
        Clock.schedule_once(lambda dt: self._show_result(result), 0)

    def _show_result(self, result):
        self.refresh_btn.disabled = False
        self.refresh_btn.text = "CHECK CONNECTION"
        self.last_checked = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.checked_card.value_label.text = self.last_checked

        kind = result["kind"]
        if kind == "online":
            self.connected = True
            self.status_card.value_label.text = "INTERNET AVAILABLE"
            self.status_card.value_label.color = GREEN
            self.portal_card.value_label.text = "No"
            self.connection_card.value_label.text = "Online"
            self.session_state_card.value_label.text = "No sign-in needed"
            self.portal_url = "Not detected"
            self.portal_host_card.value_label.text = "—"
        elif kind in ("portal", "possible_portal"):
            self.connected = False
            self.status_card.value_label.text = "SIGN-IN MAY BE REQUIRED"
            self.status_card.value_label.color = AMBER
            self.portal_card.value_label.text = "Yes / Possible"
            self.connection_card.value_label.text = "Restricted"
            self.session_state_card.value_label.text = "Portal detected"
            self.portal_url = result["portal_url"] or "Portal URL unavailable"
            host = urlparse(self.portal_url).netloc or self.portal_url
            self.portal_host_card.value_label.text = host[:34]
        else:
            self.connected = False
            self.status_card.value_label.text = "STATUS UNCONFIRMED"
            self.status_card.value_label.color = RED
            self.portal_card.value_label.text = "Unknown"
            self.connection_card.value_label.text = "Unconfirmed"
            self.session_state_card.value_label.text = "Unknown"
            self.portal_host_card.value_label.text = "—"

        self.internet_card.value_label.text = result["internet"]
        self.add_log(result["message"])
        if result["portal_url"]:
            self.add_log("Portal redirect address detected (credentials not accessed).")


if __name__ == "__main__":
    StivinApp().run()
