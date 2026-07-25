import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox

from database import SearchHistoryDB
from utils import (
    format_temperature,
    format_timestamp,
    get_background_color,
    get_weather_icon,
    validate_city,
)
from weather import CityNotFoundError, NetworkError, WeatherAPIError, WeatherService


class WeatherApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Weather Forecast Application")
        self.root.geometry("1000x760")
        self.root.minsize(900, 650)
        self.root.configure(bg="#f4f7fb")

        self.weather_service = WeatherService()
        self.history_db = SearchHistoryDB()
        self.current_city = ""
        self.current_weather = None
        self.unit = "metric"
        self.dark_mode = False

        self._build_ui()
        self._update_clock()
        self._load_history()

    def _build_ui(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TButton", padding=(10, 8), font=("Segoe UI", 10))
        style.configure("TEntry", padding=6)
        style.configure("TLabel", font=("Segoe UI", 10))

        header = tk.Frame(self.root, bg="#1f4e79", padx=24, pady=20)
        header.pack(fill="x")
        tk.Label(
            header,
            text="Weather Forecast",
            font=("Segoe UI", 24, "bold"),
            fg="white",
            bg="#1f4e79",
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Search any city and explore live weather details",
            font=("Segoe UI", 11),
            fg="#e5f0f7",
            bg="#1f4e79",
        ).pack(anchor="w", pady=(4, 0))

        self.clock_label = tk.Label(
            header,
            text="",
            font=("Segoe UI", 11),
            fg="#fdf2ff",
            bg="#1f4e79",
        )
        self.clock_label.pack(anchor="e", pady=(10, 0))

        control_frame = tk.Frame(self.root, bg="#f4f7fb", padx=24, pady=18)
        control_frame.pack(fill="x")

        self.city_entry = ttk.Entry(control_frame, width=45)
        self.city_entry.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        self.city_entry.bind("<Return>", lambda _: self.search_weather())

        search_button = ttk.Button(control_frame, text="Search", command=self.search_weather)
        search_button.grid(row=0, column=1, padx=4)

        clear_button = ttk.Button(control_frame, text="Clear", command=self.clear_results)
        clear_button.grid(row=0, column=2, padx=4)

        self.unit_var = tk.StringVar(value="metric")
        unit_menu = ttk.Combobox(control_frame, textvariable=self.unit_var, values=["metric", "imperial"], state="readonly", width=10)
        unit_menu.grid(row=0, column=3, padx=8)
        unit_menu.bind("<<ComboboxSelected>>", lambda _: self.refresh_weather_for_current_city())

        self.dark_toggle = ttk.Button(control_frame, text="🌙 Dark Mode", command=self.toggle_dark_mode)
        self.dark_toggle.grid(row=0, column=4, padx=8)

        control_frame.columnconfigure(0, weight=1)

        main_frame = tk.Frame(self.root, bg="#f4f7fb", padx=24, pady=8)
        main_frame.pack(fill="both", expand=True)

        result_card = tk.Frame(main_frame, bg="white", bd=1, relief="solid", padx=20, pady=20)
        result_card.pack(side="left", fill="both", expand=True)

        self.icon_label = tk.Label(result_card, text="🌤️", font=("Segoe UI", 70), bg="white")
        self.icon_label.grid(row=0, column=0, rowspan=3, padx=(0, 20), sticky="n")

        self.city_label = tk.Label(result_card, text="City Name", font=("Segoe UI", 26, "bold"), bg="white")
        self.city_label.grid(row=0, column=1, sticky="w")
        self.country_label = tk.Label(result_card, text="Country", font=("Segoe UI", 12), bg="white", fg="#6b7280")
        self.country_label.grid(row=1, column=1, sticky="w")
        self.condition_label = tk.Label(result_card, text="Weather Condition", font=("Segoe UI", 12), bg="white", fg="#4b5563")
        self.condition_label.grid(row=2, column=1, sticky="w")

        details_frame = tk.Frame(result_card, bg="white")
        details_frame.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(20, 0))

        self.detail_labels = {}
        detail_rows = [
            ("Temperature", "temp_value"),
            ("Feels Like", "feels_value"),
            ("Humidity", "humidity_value"),
            ("Pressure", "pressure_value"),
            ("Wind Speed", "wind_value"),
            ("Sunrise", "sunrise_value"),
            ("Sunset", "sunset_value"),
            ("Description", "description_value"),
        ]

        for index, (title, key) in enumerate(detail_rows):
            tk.Label(details_frame, text=f"{title}:", font=("Segoe UI", 11, "bold"), bg="white").grid(row=index, column=0, sticky="w", pady=4)
            label = tk.Label(details_frame, text="--", font=("Segoe UI", 11), bg="white")
            label.grid(row=index, column=1, sticky="w", padx=(10, 0), pady=4)
            self.detail_labels[key] = label

        sidebar = tk.Frame(main_frame, bg="#f8fbff", bd=1, relief="solid", padx=14, pady=14)
        sidebar.pack(side="right", fill="y")

        tk.Label(sidebar, text="Search History", font=("Segoe UI", 14, "bold"), bg="#f8fbff").pack(anchor="w")
        self.history_listbox = tk.Listbox(sidebar, height=15, width=24, font=("Segoe UI", 10))
        self.history_listbox.pack(fill="both", expand=True, pady=(8, 8))
        self.history_listbox.bind("<<ListboxSelect>>", self.on_history_select)

        clear_history_button = ttk.Button(sidebar, text="Clear History", command=self.clear_history)
        clear_history_button.pack(fill="x")

        status_bar = tk.Frame(self.root, bg="#e7eef7", padx=24, pady=10)
        status_bar.pack(fill="x")
        self.status_var = tk.StringVar(value="Enter a city name and press search.")
        tk.Label(status_bar, textvariable=self.status_var, bg="#e7eef7", fg="#1f2937", font=("Segoe UI", 10)).pack(anchor="w")

    def _update_clock(self):
        self.clock_label.config(text=datetime.now().strftime("%A, %B %d, %Y | %H:%M:%S"))
        self.root.after(1000, self._update_clock)

    def search_weather(self):
        try:
            city = validate_city(self.city_entry.get())
        except ValueError as exc:
            messagebox.showwarning("Input Required", str(exc))
            self.status_var.set(str(exc))
            return

        self.status_var.set(f"Fetching weather for {city}...")
        self.root.update_idletasks()

        try:
            payload = self.weather_service.get_current_weather(city)
        except (WeatherAPIError, CityNotFoundError, NetworkError) as exc:
            self.status_var.set(str(exc))
            messagebox.showerror("Weather Error", str(exc))
            return

        self.current_city = payload["name"]
        self.current_weather = payload
        self.history_db.add_search(payload["name"])
        self._load_history()
        self._update_weather_display(payload)
        self.status_var.set(f"Weather updated for {payload['name']}")

    def refresh_weather_for_current_city(self):
        if not self.current_city:
            return
        self.weather_service = WeatherService(units=self.unit_var.get())
        self.unit = self.unit_var.get()
        self.search_weather()

    def _update_weather_display(self, payload: dict):
        from datetime import datetime

        self.city_label.config(text=payload["name"])
        self.country_label.config(text=payload.get("sys", {}).get("country", "Unknown"))
        self.condition_label.config(text=payload.get("weather", [{}])[0].get("main", "Unknown"))

        weather_main = payload.get("weather", [{}])[0].get("main", "Clear")
        self.icon_label.config(text=get_weather_icon(weather_main))

        self.detail_labels["temp_value"].config(text=format_temperature(payload["main"]["temp"], self.unit_var.get()))
        self.detail_labels["feels_value"].config(text=format_temperature(payload["main"]["feels_like"], self.unit_var.get()))
        self.detail_labels["humidity_value"].config(text=f"{payload['main']['humidity']}%")
        self.detail_labels["pressure_value"].config(text=f"{payload['main']['pressure']} hPa")
        self.detail_labels["wind_value"].config(text=f"{payload['wind']['speed']} m/s")
        self.detail_labels["sunrise_value"].config(text=format_timestamp(payload['sys']['sunrise'], payload.get('timezone', 0)))
        self.detail_labels["sunset_value"].config(text=format_timestamp(payload['sys']['sunset'], payload.get('timezone', 0)))
        self.detail_labels["description_value"].config(text=payload.get("weather", [{}])[0].get("description", "").capitalize())

        color = get_background_color(weather_main)
        self._apply_theme(color)

    def _apply_theme(self, color: str):
        self.root.configure(bg=color)
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Frame):
                widget.configure(bg=color)
        for widget in self.root.winfo_children():
            if isinstance(widget, tk.Frame):
                for child in widget.winfo_children():
                    if isinstance(child, tk.Label):
                        child.configure(bg=color)
                    if isinstance(child, tk.Frame):
                        for subchild in child.winfo_children():
                            if isinstance(subchild, tk.Label):
                                subchild.configure(bg=color)

    def clear_results(self):
        self.city_entry.delete(0, tk.END)
        self.city_label.config(text="City Name")
        self.country_label.config(text="Country")
        self.condition_label.config(text="Weather Condition")
        self.icon_label.config(text="🌤️")
        for key in self.detail_labels:
            self.detail_labels[key].config(text="--")
        self.current_city = ""
        self.current_weather = None
        self.status_var.set("Cleared previous search.")

    def _load_history(self):
        history = self.history_db.get_history()
        self.history_listbox.delete(0, tk.END)
        for city in history:
            self.history_listbox.insert(tk.END, city)

    def on_history_select(self, _event):
        selection = self.history_listbox.curselection()
        if not selection:
            return
        city = self.history_listbox.get(selection[0])
        self.city_entry.delete(0, tk.END)
        self.city_entry.insert(0, city)
        self.search_weather()

    def clear_history(self):
        self.history_db.clear_history()
        self._load_history()
        self.status_var.set("Search history cleared.")

    def toggle_dark_mode(self):
        self.dark_mode = not self.dark_mode
        if self.dark_mode:
            self.root.configure(bg="#111827")
            self.dark_toggle.config(text="☀️ Light Mode")
            self.status_var.set("Dark mode enabled")
        else:
            self.root.configure(bg="#f4f7fb")
            self.dark_toggle.config(text="🌙 Dark Mode")
            self.status_var.set("Light mode enabled")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = WeatherApp()
    app.run()
