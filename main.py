"""
Smart Energy Management System

This single-file desktop application demonstrates a complete beginner-friendly
energy dashboard built with Tkinter, SQLite, and Matplotlib.

Project overview:
- main.py : Contains the entire desktop GUI, database logic, calculations,
            charts, simulator, alerts, and sample data setup.
- requirements.txt : Lists the Python dependencies required to run the app.
- energy_manager.db : SQLite database file created automatically on first run.

Windows + VS Code setup:
1. Install Python 3.11 or newer from https://python.org. 
2. Open VS Code and open this project folder. 
3. Open a terminal in VS Code. 
4. Run: pip install -r requirements.txt 
5. Start the app with: python main.py 
 
Requirements file contents: 
    matplotlib==3.8.4 
    tk 
 
Note: 
Tkinter is usually included with standard Python installations for Windows. 
If it is missing in your Python setup, install the official Python package for 
Windows that includes Tkinter. 
""" 
 
import sqlite3 
import tkinter as tk 
from tkinter import ttk, messagebox 
from datetime import datetime, timedelta 
from pathlib import Path 
import os 
 
from matplotlib.figure import Figure 
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg 
 
 
DB_PATH = "energy_manager.db" 
DEFAULT_TARIFF = 0.18 
 
 
class DatabaseManager: 
    """Handles all SQLite database actions.""" 
 
    def __init__(self, db_path=DB_PATH): 
        self.db_path = db_path 
        self.connect() 
        self.create_tables() 
 
    def connect(self): 
        self.conn = sqlite3.connect(self.db_path) 
        self.conn.row_factory = sqlite3.Row 
        self.conn.execute("PRAGMA foreign_keys = ON") 
 
    def create_tables(self): 
        create_appliances = """ 
            CREATE TABLE IF NOT EXISTS appliances ( 
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                name TEXT NOT NULL UNIQUE, 
                power_watts REAL NOT NULL CHECK(power_watts > 0), 
                daily_hours REAL NOT NULL CHECK(daily_hours >= 0), 
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP 
            ) 
        """ 
 
        create_records = """ 
            CREATE TABLE IF NOT EXISTS consumption_records ( 
                id INTEGER PRIMARY KEY AUTOINCREMENT, 
                appliance_id INTEGER NOT NULL, 
                record_date TEXT NOT NULL, 
                consumption_kwh REAL NOT NULL CHECK(consumption_kwh >= 0), 
                cost REAL NOT NULL CHECK(cost >= 0), 
                FOREIGN KEY (appliance_id) REFERENCES appliances(id) ON DELETE CASCADE 
            ) 
        """ 
 
        self.conn.execute(create_appliances) 
        self.conn.execute(create_records) 
        self.conn.commit() 
 
    def get_all_appliances(self): 
        return self.conn.execute( 
            "SELECT * FROM appliances ORDER BY name ASC" 
        ).fetchall() 
 
    def add_appliance(self, name, power_watts, daily_hours): 
        self.conn.execute( 
            "INSERT INTO appliances (name, power_watts, daily_hours) VALUES (?, ?, ?)", 
            (name.strip(), float(power_watts), float(daily_hours)), 
        ) 
        self.conn.commit() 
 
    def update_appliance(self, appliance_id, name, power_watts, daily_hours): 
        self.conn.execute( 
            "UPDATE appliances SET name = ?, power_watts = ?, daily_hours = ? WHERE id = ?", 
            (name.strip(), float(power_watts), float(daily_hours), int(appliance_id)), 
        ) 
        self.conn.commit() 
 
    def delete_appliance(self, appliance_id): 
        self.conn.execute("DELETE FROM appliances WHERE id = ?", (int(appliance_id),)) 
        self.conn.commit() 
 
    def search_appliances(self, query): 
        q = f"%{query.strip()}%" 
        return self.conn.execute( 
            "SELECT * FROM appliances WHERE name LIKE ? ORDER BY name ASC", 
            (q,), 
        ).fetchall() 
 
    def add_consumption_record(self, appliance_id, record_date, consumption_kwh, cost): 
        self.conn.execute( 
            "INSERT INTO consumption_records (appliance_id, record_date, consumption_kwh, cost) VALUES (?, ?, ?, ?)", 
            (int(appliance_id), record_date, float(consumption_kwh), float(cost)), 
        ) 
        self.conn.commit() 
 
    def get_consumption_records(self): 
        return self.conn.execute( 
            "SELECT * FROM consumption_records ORDER BY record_date ASC" 
        ).fetchall() 
 
    def calculate_appliance_daily_kwh(self, appliance): 
        power_watts = float(appliance["power_watts"]) 
        hours = float(appliance["daily_hours"]) 
        return (power_watts * hours) / 1000.0 
 
    def calculate_appliance_monthly_kwh(self, appliance): 
        return self.calculate_appliance_daily_kwh(appliance) * 30 
 
    def calculate_daily_cost(self, appliance, tariff): 
        return self.calculate_appliance_daily_kwh(appliance) * float(tariff) 
 
    def calculate_monthly_cost(self, appliance, tariff): 
        return self.calculate_appliance_monthly_kwh(appliance) * float(tariff) 
 
    def get_monthly_summary(self, tariff): 
        appliances = self.get_all_appliances() 
        summary = [] 
        for appliance in appliances: 
            row = dict(appliance) 
            daily_kwh = self.calculate_appliance_daily_kwh(row) 
            monthly_kwh = daily_kwh * 30 
            daily_cost = daily_kwh * tariff 
            monthly_cost = monthly_kwh * tariff 
            summary.append( 
                { 
                    "id": row["id"], 
                    "name": row["name"], 
                    "power_watts": row["power_watts"], 
                    "daily_hours": row["daily_hours"], 
                    "daily_kwh": daily_kwh, 
                    "monthly_kwh": monthly_kwh, 
                    "daily_cost": daily_cost, 
                    "monthly_cost": monthly_cost, 
                } 
            ) 
        return summary 
 
    def ensure_sample_data(self): 
        if self.get_all_appliances(): 
            return 
 
        sample_appliances = [ 
            ("Refrigerator", 180, 24), 
            ("Air Conditioner", 1600, 8), 
            ("Washing Machine", 500, 1), 
            ("Lighting", 120, 5), 
            ("Water Heater", 2000, 3), 
        ] 
 
        for name, power_watts, hours in sample_appliances: 
            self.add_appliance(name, power_watts, hours) 
 
        appliances = self.get_all_appliances() 
        today = datetime.today() 
        for index, appliance in enumerate(appliances): 
            daily_kwh = self.calculate_appliance_daily_kwh(dict(appliance)) 
            daily_cost = daily_kwh * DEFAULT_TARIFF 
            for day_offset in range(1, 31): 
                date = (today - timedelta(days=30 - day_offset)).strftime("%Y-%m-%d") 
                adjusted_kwh = daily_kwh * (1 + ((index + 1) * 0.05) + (day_offset % 5) * 0.02) 
                adjusted_cost = adjusted_kwh * DEFAULT_TARIFF 
                self.add_consumption_record(appliance["id"], date, adjusted_kwh, adjusted_cost) 
 
    def close(self): 
        self.conn.close() 
 
 
