# Smart-Energy-Management-System
Developed a Python-based desktop application for household energy monitoring, featuring appliance management, SQLite database integration, energy consumption and cost analysis, Matplotlib visualizations, energy-saving simulations, and customizable alerts.  Technologies: Python, Tkinter, SQLite, Matplotlib.
"""Smart Energy Management System — single-file beginner project.

Windows / VS Code setup:
1. Install Python 3.10+ and select it in VS Code.
2. In the terminal run:  py -m pip install matplotlib
3. Save this file as smart_energy.py, then run:  py smart_energy.py

Tkinter and SQLite are included with standard Windows Python. To make the
optional requirements.txt file, put this line in it: matplotlib>=3.7
The SQLite database smart_energy.db is created beside this script.
"""
import sqlite3
import tkinter as tk
from datetime import date
from pathlib import Path
from tkinter import messagebox, ttk

try:
	from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
	from matplotlib.figure import Figure
except ImportError:
	FigureCanvasTkAgg = Figure = None

TITLE = "Smart Energy Management System"
DB_FILE = Path(__file__).with_name("smart_energy.db")


class EnergyStore:
	"""SQLite persistence, example records, and consumption calculations."""
	def __init__(self):
		self.db = sqlite3.connect(DB_FILE)
		self.db.row_factory = sqlite3.Row
		with self.db:
			self.db.execute("CREATE TABLE IF NOT EXISTS appliances(id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE NOT NULL, watts REAL NOT NULL, hours REAL NOT NULL)")
			self.db.execute("CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY, month TEXT NOT NULL, appliance_id INTEGER, name TEXT NOT NULL, kwh REAL NOT NULL, cost REAL NOT NULL)")
			self.db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value REAL NOT NULL)")
			self.db.execute("INSERT OR IGNORE INTO settings VALUES('tariff', 0.20)")
			self.db.execute("INSERT OR IGNORE INTO settings VALUES('alert', 300)")
			if not self.db.execute("SELECT 1 FROM appliances LIMIT 1").fetchone():
				self.db.executemany("INSERT INTO appliances(name,watts,hours) VALUES(?,?,?)", [
					("Refrigerator", 150, 24), ("LED lights", 40, 6),
					("Laptop", 65, 8), ("Air conditioner", 1200, 5),
					("Washing machine", 500, 1)])

	def all(self, query=""):
		return self.db.execute("SELECT * FROM appliances WHERE name LIKE ? ORDER BY name", (f"%{query}%",)).fetchall()

	def save(self, name, watts, hours, ident=None):
		with self.db:
			if ident is None:
				self.db.execute("INSERT INTO appliances(name,watts,hours) VALUES(?,?,?)", (name, watts, hours))
			else:
				self.db.execute("UPDATE appliances SET name=?,watts=?,hours=? WHERE id=?", (name, watts, hours, ident))

	def remove(self, ident):
		with self.db:
			self.db.execute("DELETE FROM appliances WHERE id=?", (ident,))

	def setting(self, key):
		return float(self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0])

	def set_setting(self, key, value):
		with self.db:
			self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, value))

	@staticmethod
	def daily(item):
		return item["watts"] * item["hours"] / 1000

	def monthly(self, item):
		return self.daily(item) * 30

	def record_month(self):
		month, tariff = date.today().strftime("%Y-%m"), self.setting("tariff")
		with self.db:
			self.db.execute("DELETE FROM records WHERE month=?", (month,))
			for item in self.all():
				kwh = self.monthly(item)
				self.db.execute("INSERT INTO records(month,appliance_id,name,kwh,cost) VALUES(?,?,?,?,?)",
								(month, item["id"], item["name"], kwh, kwh * tariff))


class ApplianceForm(tk.Toplevel):
	"""Small validated add/edit dialog."""
	def __init__(self, app, item=None):
		super().__init__(app)
		self.app, self.item = app, item
		self.title("Edit appliance" if item else "Add appliance")
		self.resizable(False, False)
		self.transient(app)
		self.grab_set()
		values = (item["name"], str(item["watts"]), str(item["hours"])) if item else ("", "", "")
		self.vars = [tk.StringVar(value=v) for v in values]
		form = ttk.Frame(self, padding=18)
		form.pack()
		for i, (label, var) in enumerate(zip(("Name", "Power (watts)", "Hours per day (0–24)"), self.vars)):
			ttk.Label(form, text=label).grid(row=i, column=0, sticky="w", pady=5)
			ttk.Entry(form, textvariable=var, width=28).grid(row=i, column=1, padx=10, pady=5)
		ttk.Button(form, text="Save", command=self.save).grid(row=3, column=1, sticky="e", pady=10)

	def save(self):
		try:
			name, watts, hours = self.vars[0].get().strip(), float(self.vars[1].get()), float(self.vars[2].get())
			if not name or not 0 < watts <= 1_000_000 or not 0 <= hours <= 24:
				raise ValueError
			self.app.store.save(name, watts, hours, self.item["id"] if self.item else None)
		except ValueError:
			messagebox.showerror("Invalid input", "Provide a name, positive power, and daily hours from 0 to 24.", parent=self)
			return
		except sqlite3.IntegrityError:
			messagebox.showerror("Duplicate name", "That appliance name already exists.", parent=self)
			return
		self.app.refresh()
		self.destroy()


