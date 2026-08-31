from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
from kivy.uix.image import Image
from kivy.graphics import Color, Rectangle
from datetime import datetime
import os, json
from kivy.metrics import dp, sp


class Row(BoxLayout):
    """Row with background color for striping."""
    def __init__(self, bg=(1,1,1,1), **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*bg)
            self.rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size


class MilkTracker(BoxLayout):
    def __init__(self, app, **kwargs):
        super().__init__(orientation="vertical", spacing=5, padding=5, **kwargs)
        self.app = app

        # Devloper Name
        self.label = Label(
            text="Gs Sidhu",
            font_size='24sp',       # Change text size
            size_hint=(1, None),    # Width flexible, height fixed
            height=50               # Set fixed height
        )
        self.add_widget(self.label)

        # Current date/month
        self.today = datetime.now().strftime("%d-%m-%Y")
        self.current_month = datetime.now().strftime("%b-%Y")

        self.date_label = Label(text=f"Date: {self.today}", font_size=sp(18), bold=True,
                                size_hint_y=None, height=dp(30))
        self.add_widget(self.date_label)

        # Input + Save
        self.input_layout = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(40), spacing=5)
        self.input_field = TextInput(hint_text="Enter milk consumed", input_filter="float",font_size=sp(16), padding=[dp(10), dp(8), dp(10), dp(8)], multiline=False, halign="center")
        self.save_btn = Button(text="Save", size_hint_x=0.3, background_color=(0, 0.6, 0.8, 1))
        self.save_btn.bind(on_press=self.save_value)
        self.input_layout.add_widget(self.input_field)
        self.input_layout.add_widget(self.save_btn)
        self.add_widget(self.input_layout)

        # Edit today's button
        self.edit_btn = Button(text="Edit Today's Value", size_hint_y=None, height=dp(40),
                               background_color=(0.8, 0.5, 0, 1))
        self.edit_btn.bind(on_press=self.edit_value)
        self.edit_btn.opacity = 0
        self.edit_btn.disabled = True
        self.add_widget(self.edit_btn)

        # History label
        self.history_label = Label(text=f"{self.current_month} History:", font_size=sp(16), bold=True,
                                   size_hint_y=None, height=dp(30))
        self.add_widget(self.history_label)

        # Scrollable daily history (larger)
        self.history_box = BoxLayout(orientation="vertical", spacing=3, size_hint_y=None)
        self.history_box.bind(minimum_height=self.history_box.setter('height'))
        scroll = ScrollView(size_hint=(1, 0.45))
        scroll.add_widget(self.history_box)
        self.add_widget(scroll)

        # Monthly total (compact)
        self.total_label = Label(text="Total this month: 0.0 litres",
                                 font_size=sp(16), size_hint_y=None, height=dp(30),
                                 color=(0.2,0.5,0.2,1))
        self.add_widget(self.total_label)

        # Past months totals
        self.monthly_totals_label = Label(text="Past Months Totals:", font_size=sp(16), bold=True,
                                          size_hint_y=None, height=dp(30))
        self.add_widget(self.monthly_totals_label)

        self.monthly_box = BoxLayout(orientation="vertical", spacing=3, size_hint_y=None)
        self.monthly_box.bind(minimum_height=self.monthly_box.setter('height'))
        scroll2 = ScrollView(size_hint=(1, 0.45))
        scroll2.add_widget(self.monthly_box)
        self.add_widget(scroll2)

        # Extra buttons
        btn_layout = BoxLayout(size_hint_y=None, height=dp(40), spacing=5)
        self.export_btn = Button(text="Export Data", background_color=(0.3,0.7,0.3,1))
        self.export_btn.bind(on_press=self.export_data)
        btn_layout.add_widget(self.export_btn)
        self.add_widget(btn_layout)

        # Load history
        self.history = {}
        self.monthly_totals = {}
        self.total = 0.0
        self.load_history()

        if self.current_month in self.history and self.today in self.history[self.current_month]:
            self.input_layout.opacity = 0
            self.input_layout.disabled = True
            self.edit_btn.opacity = 1
            self.edit_btn.disabled = False


    # ---------- Core actions ----------
    def save_value(self, instance):
        try:
            val = float(self.input_field.text)
        except ValueError:
            self.input_field.text = ""
            return

        if self.current_month not in self.history:
            self.history[self.current_month] = {}

        # If editing an existing date (could be today or a selected past date)
        if self.today in self.history[self.current_month]:
            old = self.history[self.current_month][self.today]
            self.total -= old

        # Save new value
        self.history[self.current_month][self.today] = val
        self.total = sum(self.history[self.current_month].values())
        self.monthly_totals[self.current_month] = self.total

        self.app.save_history(self.history, self.monthly_totals)
        self.refresh_history()
        self.total_label.text = f"Total this month: {self.total:.2f} litres"

        # Reset UI
        self.input_layout.opacity = 0
        self.input_layout.disabled = True
        self.edit_btn.opacity = 1
        self.edit_btn.disabled = False
        self.input_field.text = ""
        self.today = datetime.now().strftime("%d-%m-%Y")  # return focus to real today
        self.date_label.text = f"Date: {self.today}"

    def edit_value(self, instance):
        # Edit today's value
        self.input_field.text = str(self.history[self.current_month].get(self.today, ""))
        self.input_layout.opacity = 1
        self.input_layout.disabled = False
        self.edit_btn.opacity = 0
        self.edit_btn.disabled = True


    def refresh_history(self):
        # Current month daily list with edit only
        self.history_box.clear_widgets()
        for i, (date, val) in enumerate(sorted(self.history.get(self.current_month, {}).items())):
            bg = (0.95, 0.95, 0.95, 1) if i % 2 == 0 else (1, 1, 1, 1)
            row = Row(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(5),padding=[dp(8), dp(6), dp(8), dp(6)], bg=bg)

            label = Label(text=f"{date}: {val} litres", font_size=sp(14), size_hint_x=0.7, color=(0,0,0,1))
            # edit_btn = Button(text="Edit", size_hint_x=0.3, height=28)
            # edit_btn.bind(on_press=lambda inst, d=date: self.edit_specific(d))

            row.add_widget(label)
            # row.add_widget(edit_btn)
            self.history_box.add_widget(row)

        # Past months totals
        self.monthly_box.clear_widgets()
        for i, (month, total) in enumerate(sorted(self.monthly_totals.items())):
            bg = (0.95, 0.95, 0.95, 1) if i % 2 == 0 else (1, 1, 1, 1)
            row = Row(orientation="horizontal", size_hint_y=None, height=dp(28), spacing=dp(5),padding=[dp(8), dp(6), dp(8), dp(6)], bg=bg)
            entry = Label(text=f"{month}: {total:.2f} litres", font_size=sp(14),
                          size_hint_y=None, height=25, color=(0,0,0,1))
            row.add_widget(entry)
            self.monthly_box.add_widget(row)

    def edit_specific(self, date):
        # Load selected date into input for editing
        self.input_field.text = str(self.history[self.current_month].get(date, ""))
        self.today = date  # temporarily set to edit that date
        self.date_label.text = f"Date: {self.today} (editing)"
        self.input_layout.opacity = 1
        self.input_layout.disabled = False
        self.edit_btn.opacity = 0
        self.edit_btn.disabled = True

    def load_history(self):
        if os.path.exists(self.app.data_file):
            with open(self.app.data_file, "r") as f:
                data = json.load(f)
                self.history = data.get("daily", {})
                self.monthly_totals = data.get("monthly", {})
                # Ensure monthly totals exist for all months
                for month, days in self.history.items():
                    self.monthly_totals[month] = sum(days.values())
                self.total = sum(self.history.get(self.current_month, {}).values())
                self.refresh_history()
                self.total_label.text = f"Total this month: {self.total:.2f} litres"

    def show_toast(self, message):
        toast = Label(text=message, size_hint=(1, None), height=25, color=(1,1,1,1), bold=True)
        self.add_widget(toast)
        Clock.schedule_once(lambda dt: self.remove_widget(toast), 2)

    def export_data(self, instance):
        # Export JSON backup
        backup_json = os.path.join(self.app.user_data_dir, "milk_backup.json")
        data = {"daily": self.history, "monthly": self.monthly_totals}
        with open(backup_json, "w") as f:
            json.dump(data, f, indent=2)

        # Export simple text report
        report_txt = os.path.join(self.app.user_data_dir, "milk_report.txt")
        lines = []
        lines.append("Milk Tracker Report\n")
        lines.append("Monthly totals:\n")
        for month, total in sorted(self.monthly_totals.items()):
            lines.append(f"  {month}: {total:.2f} litres\n")
        lines.append("\nCurrent month daily entries:\n")
        for date, val in sorted(self.history.get(self.current_month, {}).items()):
            lines.append(f"  {date}: {val} litres\n")
        with open(report_txt, "w") as f:
            f.writelines(lines)

        self.show_toast("Exported: milk_backup.json & milk_report.txt")

class ChartScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(name="chart", **kwargs)
        root = BoxLayout(orientation="vertical", spacing=5, padding=5)
        self.img = Image(size_hint=(1, 0.9), allow_stretch=True, keep_ratio=True)
        btns = BoxLayout(size_hint_y=None, height=dp(40), spacing=5)
        self.back_btn = Button(text="Back", background_color=(0.7,0.2,0.2,1))
        self.back_btn.bind(on_press=self.go_back)
        btns.add_widget(self.back_btn)
        root.add_widget(self.img)
        root.add_widget(btns)
        self.add_widget(root)

    def update_image(self, path):
        self.img.source = path
        self.img.reload()

    def go_back(self, *args):
        app = App.get_running_app()
        app.sm.transition = SlideTransition(direction="right")
        app.sm.current = "main"


class MainScreen(Screen):
    def __init__(self, app, **kwargs):
        super().__init__(name="main", **kwargs)
        self.tracker = MilkTracker(app)
        self.add_widget(self.tracker)


class MilkApp(App):
    def build(self):
        self.data_file = os.path.join(self.user_data_dir, "milk_history.json")

        # Screen manager
        self.sm = ScreenManager()
        self.main_screen = MainScreen(self)
        self.chart_screen = ChartScreen()

        self.sm.add_widget(self.main_screen)
        self.sm.add_widget(self.chart_screen)
        return self.sm

    def save_history(self, history, monthly_totals):
        data = {"daily": history, "monthly": monthly_totals}
        with open(self.data_file, "w") as f:
            json.dump(data, f, indent=2)


if __name__ == "__main__":
    MilkApp().run()
