import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3, csv, re
from datetime import datetime

DB_PATH = "hospital.db"
from config import ADMIN_USERNAME,ADMIN_PASSWORD
DOCTOR_DATA = {"Fever": "General Physician", "Cold": "General Physician", "Heart Pain": "Cardiologist",
    "Diabetes": "Endocrinologist", "Skin Allergy": "Dermatologist", "Eye Problem": "Ophthalmologist",
    "Dental Problem": "Dentist", "Headache": "Neurologist", "Stomach Pain": "Gastroenterologist",
    "Joint Pain": "Orthopedic", "Asthma": "Pulmonologist", "Hair Fall": "Dermatologist"}
DOCTOR_NAMES = {"Fever": "Dr. Ananya Sharma", "Cold": "Dr. Ananya Sharma", "Heart Pain": "Dr. Rajesh Kumar",
    "Diabetes": "Dr. Priya Nair", "Skin Allergy": "Dr. Sanjay Verma", "Eye Problem": "Dr. Meera Iyer",
    "Dental Problem": "Dr. Arjun Reddy", "Headache": "Dr. Karthik Menon", "Stomach Pain": "Dr. Kavita Rao",
    "Joint Pain": "Dr. Vikram Singh", "Asthma": "Dr. Neha Gupta", "Hair Fall": "Dr. Sanjay Verma"}
MEDICINE_DATA = {"Fever": "Paracetamol", "Cold": "Cetirizine", "Heart Pain": "Aspirin", "Diabetes": "Metformin",
    "Skin Allergy": "Antihistamine", "Eye Problem": "Eye Drops", "Dental Problem": "Pain Relief Tablets",
    "Headache": "Ibuprofen", "Stomach Pain": "Antacid", "Joint Pain": "Painkiller Gel",
    "Asthma": "Inhaler", "Hair Fall": "Biotin Supplements"}
DISEASES = list(DOCTOR_DATA.keys())
GENDERS = ["Male", "Female", "Other"]
DATE_RE, TIME_RE = re.compile(r"^\d{2}-\d{2}-\d{4}$"), re.compile(r"^(0[1-9]|1[0-2]):[0-5]\d$")
PRIMARY, PRIMARY_DARK, DANGER, SUCCESS, BG = "#2563eb", "#1d4ed8", "#dc2626", "#16a34a", "#f4f6fb"
APPT_SELECT = "SELECT id, patient_name, doctor_name, specialization, appointment_date, appointment_time FROM appointments"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS patients(id INTEGER PRIMARY KEY, name TEXT, age TEXT, gender TEXT, disease TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY, patient_name TEXT, doctor_name TEXT, specialization TEXT, appointment_date TEXT, appointment_time TEXT)")
    try: conn.execute("ALTER TABLE appointments ADD COLUMN specialization TEXT")
    except sqlite3.OperationalError: pass
    for rid, t in conn.execute("SELECT id, appointment_time FROM appointments").fetchall():
        if t and re.match(r"^\d{2}:\d{2}$", t):
            conn.execute("UPDATE appointments SET appointment_time=? WHERE id=?", (datetime.strptime(t, "%H:%M").strftime("%I:%M %p"), rid))
    conn.commit()
    return conn
conn = get_connection(); cursor = conn.cursor()
def styled_button(parent, text, command, bg=PRIMARY, fg="white"):
    return tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=PRIMARY_DARK,
        activeforeground="white", relief="flat", padx=12, pady=6, font=("Segoe UI", 10, "bold"), cursor="hand2")
def labeled_entry(parent, label, row, col=0, width=22, **kwargs):
    tk.Label(parent, text=label, bg=BG, font=("Segoe UI", 9)).grid(row=row, column=col, sticky="w", padx=8, pady=(6, 0))
    entry = tk.Entry(parent, width=width, **kwargs); entry.grid(row=row + 1, column=col, sticky="w", padx=8, pady=(0, 4))
    return entry