class EnergyApp(tk.Tk):
	"""Dashboard, appliance manager, charts, and savings simulator."""
	def __init__(self):
		super().__init__()
		self.store = EnergyStore()
		self.title(TITLE)
		self.geometry("1050x690")
		self.minsize(820, 560)
		self.configure(bg="#f2f5f8")
		style = ttk.Style(self)
		if "clam" in style.theme_names():
			style.theme_use("clam")
		style.configure("TFrame", background="#f2f5f8")
		style.configure("Title.TLabel", background="#f2f5f8", foreground="#17324d", font=("Segoe UI", 21, "bold"))
		style.configure("Treeview", rowheight=29)
		self.build()
		self.refresh()

	def build(self):
		head = ttk.Frame(self, padding=18)
		head.pack(fill="x")
		ttk.Label(head, text=TITLE, style="Title.TLabel").pack(side="left")
		self.tariff_text = ttk.Label(head)
		self.tariff_text.pack(side="right")
		self.pages = ttk.Notebook(self)
		self.pages.pack(fill="both", expand=True, padx=18, pady=(0, 18))
		self.home = ttk.Frame(self.pages, padding=16)
		self.appliances = ttk.Frame(self.pages, padding=16)
		self.tools = ttk.Frame(self.pages, padding=16)
		self.pages.add(self.home, text="Dashboard")
		self.pages.add(self.appliances, text="Appliances")
		self.pages.add(self.tools, text="Simulator & Settings")
		self.build_home()
		self.build_appliances()
		self.build_tools()

	def build_home(self):
		cards = ttk.Frame(self.home)
		cards.pack(fill="x", pady=(0, 15))
		self.metrics = {}
		for key, title in (("daily", "Daily kWh"), ("monthly", "Monthly kWh"), ("cost", "Monthly cost"), ("top", "Highest consumer")):
			box = tk.Frame(cards, bg="white", padx=15, pady=13)
			box.pack(side="left", fill="both", expand=True, padx=(0, 9))
			tk.Label(box, text=title, bg="white", fg="#65788a", font=("Segoe UI", 10)).pack(anchor="w")
			value = tk.Label(box, text="—", bg="white", fg="#123c5a", font=("Segoe UI", 17, "bold"))
			value.pack(anchor="w", pady=(7, 0))
			self.metrics[key] = value
		ttk.Label(self.home, text="Monthly consumption history", font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=8)
		self.chart = ttk.Frame(self.home)
		self.chart.pack(fill="both", expand=True)
		self.alert_text = ttk.Label(self.home, foreground="#a33b2f")
		self.alert_text.pack(anchor="w", pady=8)

	def build_appliances(self):
		bar = ttk.Frame(self.appliances)
		bar.pack(fill="x", pady=(0, 12))
		ttk.Label(bar, text="Search").pack(side="left")
		self.search = tk.StringVar()
		self.search.trace_add("write", lambda *_: self.fill_table())
		ttk.Entry(bar, textvariable=self.search, width=25).pack(side="left", padx=8)
		ttk.Button(bar, text="Add appliance", command=lambda: ApplianceForm(self)).pack(side="right")
		cols = ("name", "watts", "hours", "daily", "monthly")
		self.table = ttk.Treeview(self.appliances, columns=cols, show="headings", selectmode="browse")
		for col, label in zip(cols, ("Appliance", "Power (W)", "Hours/day", "Daily (kWh)", "Monthly (kWh)")):
			self.table.heading(col, text=label)
			self.table.column(col, anchor="w" if col == "name" else "center", width=170)
		self.table.pack(fill="both", expand=True)
		self.table.bind("<Double-1>", lambda _e: self.edit())
		actions = ttk.Frame(self.appliances)
		actions.pack(fill="x", pady=12)
		ttk.Button(actions, text="Edit selected", command=self.edit).pack(side="left")
		ttk.Button(actions, text="Delete selected", command=self.delete).pack(side="left", padx=8)

	def build_tools(self):
		ttk.Label(self.tools, text="Energy-saving simulator", font=("Segoe UI", 16, "bold")).pack(anchor="w")
		ttk.Label(self.tools, text="Compare monthly use and estimated cost after reducing daily operating hours.").pack(anchor="w", pady=6)
		row = ttk.Frame(self.tools)
		row.pack(anchor="w", pady=12)
		self.choice = tk.StringVar()
		self.combo = ttk.Combobox(row, textvariable=self.choice, state="readonly", width=25)
		self.combo.pack(side="left", padx=(0, 10))
		self.reduction = tk.StringVar(value="1")
		ttk.Label(row, text="Reduce hours/day:").pack(side="left")
		ttk.Entry(row, textvariable=self.reduction, width=8).pack(side="left", padx=8)
		ttk.Button(row, text="Compare", command=self.simulate).pack(side="left")
		self.sim_result = ttk.Label(self.tools, text="Choose an appliance to start.", font=("Segoe UI", 12))
		self.sim_result.pack(anchor="w", pady=8)
		ttk.Separator(self.tools).pack(fill="x", pady=18)
		ttk.Label(self.tools, text="Configuration", font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 10))
		form = ttk.Frame(self.tools)
		form.pack(anchor="w")
		ttk.Label(form, text="Tariff (cost per kWh)").grid(row=0, column=0, sticky="w", pady=5)
		ttk.Label(form, text="Monthly alert threshold (kWh)").grid(row=1, column=0, sticky="w", pady=5)
		self.tariff = tk.StringVar()
		self.threshold = tk.StringVar()
		ttk.Entry(form, textvariable=self.tariff, width=12).grid(row=0, column=1, padx=12)
		ttk.Entry(form, textvariable=self.threshold, width=12).grid(row=1, column=1, padx=12)
		ttk.Button(form, text="Save settings", command=self.save_settings).grid(row=2, column=0, sticky="w", pady=10)

	def refresh(self):
		items = self.store.all()
		tariff = self.store.setting("tariff")
		daily = sum(self.store.daily(item) for item in items)
		monthly = daily * 30
		highest = max(items, key=self.store.monthly, default=None)
		self.metrics["daily"].config(text=f"{daily:.2f}")
		self.metrics["monthly"].config(text=f"{monthly:.1f}")
		self.metrics["cost"].config(text=f"{monthly * tariff:.2f}")
		self.metrics["top"].config(text=highest["name"] if highest else "—")
		self.tariff_text.config(text=f"Tariff: {tariff:.3f} / kWh")
		threshold = self.store.setting("alert")
		self.alert_text.config(text=f"⚠ Estimated use exceeds {threshold:g} kWh monthly alert." if monthly > threshold else "")
		self.tariff.set(str(tariff))
		self.threshold.set(str(threshold))
		self.fill_table()
		self.combo["values"] = [x["name"] for x in items]
		self.store.record_month()
		self.draw_chart()

	def fill_table(self):
		for row in self.table.get_children():
			self.table.delete(row)
		for item in self.store.all(self.search.get()):
			self.table.insert("", "end", iid=str(item["id"]), values=(item["name"], f'{item["watts"]:g}', f'{item["hours"]:g}', f'{self.store.daily(item):.2f}', f'{self.store.monthly(item):.1f}'))

	def draw_chart(self):
		for child in self.chart.winfo_children():
			child.destroy()
		if Figure is None:
			ttk.Label(self.chart, text="Install Matplotlib to display charts: py -m pip install matplotlib", padding=20).pack()
			return
		rows = self.store.db.execute("SELECT month,SUM(kwh) AS total FROM records GROUP BY month ORDER BY month").fetchall()
		fig = Figure(figsize=(7, 3.2), dpi=100)
		ax = fig.add_subplot(111)
		ax.bar([r["month"] for r in rows] or ["No records"], [r["total"] for r in rows] or [0], color="#38a3a5")
		ax.set_ylabel("Consumption (kWh)")
		ax.grid(axis="y", alpha=.2)
		ax.set_axisbelow(True)
		fig.tight_layout()
		canvas = FigureCanvasTkAgg(fig, master=self.chart)
		canvas.draw()
		canvas.get_tk_widget().pack(fill="both", expand=True)

	def selected(self):
		selection = self.table.selection()
		if not selection:
			messagebox.showinfo("Select appliance", "Select an appliance first.", parent=self)
			return None
		ident = int(selection[0])
		return next((x for x in self.store.all() if x["id"] == ident), None)

	def edit(self):
		item = self.selected()
		if item:
			ApplianceForm(self, item)

	def delete(self):
		item = self.selected()
		if item and messagebox.askyesno("Confirm", f"Delete {item['name']}?", parent=self):
			self.store.remove(item["id"])
			self.refresh()

	def save_settings(self):
		try:
			tariff, threshold = float(self.tariff.get()), float(self.threshold.get())
			if not 0 <= tariff <= 1_000_000 or not 0 < threshold <= 1_000_000_000:
				raise ValueError
		except ValueError:
			messagebox.showerror("Invalid settings", "Tariff must be non-negative and threshold must be positive.", parent=self)
			return
		self.store.set_setting("tariff", tariff)
		self.store.set_setting("alert", threshold)
		self.refresh()

	def simulate(self):
		try:
			item = next(x for x in self.store.all() if x["name"] == self.choice.get())
			reduction = float(self.reduction.get())
			if not 0 <= reduction <= item["hours"]:
				raise ValueError
		except (ValueError, StopIteration):
			messagebox.showerror("Invalid simulation", "Select an appliance and enter a reduction no greater than its daily hours.", parent=self)
			return
		before = self.store.monthly(item)
		after = item["watts"] * (item["hours"] - reduction) * 30 / 1000
		tariff = self.store.setting("tariff")
		self.sim_result.config(text=f"{item['name']} monthly: {before:.2f} → {after:.2f} kWh\nCost: {before*tariff:.2f} → {after*tariff:.2f}\nSavings: {before-after:.2f} kWh and {(before-after)*tariff:.2f} per month")


if __name__ == "__main__":
	EnergyApp().mainloop()
 