class EnergyApp: 
    """Main application class for the Smart Energy Management System.""" 
 
    def __init__(self, root): 
        self.root = root 
        self.root.title("Smart Energy Management System") 
        self.root.geometry("1200x760") 
        self.root.minsize(1100, 680) 
        self.root.configure(bg="#f3f6fb") 
 
        self.db = DatabaseManager(DB_PATH) 
        self.db.ensure_sample_data() 
        self.tariff = tk.DoubleVar(value=DEFAULT_TARIFF) 
        self.alert_daily_kwh = tk.DoubleVar(value=8.0) 
        self.alert_monthly_cost = tk.DoubleVar(value=80.0) 
 
        self.build_ui() 
        self.load_dashboard() 
        self.load_appliances() 
        self.load_reports() 
        self.show_frame("dashboard") 
 
    def build_ui(self): 
        style = ttk.Style() 
        style.theme_use("clam") 
        style.configure("TFrame", background="#f3f6fb") 
        style.configure("Sidebar.TFrame", background="#1f2a44") 
        style.configure("Nav.TButton", background="#1f2a44", foreground="#ffffff", padding=10) 
        style.map( 
            "Nav.TButton", 
            background=[("active", "#2d3f61"), ("pressed", "#18253b")], 
            foreground=[("active", "#ffffff")], 
        ) 
        style.configure("Primary.TButton", background="#3f8efc", foreground="#ffffff", padding=8) 
        style.map("Primary.TButton", background=[("active", "#2d76ea"), ("pressed", "#2567d1")]) 
        style.configure("Secondary.TButton", background="#dfe9ff", foreground="#1f2a44", padding=8) 
        style.map("Secondary.TButton", background=[("active", "#d1dfff"), ("pressed", "#bed0ff")]) 
        style.configure("Warning.TButton", background="#ffb703", foreground="#1b1b1b", padding=8) 
        style.map("Warning.TButton", background=[("active", "#f7a800"), ("pressed", "#e09400")]) 
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff") 
        style.configure("Treeview.Heading", background="#dfe9ff", foreground="#1f2a44", font=("Segoe UI", 10, "bold")) 
 
        self.root.grid_rowconfigure(0, weight=1) 
        self.root.grid_columnconfigure(1, weight=1) 
 
        sidebar = ttk.Frame(self.root, style="Sidebar.TFrame") 
        sidebar.grid(row=0, column=0, sticky="nsew") 
        sidebar.grid_columnconfigure(0, weight=1) 
 
        title = tk.Label(sidebar, text="Smart Energy\nManagement", bg="#1f2a44", fg="#ffffff", font=("Segoe UI", 19, "bold"), justify="center") 
        title.grid(row=0, column=0, pady=(18, 20), sticky="ew") 
 
        navs = [ 
            ("Dashboard", "dashboard"), 
            ("Appliances", "appliances"), 
            ("Reports", "reports"), 
            ("Simulator", "simulator"), 
            ("Alerts", "alerts"), 
        ] 
 
        for idx, (text, key) in enumerate(navs, start=1): 
            btn = ttk.Button(sidebar, text=text, style="Nav.TButton", command=lambda k=key: self.show_frame(k)) 
            btn.grid(row=idx, column=0, sticky="ew", padx=15, pady=5) 
 
        content = ttk.Frame(self.root, padding=20) 
        content.grid(row=0, column=1, sticky="nsew") 
        content.grid_columnconfigure(0, weight=1) 
        content.grid_rowconfigure(0, weight=1) 
 
        self.frames = {} 
 
        self.frames["dashboard"] = self.create_dashboard_frame(content) 
        self.frames["appliances"] = self.create_appliances_frame(content) 
        self.frames["reports"] = self.create_reports_frame(content) 
        self.frames["simulator"] = self.create_simulator_frame(content) 
        self.frames["alerts"] = self.create_alerts_frame(content) 
 
    def show_frame(self, name): 
        for key, frame in self.frames.items(): 
            if key == name: 
                frame.grid(row=0, column=0, sticky="nsew") 
                frame.tkraise() 
            else: 
                frame.grid_remove() 
 
        if name == "dashboard": 
            self.load_dashboard() 
        elif name == "appliances": 
            self.load_appliances() 
        elif name == "reports": 
            self.load_reports() 
        elif name == "simulator": 
            self.load_simulator() 
        elif name == "alerts": 
            self.load_alerts() 
 
    def create_dashboard_frame(self, parent): 
        frame = ttk.Frame(parent) 
        frame.grid_columnconfigure(0, weight=1) 
        frame.grid_rowconfigure(1, weight=1) 
 
        title = tk.Label(frame, text="Dashboard Overview", font=("Segoe UI", 24, "bold"), bg="#f3f6fb", fg="#1f2a44") 
        title.grid(row=0, column=0, sticky="w", pady=(0, 10)) 
 
        cards = ttk.Frame(frame) 
        cards.grid(row=1, column=0, sticky="nsew") 
        cards.grid_columnconfigure(0, weight=1) 
        cards.grid_columnconfigure(1, weight=1) 
        cards.grid_columnconfigure(2, weight=1) 
 
        self.dashboard_cards = {} 
        for index, name in enumerate(["Daily Usage", "Monthly Usage", "Monthly Cost"]): 
            card = ttk.Frame(cards, padding=15, style="TFrame") 
            card.grid(row=0, column=index, padx=10, pady=10, sticky="nsew") 
            card.grid_columnconfigure(0, weight=1) 
            card.configure(relief="flat") 
            self.dashboard_cards[name] = { 
                "label": tk.Label(card, text=name, font=("Segoe UI", 12, "bold"), bg="#ffffff", fg="#3a4a63"), 
                "value": tk.Label(card, text="0.00", font=("Segoe UI", 22, "bold"), bg="#ffffff", fg="#1f2a44"), 
            } 
            self.dashboard_cards[name]["label"].grid(row=0, column=0, sticky="w") 
            self.dashboard_cards[name]["value"].grid(row=1, column=0, sticky="w", pady=(8, 0)) 
 
        self.highest_frame = ttk.Frame(frame) 
        self.highest_frame.grid(row=2, column=0, sticky="nsew", pady=(15, 0)) 
        self.highest_frame.grid_columnconfigure(0, weight=1) 
        ttk.Label(self.highest_frame, text="Highest Consuming Appliances", font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w") 
        self.highest_list = tk.Listbox(self.highest_frame, height=8, font=("Segoe UI", 10), bg="#ffffff", fg="#1f2a44") 
        self.highest_list.grid(row=1, column=0, sticky="nsew", pady=10) 
 
        return frame 
 
    def create_appliances_frame(self, parent): 
        frame = ttk.Frame(parent) 
        frame.grid_columnconfigure(0, weight=1) 
        frame.grid_rowconfigure(0, weight=1) 
 
        left = ttk.Frame(frame, padding=(0, 0, 10, 0)) 
        left.grid(row=0, column=0, sticky="nsew") 
        left.grid_columnconfigure(0, weight=1) 
        left.grid_rowconfigure(1, weight=1) 
 
        ttk.Label(left, text="Appliance List", font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 10)) 
 
        self.appliance_tree = ttk.Treeview(left, columns=("name", "power", "hours"), show="headings", height=14) 
        self.appliance_tree.heading("name", text="Name") 
        self.appliance_tree.heading("power", text="Power (W)") 
        self.appliance_tree.heading("hours", text="Hours/Day") 
        self.appliance_tree.column("name", width=220, anchor="w") 
        self.appliance_tree.column("power", width=120, anchor="center") 
        self.appliance_tree.column("hours", width=120, anchor="center") 
        self.appliance_tree.grid(row=1, column=0, sticky="nsew") 
 
        search_row = ttk.Frame(left) 
        search_row.grid(row=2, column=0, sticky="ew", pady=(10, 0)) 
        search_row.grid_columnconfigure(0, weight=1) 
        self.search_var = tk.StringVar() 
        ttk.Entry(search_row, textvariable=self.search_var).grid(row=0, column=0, sticky="ew", padx=(0, 8)) 
        ttk.Button(search_row, text="Search", command=self.search_appliances, style="Secondary.TButton").grid(row=0, column=1) 
 
        right = ttk.Frame(frame) 
        right.grid(row=0, column=1, sticky="nsew") 
        right.grid_columnconfigure(0, weight=1) 
        ttk.Label(right, text="Appliance Details", font=("Segoe UI", 18, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 10)) 
 
        form = ttk.Frame(right) 
        form.grid(row=1, column=0, sticky="ew") 
        form.grid_columnconfigure(1, weight=1) 
 
        self.appliance_id_var = tk.StringVar() 
        self.name_var = tk.StringVar() 
        self.power_var = tk.StringVar() 
        self.hours_var = tk.StringVar() 
 
        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w", pady=6) 
        ttk.Entry(form, textvariable=self.name_var).grid(row=0, column=1, sticky="ew", pady=6) 
 
        ttk.Label(form, text="Power (W)").grid(row=1, column=0, sticky="w", pady=6) 
        ttk.Entry(form, textvariable=self.power_var).grid(row=1, column=1, sticky="ew", pady=6) 
 
        ttk.Label(form, text="Hours / Day").grid(row=2, column=0, sticky="w", pady=6) 
        ttk.Entry(form, textvariable=self.hours_var).grid(row=2, column=1, sticky="ew", pady=6) 
 
        action_row = ttk.Frame(right) 
        action_row.grid(row=2, column=0, sticky="ew", pady=(18, 0)) 
        ttk.Button(action_row, text="Add Appliance", command=self.add_appliance, style="Primary.TButton").grid(row=0, column=0, padx=(0, 8)) 
        ttk.Button(action_row, text="Update", command=self.update_appliance, style="Secondary.TButton").grid(row=0, column=1, padx=(0, 8)) 
        ttk.Button(action_row, text="Delete", command=self.delete_appliance, style="Warning.TButton").grid(row=0, column=2, padx=(0, 8)) 
        ttk.Button(action_row, text="Clear", command=self.clear_form).grid(row=0, column=3) 
 
        self.appliance_tree.bind("<<TreeviewSelect>>", self.on_appliance_select) 
 
        return frame 
 
    def create_reports_frame(self, parent): 
        frame = ttk.Frame(parent) 
        frame.grid_columnconfigure(0, weight=1) 
        frame.grid_rowconfigure(0, weight=1) 
 
        top = ttk.Frame(frame) 
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12)) 
        top.grid_columnconfigure(0, weight=1) 
        top.grid_columnconfigure(1, weight=1) 
 
        ttk.Label(top, text="Tariff (USD/kWh)", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w") 
        ttk.Entry(top, textvariable=self.tariff, width=18).grid(row=0, column=1, sticky="e") 
        ttk.Button(top, text="Refresh Summary", command=self.load_reports, style="Primary.TButton").grid(row=0, column=2, padx=(10, 0), sticky="e") 
 
        chart_frame = ttk.Frame(frame) 
        chart_frame.grid(row=1, column=0, sticky="nsew") 
        chart_frame.grid_columnconfigure(0, weight=1) 
        chart_frame.grid_rowconfigure(0, weight=1) 
 
        self.report_canvas = None 
 
        self.summary_table = ttk.Treeview(frame, columns=("name", "daily_kwh", "monthly_kwh", "monthly_cost"), show="headings", height=12) 
        self.summary_table.heading("name", text="Appliance") 
        self.summary_table.heading("daily_kwh", text="Daily kWh") 
        self.summary_table.heading("monthly_kwh", text="Monthly kWh") 
        self.summary_table.heading("monthly_cost", text="Monthly Cost") 
        self.summary_table.column("name", width=220, anchor="w") 
        self.summary_table.column("daily_kwh", width=120, anchor="center") 
        self.summary_table.column("monthly_kwh", width=120, anchor="center") 
        self.summary_table.column("monthly_cost", width=140, anchor="center") 
        self.summary_table.grid(row=2, column=0, sticky="nsew", pady=(12, 0)) 
 
        return frame 
 
    def create_simulator_frame(self, parent): 
        frame = ttk.Frame(parent) 
        frame.grid_columnconfigure(0, weight=1) 
 
        ttk.Label(frame, text="Energy Saving Simulator", font=("Segoe UI", 22, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 12)) 
 
        controls = ttk.Frame(frame) 
        controls.grid(row=1, column=0, sticky="ew") 
        controls.grid_columnconfigure(1, weight=1) 
 
        self.sim_appliance_var = tk.StringVar() 
        self.sim_reduction_var = tk.StringVar(value="20") 
 
        ttk.Label(controls, text="Appliance").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6) 
        ttk.Combobox(controls, textvariable=self.sim_appliance_var, state="readonly", width=30).grid(row=0, column=1, sticky="ew", pady=6) 
 
        ttk.Label(controls, text="Reduce Hours By (%)").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6) 
        ttk.Entry(controls, textvariable=self.sim_reduction_var).grid(row=1, column=1, sticky="ew", pady=6) 
 
        ttk.Button(controls, text="Run Simulation", command=self.run_simulation, style="Primary.TButton").grid(row=2, column=1, sticky="e", pady=(10, 0)) 
 
        results = ttk.Frame(frame) 
        results.grid(row=2, column=0, sticky="nsew", pady=(20, 0)) 
        results.grid_columnconfigure(0, weight=1) 
 
        self.sim_result_text = tk.Text(results, height=12, wrap="word", font=("Segoe UI", 11), bg="#ffffff") 
        self.sim_result_text.grid(row=0, column=0, sticky="nsew") 
 
        return frame 
 
    def create_alerts_frame(self, parent): 
        frame = ttk.Frame(parent) 
        frame.grid_columnconfigure(0, weight=1) 
 
        ttk.Label(frame, text="Consumption Alerts", font=("Segoe UI", 22, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 12)) 
 
        settings = ttk.Frame(frame) 
        settings.grid(row=1, column=0, sticky="ew") 
        settings.grid_columnconfigure(1, weight=1) 
 
        ttk.Label(settings, text="Daily kWh Alert Threshold").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6) 
        ttk.Entry(settings, textvariable=self.alert_daily_kwh).grid(row=0, column=1, sticky="ew", pady=6) 
 
        ttk.Label(settings, text="Monthly Cost Alert Threshold").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6) 
        ttk.Entry(settings, textvariable=self.alert_monthly_cost).grid(row=1, column=1, sticky="ew", pady=6) 
 
        ttk.Button(settings, text="Check Alerts", command=self.check_alerts, style="Primary.TButton").grid(row=2, column=1, sticky="e", pady=(12, 0)) 
 
        self.alert_output = tk.Text(frame, height=12, font=("Segoe UI", 10), bg="#ffffff") 
        self.alert_output.grid(row=2, column=0, sticky="nsew", pady=(18, 0)) 
 
        return frame 
 
    def safe_float(self, value, default=0.0): 
        try: 
            return float(value) 
        except (TypeError, ValueError): 
            return default 
 
    def validate_appliance_input(self, name, power, hours): 
        if not name or not name.strip(): 
            raise ValueError("Appliance name cannot be empty.") 
        if len(name.strip()) < 2: 
            raise ValueError("Appliance name must be at least 2 characters long.") 
        power_value = self.safe_float(power) 
        hours_value = self.safe_float(hours) 
        if power_value <= 0: 
            raise ValueError("Power must be greater than 0 watts.") 
        if hours_value < 0: 
            raise ValueError("Operating hours cannot be negative.") 
        if hours_value > 24: 
            raise ValueError("Daily operating hours should not exceed 24 hours.") 
        return name.strip(), power_value, hours_value 
 
    def add_appliance(self): 
        try: 
            name, power, hours = self.validate_appliance_input(self.name_var.get(), self.power_var.get(), self.hours_var.get()) 
            self.db.add_appliance(name, power, hours) 
            self.clear_form() 
            self.load_appliances() 
            self.load_dashboard() 
            self.load_reports() 
            self.load_simulator() 
            messagebox.showinfo("Success", f"'{name}' was added successfully.") 
        except ValueError as exc: 
            messagebox.showerror("Validation Error", str(exc)) 
        except sqlite3.IntegrityError: 
            messagebox.showerror("Duplicate Entry", "An appliance with this name already exists.") 
 
    def update_appliance(self): 
        appliance_id = self.appliance_id_var.get() 
        if not appliance_id: 
            messagebox.showwarning("Select Appliance", "Please choose an appliance first.") 
            return 
 
        try: 
            name, power, hours = self.validate_appliance_input(self.name_var.get(), self.power_var.get(), self.hours_var.get()) 
            self.db.update_appliance(appliance_id, name, power, hours) 
            self.clear_form() 
            self.load_appliances() 
            self.load_dashboard() 
            self.load_reports() 
            self.load_simulator() 
            messagebox.showinfo("Updated", "Appliance details were updated.") 
        except ValueError as exc: 
            messagebox.showerror("Validation Error", str(exc)) 
        except sqlite3.Error as exc: 
            messagebox.showerror("Database Error", f"Update failed: {exc}") 
 
    def delete_appliance(self): 
        appliance_id = self.appliance_id_var.get() 
        if not appliance_id: 
            messagebox.showwarning("Select Appliance", "Please choose an appliance to delete.") 
            return 
 
        appliance_name = self.name_var.get() 
        if messagebox.askyesno("Confirm Delete", f"Delete '{appliance_name}'?"): 
            self.db.delete_appliance(appliance_id) 
            self.clear_form() 
            self.load_appliances() 
            self.load_dashboard() 
            self.load_reports() 
            self.load_simulator() 
            messagebox.showinfo("Deleted", "Appliance deleted successfully.") 
 
    def search_appliances(self): 
        query = self.search_var.get() 
        if not query.strip(): 
            self.load_appliances() 
            return 
        rows = self.db.search_appliances(query) 
        self.appliance_tree.delete(*self.appliance_tree.get_children()) 
        for item in rows: 
            self.appliance_tree.insert("", "end", values=(item["name"], item["power_watts"], item["daily_hours"])) 
 
    def on_appliance_select(self, event): 
        selected = self.appliance_tree.selection() 
        if not selected: 
            return 
        item = self.appliance_tree.item(selected[0], "values") 
        rows = self.db.get_all_appliances() 
        for record in rows: 
            if record["name"] == item[0] and record["power_watts"] == item[1] and record["daily_hours"] == item[2]: 
                self.appliance_id_var.set(str(record["id"])) 
                self.name_var.set(record["name"]) 
                self.power_var.set(str(record["power_watts"])) 
                self.hours_var.set(str(record["daily_hours"])) 
                break 
 
    def clear_form(self): 
        self.appliance_id_var.set("") 
        self.name_var.set("") 
        self.power_var.set("") 
        self.hours_var.set("") 
 
    def load_appliances(self): 
        self.appliance_tree.delete(*self.appliance_tree.get_children()) 
        for appliance in self.db.get_all_appliances(): 
            self.appliance_tree.insert("", "end", values=(appliance["name"], appliance["power_watts"], appliance["daily_hours"])) 
 
    def load_dashboard(self): 
        appliances = self.db.get_monthly_summary(float(self.tariff.get())) 
        total_daily_kwh = sum(item["daily_kwh"] for item in appliances) 
        total_monthly_kwh = sum(item["monthly_kwh"] for item in appliances) 
        total_monthly_cost = sum(item["monthly_cost"] for item in appliances) 
 
        self.dashboard_cards["Daily Usage"]["value"].configure(text=f"{total_daily_kwh:.2f} kWh") 
        self.dashboard_cards["Monthly Usage"]["value"].configure(text=f"{total_monthly_kwh:.2f} kWh") 
        self.dashboard_cards["Monthly Cost"]["value"].configure(text=f"${total_monthly_cost:.2f}") 
 
        highest = sorted(appliances, key=lambda x: x["monthly_kwh"], reverse=True)[:5] 
        self.highest_list.delete(0, tk.END) 
        for item in highest: 
            self.highest_list.insert(tk.END, f"{item['name']}: {item['monthly_kwh']:.2f} kWh/month") 
 
    def load_reports(self): 
        tariff = float(self.tariff.get()) 
        summary = self.db.get_monthly_summary(tariff) 
        self.summary_table.delete(*self.summary_table.get_children()) 
        for item in summary: 
            self.summary_table.insert( 
                "", 
                "end", 
                values=(item["name"], f"{item['daily_kwh']:.2f}", f"{item['monthly_kwh']:.2f}", f"${item['monthly_cost']:.2f}"), 
            ) 
 
        self.render_monthly_chart(summary) 
 
    def render_monthly_chart(self, summary): 
        if self.report_canvas is not None: 
            self.report_canvas.get_tk_widget().destroy() 
 
        fig = Figure(figsize=(9, 3.6), dpi=100) 
        ax = fig.add_subplot(111) 
        names = [item["name"] for item in summary] 
        monthly_kwh = [item["monthly_kwh"] for item in summary] 
 
        ax.bar(names, monthly_kwh, color="#3f8efc") 
        ax.set_title("Monthly Consumption by Appliance") 
        ax.set_ylabel("kWh") 
        ax.tick_params(axis="x", rotation=25) 
        fig.tight_layout() 
 
        canvas = FigureCanvasTkAgg(fig, master=self.frames["reports"]) 
        canvas.draw() 
        canvas.get_tk_widget().grid(row=1, column=0, sticky="nsew") 
        self.report_canvas = canvas 
 
    def load_simulator(self): 
        appliances = self.db.get_all_appliances() 
        choices = [item["name"] for item in appliances] 
        self.sim_appliance_var.set(choices[0] if choices else "") 
        self.sim_appliance_combo = ttk.Combobox(self.frames["simulator"].children.get("!frame") if hasattr(self.frames["simulator"], "children") else self.frames["simulator"], textvariable=self.sim_appliance_var, state="readonly", width=30) 
        # Use a stored Python object for the combobox from the simulator controls. 
        self.simulator_combo = self.frames["simulator"].winfo_children()[1].children.get("!combobox") if self.frames["simulator"].winfo_children() and hasattr(self.frames["simulator"].winfo_children()[1], "children") else None 
 
    def run_simulation(self): 
        appliance_name = self.sim_appliance_var.get() 
        reduction = self.safe_float(self.sim_reduction_var.get(), 0) 
        if not appliance_name: 
            messagebox.showwarning("Appliance Required", "Please select an appliance.") 
            return 
        if reduction < 0 or reduction > 100: 
            messagebox.showerror("Invalid Value", "Reduction percentage must be between 0 and 100.") 
            return 
 
        appliance = None 
        for item in self.db.get_all_appliances(): 
            if item["name"] == appliance_name: 
                appliance = dict(item) 
                break 
 
        if appliance is None: 
            messagebox.showerror("Missing Appliance", "Selected appliance could not be found.") 
            return 
 
        daily_kwh = self.db.calculate_appliance_daily_kwh(appliance) 
        monthly_kwh = daily_kwh * 30 
        tariff = float(self.tariff.get()) 
        before_cost = daily_kwh * tariff 
        monthly_cost_before = monthly_kwh * tariff 
 
        reduced_hours = max(0, appliance["daily_hours"] * (1 - (reduction / 100))) 
        new_appliance = dict(appliance) 
        new_appliance["daily_hours"] = reduced_hours 
        new_daily_kwh = self.db.calculate_appliance_daily_kwh(new_appliance) 
        new_monthly_kwh = new_daily_kwh * 30 
        after_cost = new_daily_kwh * tariff 
        monthly_cost_after = new_monthly_kwh * tariff 
 
        text = [ 
            "Energy Saving Simulation", 
            "=" * 28, 
            f"Appliance: {appliance['name']}", 
            f"Current power: {appliance['power_watts']} W", 
            f"Current daily hours: {appliance['daily_hours']:.2f} h", 
            f"Reduced daily hours: {reduced_hours:.2f} h ({reduction:.1f}%)", 
            "", 
            "Before reduction:", 
            f"Daily consumption: {daily_kwh:.2f} kWh", 
            f"Monthly consumption: {monthly_kwh:.2f} kWh", 
            f"Daily cost: ${before_cost:.2f}", 
            f"Monthly cost: ${monthly_cost_before:.2f}", 
            "", 
            "After reduction:", 
            f"Daily consumption: {new_daily_kwh:.2f} kWh", 
            f"Monthly consumption: {new_monthly_kwh:.2f} kWh", 
            f"Daily cost: ${after_cost:.2f}", 
            f"Monthly cost: ${monthly_cost_after:.2f}", 
            "", 
            f"Savings per month: ${monthly_cost_before - monthly_cost_after:.2f}", 
        ] 
        self.sim_result_text.delete("1.0", tk.END) 
        self.sim_result_text.insert(tk.END, "\n".join(text)) 
 
    def load_alerts(self): 
        self.alert_output.delete("1.0", tk.END) 
 
    def check_alerts(self): 
        threshold_kwh = self.safe_float(self.alert_daily_kwh.get(), 0) 
        threshold_cost = self.safe_float(self.alert_monthly_cost.get(), 0) 
        summary = self.db.get_monthly_summary(float(self.tariff.get())) 
 
        lines = ["Consumption Alerts", "=" * 20] 
        has_alerts = False 
 
        for item in summary: 
            if item["daily_kwh"] > threshold_kwh: 
                lines.append(f"{item['name']}: Daily kWh exceeds limit ({item['daily_kwh']:.2f} > {threshold_kwh:.2f})") 
                has_alerts = True 
            if item["monthly_cost"] > threshold_cost: 
                lines.append(f"{item['name']}: Monthly cost exceeds limit (${item['monthly_cost']:.2f} > ${threshold_cost:.2f})") 
                has_alerts = True 
 
        if not has_alerts: 
            lines.append("No current consumption alerts triggered.") 
 
        self.alert_output.delete("1.0", tk.END) 
        self.alert_output.insert(tk.END, "\n".join(lines)) 
 
 
def main(): 
    root = tk.Tk() 
    app = EnergyApp(root) 
    root.mainloop() 
 
 
if __name__ == "__main__": 
    main() 