def labeled_combo(parent, label, row, values, col=0, width=20, state="readonly"):
    tk.Label(parent, text=label, bg=BG, font=("Segoe UI", 9)).grid(row=row, column=col, sticky="w", padx=8, pady=(6, 0))
    combo = ttk.Combobox(parent, values=values, width=width - 2, state=state); combo.grid(row=row + 1, column=col, sticky="w", padx=8, pady=(0, 4))
    return combo
def open_hospital():
    login_window.destroy()
    root = tk.Tk(); root.title("Hospital Management System"); root.geometry("1050x680"); root.configure(bg=BG); root.minsize(900, 600)
    style = ttk.Style()
    try: style.theme_use("clam")
    except tk.TclError: pass
    style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
    style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
    style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(14, 8))
    status_var = tk.StringVar(value="Ready")
    menubar = tk.Menu(root)
    file_menu = tk.Menu(menubar, tearoff=0)
    file_menu.add_command(label="Export Patients to CSV", command=lambda: export_csv("patients"))
    file_menu.add_command(label="Export Appointments to CSV", command=lambda: export_csv("appointments"))
    file_menu.add_separator(); file_menu.add_command(label="Exit", command=root.destroy)
    menubar.add_cascade(label="File", menu=file_menu)
    help_menu = tk.Menu(menubar, tearoff=0)
    help_menu.add_command(label="About", command=lambda: messagebox.showinfo("About", "Hospital Management System\nBuilt with Python, Tkinter & SQLite."))
    menubar.add_cascade(label="Help", menu=help_menu); root.config(menu=menubar)
    notebook = ttk.Notebook(root); notebook.pack(fill="both", expand=True, padx=10, pady=(10, 0))
    dashboard_tab, patient_tab, appt_tab = tk.Frame(notebook, bg=BG), tk.Frame(notebook, bg=BG), tk.Frame(notebook, bg=BG)
    notebook.add(dashboard_tab, text="  Dashboard  "); notebook.add(patient_tab, text="  Patient Management  "); notebook.add(appt_tab, text="  Appointment Booking  ")
    status_bar = tk.Label(root, textvariable=status_var, bd=1, relief="sunken", anchor="w", bg="#e5e7eb", font=("Segoe UI", 9))
    status_bar.pack(side="bottom", fill="x")
    def set_status(msg): status_var.set(msg)
    # DASHBOARD
    tk.Label(dashboard_tab, text="Hospital Overview", font=("Segoe UI", 16, "bold"), bg=BG, fg="#111827").pack(anchor="w", padx=20, pady=(20, 10))
    cards_frame = tk.Frame(dashboard_tab, bg=BG); cards_frame.pack(fill="x", padx=20)
    card_vars = {"patients": tk.StringVar(value="0"), "appointments": tk.StringVar(value="0"),
                 "today": tk.StringVar(value="0"), "top_disease": tk.StringVar(value="-")}
    def make_card(parent, title, var, color):
        card = tk.Frame(parent, bg=color, width=220, height=100); card.pack_propagate(False)
        tk.Label(card, text=title, bg=color, fg="white", font=("Segoe UI", 10)).pack(anchor="w", padx=14, pady=(12, 0))
        tk.Label(card, textvariable=var, bg=color, fg="white", font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=14)
        return card
    make_card(cards_frame, "Total Patients", card_vars["patients"], PRIMARY).grid(row=0, column=0, padx=(0, 12), pady=6)
    make_card(cards_frame, "Total Appointments", card_vars["appointments"], SUCCESS).grid(row=0, column=1, padx=12, pady=6)
    make_card(cards_frame, "Today's Appointments", card_vars["today"], "#f59e0b").grid(row=0, column=2, padx=12, pady=6)
    make_card(cards_frame, "Most Common Disease", card_vars["top_disease"], "#7c3aed").grid(row=0, column=3, padx=(12, 0), pady=6)
    styled_button(dashboard_tab, "Refresh Stats", lambda: refresh_dashboard()).pack(anchor="w", padx=20, pady=16)
    def refresh_dashboard():
        cursor.execute("SELECT COUNT(*) FROM patients"); card_vars["patients"].set(cursor.fetchone()[0])
        cursor.execute("SELECT COUNT(*) FROM appointments"); card_vars["appointments"].set(cursor.fetchone()[0])
        today = datetime.now().strftime("%d-%m-%Y")
        cursor.execute("SELECT COUNT(*) FROM appointments WHERE appointment_date=?", (today,)); card_vars["today"].set(cursor.fetchone()[0])
        cursor.execute("SELECT disease, COUNT(*) c FROM patients GROUP BY disease ORDER BY c DESC LIMIT 1")
        row = cursor.fetchone(); card_vars["top_disease"].set(row[0] if row else "-")
        set_status("Dashboard refreshed")
    # PATIENT MANAGEMENT
    patient_tab.columnconfigure(0, weight=0); patient_tab.columnconfigure(1, weight=1)
    form_frame = tk.LabelFrame(patient_tab, text="Patient Details", bg=BG, font=("Segoe UI", 10, "bold"), padx=6, pady=6)
    form_frame.grid(row=0, column=0, sticky="n", padx=12, pady=12)
    entry_update_id = labeled_entry(form_frame, "Patient ID (for load/update)", 0)
    entry_name = labeled_entry(form_frame, "Patient Name", 2)
    entry_age = labeled_entry(form_frame, "Age", 4)
    entry_gender = labeled_combo(form_frame, "Gender", 6, GENDERS)
    entry_disease = labeled_combo(form_frame, "Disease", 8, DISEASES)
    reco_frame = tk.LabelFrame(form_frame, text="AI Recommendation", bg=BG, font=("Segoe UI", 9, "bold"))
    reco_frame.grid(row=10, column=0, sticky="we", padx=8, pady=(10, 4))
    reco_doctor_var, reco_medicine_var = tk.StringVar(value="Doctor: -"), tk.StringVar(value="Medicine: -")
    tk.Label(reco_frame, textvariable=reco_doctor_var, bg=BG, font=("Segoe UI", 9)).pack(anchor="w", padx=8, pady=2)
    tk.Label(reco_frame, textvariable=reco_medicine_var, bg=BG, font=("Segoe UI", 9)).pack(anchor="w", padx=8, pady=(0, 6))
    emergency_label = tk.Label(form_frame, text="", bg=BG, fg=DANGER, font=("Segoe UI", 9, "bold"), wraplength=200)
    emergency_label.grid(row=11, column=0, sticky="w", padx=8)
    def on_disease_selected(event=None):
        disease = entry_disease.get()
        reco_doctor_var.set(f"Doctor: {DOCTOR_NAMES.get(disease, 'Dr. On Duty')} ({DOCTOR_DATA.get(disease, 'General Physician')})")
        reco_medicine_var.set(f"Medicine: {MEDICINE_DATA.get(disease, 'Consult Doctor')}")
        emergency_label.config(text="\u26a0 Emergency Case! Consult Doctor Immediately" if disease == "Heart Pain" else "")
    entry_disease.bind("<<ComboboxSelected>>", on_disease_selected)
    btn_frame = tk.Frame(form_frame, bg=BG); btn_frame.grid(row=12, column=0, sticky="we", pady=8)
    styled_button(btn_frame, "Add Patient", lambda: add_patient()).pack(fill="x", pady=2)
    styled_button(btn_frame, "Load Patient", lambda: load_patient(), bg="#6b7280").pack(fill="x", pady=2)
    styled_button(btn_frame, "Update Patient", lambda: update_patient()).pack(fill="x", pady=2)
    styled_button(btn_frame, "Delete Patient", lambda: delete_patient(), bg=DANGER).pack(fill="x", pady=2)
    styled_button(btn_frame, "Clear Form", lambda: clear_patient_form(), bg="#9ca3af").pack(fill="x", pady=2)
    records_panel = tk.Frame(patient_tab, bg=BG); records_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 12), pady=12)
    patient_tab.rowconfigure(0, weight=1)
    search_frame = tk.Frame(records_panel, bg=BG); search_frame.pack(fill="x", pady=(0, 6))
    tk.Label(search_frame, text="Search:", bg=BG).pack(side="left")
    patient_search_var = tk.StringVar()
    tk.Entry(search_frame, textvariable=patient_search_var, width=30).pack(side="left", padx=6)
    styled_button(search_frame, "Search", lambda: show_patients()).pack(side="left", padx=4)
    styled_button(search_frame, "Show All", lambda: (patient_search_var.set(""), show_patients()), bg="#6b7280").pack(side="left")
    columns = ("id", "name", "age", "gender", "disease")
    patient_tree = ttk.Treeview(records_panel, columns=columns, show="headings", height=18)
    for col, w in zip(columns, (50, 180, 60, 90, 150)):
        patient_tree.heading(col, text=col.capitalize()); patient_tree.column(col, width=w, anchor="w")
    patient_tree.pack(fill="both", expand=True)
    tree_scroll = ttk.Scrollbar(records_panel, orient="vertical", command=patient_tree.yview)
    patient_tree.configure(yscroll=tree_scroll.set); tree_scroll.pack(side="right", fill="y")
    def on_patient_row_select(event=None):
        selected = patient_tree.selection()
        if not selected: return
        values = patient_tree.item(selected[0], "values")
        for e, v in ((entry_update_id, values[0]), (entry_name, values[1]), (entry_age, values[2])):
            e.delete(0, tk.END); e.insert(0, v)
        entry_gender.set(values[3]); entry_disease.set(values[4]); on_disease_selected()
    patient_tree.bind("<<TreeviewSelect>>", on_patient_row_select)
    def clear_patient_form():
        for e in (entry_update_id, entry_name, entry_age): e.delete(0, tk.END)
        entry_gender.set(""); entry_disease.set("")
        reco_doctor_var.set("Doctor: -"); reco_medicine_var.set("Medicine: -"); emergency_label.config(text="")
    def validate_patient_fields(require_all=True):
        name, age = entry_name.get().strip(), entry_age.get().strip()
        gender, disease = entry_gender.get().strip(), entry_disease.get().strip()
        if require_all and not all([name, age, gender, disease]):
            messagebox.showerror("Error", "Please fill all fields"); return None
        if age and not age.isdigit():
            messagebox.showerror("Error", "Age must be a number"); return None
        if age and not (0 < int(age) <= 130):
            messagebox.showerror("Error", "Enter a realistic age"); return None
        return name, age, gender, disease
    def add_patient():
        vals = validate_patient_fields()
        if vals is None: return
        name, age, gender, disease = vals
        cursor.execute("INSERT INTO patients(name,age,gender,disease) VALUES(?,?,?,?)", vals); conn.commit()
        doctor_name, specialist = DOCTOR_NAMES.get(disease, "Dr. On Duty"), DOCTOR_DATA.get(disease, "General Physician")
        summary = (f"Patient Added Successfully\n\nName: {name}\nRecommended Doctor: {doctor_name} ({specialist})\n"
                   f"Recommended Medicine: {MEDICINE_DATA.get(disease, 'Consult Doctor')}")
        if disease == "Heart Pain": summary += "\n\n\u26a0 Emergency Case! Consult Doctor Immediately"
        messagebox.showinfo("Patient Added", summary); set_status(f"Added patient: {name}")
        clear_patient_form(); show_patients(); refresh_dashboard()
    def load_patient():
        patient_id = entry_update_id.get().strip()
        if not patient_id: messagebox.showerror("Error", "Enter Patient ID"); return
        cursor.execute("SELECT * FROM patients WHERE id=?", (patient_id,)); row = cursor.fetchone()
        if row:
            entry_name.delete(0, tk.END); entry_name.insert(0, row[1])
            entry_age.delete(0, tk.END); entry_age.insert(0, row[2])
            entry_gender.set(row[3]); entry_disease.set(row[4]); on_disease_selected()
            set_status(f"Loaded patient #{patient_id}")
        else: messagebox.showerror("Error", "Patient not found")
    def update_patient():
        patient_id = entry_update_id.get().strip()
        if not patient_id: messagebox.showerror("Error", "Enter Patient ID"); return
        vals = validate_patient_fields()
        if vals is None: return
        name, age, gender, disease = vals
        cursor.execute("UPDATE patients SET name=?, age=?, gender=?, disease=? WHERE id=?", (name, age, gender, disease, patient_id))
        conn.commit()
        if cursor.rowcount == 0: messagebox.showerror("Error", "Patient ID not found")
        else:
            messagebox.showinfo("Success", "Patient Updated Successfully")
            set_status(f"Updated patient #{patient_id}"); show_patients(); refresh_dashboard()
    def delete_patient():
        patient_id = entry_update_id.get().strip()
        if not patient_id: messagebox.showerror("Error", "Enter Patient ID (load a row first)"); return
        if not messagebox.askyesno("Confirm Delete", f"Delete patient #{patient_id}?"): return
        try:
            cursor.execute("DELETE FROM patients WHERE id=?", (patient_id,))
            if cursor.rowcount == 0: messagebox.showerror("Error", "Patient ID not found")
            else:
                conn.commit(); messagebox.showinfo("Success", "Patient Deleted Successfully")
                set_status(f"Deleted patient #{patient_id}")
            clear_patient_form(); show_patients(); refresh_dashboard()
        except Exception as e: messagebox.showerror("Database Error", str(e))
    def show_patients():
        for row in patient_tree.get_children(): patient_tree.delete(row)
        query = patient_search_var.get().strip()
        if query:
            like = f"%{query}%"
            rows = cursor.execute("SELECT * FROM patients WHERE name LIKE ? OR disease LIKE ?", (like, like))
        else: rows = cursor.execute("SELECT * FROM patients")
        for r in rows: patient_tree.insert("", tk.END, values=r)
    # APPOINTMENT BOOKING
    appt_tab.columnconfigure(1, weight=1)
    appt_form = tk.LabelFrame(appt_tab, text="Book / Manage Appointment", bg=BG, font=("Segoe UI", 10, "bold"), padx=6, pady=6)
    appt_form.grid(row=0, column=0, sticky="n", padx=12, pady=12)
    ep = labeled_entry(appt_form, "Patient Name", 0)
    edis = labeled_combo(appt_form, "Disease", 2, DISEASES)
    doctor_var = tk.StringVar(value="Doctor: -")
    tk.Label(appt_form, textvariable=doctor_var, bg=BG, font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="w", padx=8, pady=(4, 8))
    eda = labeled_entry(appt_form, "Date (DD-MM-YYYY)", 5)
    et = labeled_entry(appt_form, "Time (HH:MM)", 7, width=10)
    ampm = labeled_combo(appt_form, "AM/PM", 7, ["AM", "PM"], col=1, width=8)
    ampm.set("AM")
    entry_appointment_id = labeled_entry(appt_form, "Appointment ID (cancel)", 9)
    def on_appt_disease_selected(event=None):
        disease = edis.get()
        doctor_var.set(f"Doctor: {DOCTOR_NAMES.get(disease, 'Dr. On Duty')} ({DOCTOR_DATA.get(disease, 'General Physician')})")
    edis.bind("<<ComboboxSelected>>", on_appt_disease_selected)
    appt_btn_frame = tk.Frame(appt_form, bg=BG); appt_btn_frame.grid(row=11, column=0, sticky="we", pady=8)
    styled_button(appt_btn_frame, "Book Appointment", lambda: book()).pack(fill="x", pady=2)
    styled_button(appt_btn_frame, "Cancel Appointment", lambda: cancel_appointment(), bg=DANGER).pack(fill="x", pady=2)
    styled_button(appt_btn_frame, "Today's Appointments", lambda: today_appointments(), bg="#f59e0b").pack(fill="x", pady=2)
    styled_button(appt_btn_frame, "Clear Form", lambda: clear_appt_form(), bg="#9ca3af").pack(fill="x", pady=2)
    appt_records_panel = tk.Frame(appt_tab, bg=BG); appt_records_panel.grid(row=0, column=1, sticky="nsew", padx=(0, 12), pady=12)
    appt_tab.rowconfigure(0, weight=1)
    appt_search_frame = tk.Frame(appt_records_panel, bg=BG); appt_search_frame.pack(fill="x", pady=(0, 6))
    tk.Label(appt_search_frame, text="Search:", bg=BG).pack(side="left")
    appt_search_var = tk.StringVar()
    tk.Entry(appt_search_frame, textvariable=appt_search_var, width=30).pack(side="left", padx=6)
    styled_button(appt_search_frame, "Search", lambda: view()).pack(side="left", padx=4)
    styled_button(appt_search_frame, "Show All", lambda: (appt_search_var.set(""), view()), bg="#6b7280").pack(side="left")
    appt_columns = ("id", "patient", "doctor", "specialist", "date", "time")
    appt_tree = ttk.Treeview(appt_records_panel, columns=appt_columns, show="headings", height=16)
    for col, w in zip(appt_columns, (50, 150, 150, 130, 100, 80)):
        appt_tree.heading(col, text=col.capitalize()); appt_tree.column(col, width=w, anchor="w")
    appt_tree.pack(fill="both", expand=True)
    appt_scroll = ttk.Scrollbar(appt_records_panel, orient="vertical", command=appt_tree.yview)
    appt_tree.configure(yscroll=appt_scroll.set); appt_scroll.pack(side="right", fill="y")
    count_label = tk.Label(appt_records_panel, text="Total Appointments: 0", font=("Segoe UI", 10, "bold"), bg=BG)
    count_label.pack(anchor="w", pady=(6, 0))
    def on_appt_row_select(event=None):
        selected = appt_tree.selection()
        if not selected: return
        entry_appointment_id.delete(0, tk.END); entry_appointment_id.insert(0, appt_tree.item(selected[0], "values")[0])
    appt_tree.bind("<<TreeviewSelect>>", on_appt_row_select)
    def clear_appt_form():
        for e in (ep, eda, et, entry_appointment_id): e.delete(0, tk.END)
        edis.set(""); doctor_var.set("Doctor: -"); ampm.set("AM")
    def validate_appt_fields():
        name, disease = ep.get().strip(), edis.get().strip()
        date, time_, period = eda.get().strip(), et.get().strip(), ampm.get().strip()
        if not all([name, disease, date, time_, period]): messagebox.showerror("Error", "Fill all fields"); return None
        if not DATE_RE.match(date): messagebox.showerror("Error", "Date must be in DD-MM-YYYY format"); return None
        if not TIME_RE.match(time_): messagebox.showerror("Error", "Time must be in HH:MM format (01-12)"); return None
        try: datetime.strptime(date, "%d-%m-%Y")
        except ValueError: messagebox.showerror("Error", "That date does not exist"); return None
        return name, disease, date, f"{time_} {period}"
    def book():
        vals = validate_appt_fields()
        if vals is None: return
        name, disease, date, time_ = vals
        doctor_name, specialist = DOCTOR_NAMES.get(disease, "Dr. On Duty"), DOCTOR_DATA.get(disease, "General Physician")
        cursor.execute("INSERT INTO appointments(patient_name,doctor_name,specialization,appointment_date,appointment_time) VALUES(?,?,?,?,?)",
                        (name, doctor_name, specialist, date, time_))
        conn.commit()
        messagebox.showinfo("Appointment Confirmed", f"Patient: {name}\nDoctor: {doctor_name} ({specialist})\nDate: {date}\nTime: {time_}\n\nAppointment Booked Successfully")
        set_status(f"Booked appointment for {name} with {doctor_name}")
        clear_appt_form(); view(); appointment_count(); refresh_dashboard()
    def cancel_appointment():
        appointment_id = entry_appointment_id.get().strip()
        if not appointment_id: messagebox.showerror("Error", "Enter Appointment ID (or select a row)"); return
        if not messagebox.askyesno("Confirm Cancel", f"Cancel appointment #{appointment_id}?"): return
        cursor.execute("DELETE FROM appointments WHERE id=?", (appointment_id,))
        if cursor.rowcount == 0: messagebox.showerror("Error", "Appointment ID not found")
        else:
            conn.commit(); messagebox.showinfo("Success", "Appointment Cancelled Successfully")
            set_status(f"Cancelled appointment #{appointment_id}")
        clear_appt_form(); view(); appointment_count(); refresh_dashboard()
    def today_appointments():
        today = datetime.now().strftime("%d-%m-%Y")
        for row in appt_tree.get_children(): appt_tree.delete(row)
        rows = cursor.execute(APPT_SELECT + " WHERE appointment_date=?", (today,)).fetchall()
        if rows:
            for r in rows: appt_tree.insert("", tk.END, values=r)
            set_status(f"Showing {len(rows)} appointment(s) for today")
        else: set_status("No appointments today")
    def view():
        for row in appt_tree.get_children(): appt_tree.delete(row)
        query = appt_search_var.get().strip()
        if query:
            like = f"%{query}%"
            rows = cursor.execute(APPT_SELECT + " WHERE patient_name LIKE ? OR doctor_name LIKE ?", (like, like))
        else: rows = cursor.execute(APPT_SELECT)
        for r in rows: appt_tree.insert("", tk.END, values=r)
    def appointment_count():
        cursor.execute("SELECT COUNT(*) FROM appointments")
        count_label.config(text=f"Total Appointments: {cursor.fetchone()[0]}")
    def export_csv(kind):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")], initialfile=f"{kind}.csv")
        if not path: return
        if kind == "patients":
            header, rows = ["id", "name", "age", "gender", "disease"], cursor.execute("SELECT * FROM patients").fetchall()
        else:
            header = ["id", "patient_name", "doctor_name", "specialization", "appointment_date", "appointment_time"]
            rows = cursor.execute(APPT_SELECT).fetchall()
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f); writer.writerow(header); writer.writerows(rows)
        messagebox.showinfo("Export Complete", f"Saved to {path}"); set_status(f"Exported {kind} to CSV")
    show_patients(); view(); appointment_count(); refresh_dashboard()
    def on_close(): conn.close(); root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()
def login():
    if ue.get() == ADMIN_USERNAME and pe.get() == ADMIN_PASSWORD: open_hospital()
    else: messagebox.showerror("Login", "Invalid credentials")
login_window = tk.Tk()
login_window.title("Admin Login"); login_window.geometry("340x260"); login_window.configure(bg=BG); login_window.resizable(False, False)
tk.Label(login_window, text="Hospital Management System", font=("Segoe UI", 13, "bold"), bg=BG, wraplength=280, justify="center").pack(pady=(20, 4))
tk.Label(login_window, text="Admin Login", font=("Segoe UI", 10), bg=BG, fg="#4b5563").pack(pady=(0, 16))
tk.Label(login_window, text="Username", bg=BG).pack()
ue = tk.Entry(login_window, width=28); ue.pack(pady=(0, 8)); ue.focus_set()
tk.Label(login_window, text="Password", bg=BG).pack()
pe = tk.Entry(login_window, show="*", width=28); pe.pack(pady=(0, 16)); pe.bind("<Return>", lambda e: login())
styled_button(login_window, "Login", login).pack(ipadx=20)
login_window.mainloop()
