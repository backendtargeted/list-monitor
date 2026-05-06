import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import csv
import re

class VicidialCockpit:
    def __init__(self, root):
        self.root = root
        self.root.title("Vicidial Manager's Cockpit v2.0")
        self.root.geometry("1000x700")
        
        self.list_data = []
        self.agent_wait_avg = 0
        
        self.setup_ui()

    def setup_ui(self):
        # Tabs Container
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True)

        # TAB 1: UPLOAD & DASHBOARD
        self.tab_dash = ttk.Frame(self.tabs)
        self.tabs.add(self.tab_dash, text=" 🚀 Dashboard ")
        
        upload_frame = tk.LabelFrame(self.tab_dash, text=" Step 1: Upload Reports ", padx=10, pady=10)
        upload_frame.pack(fill="x", padx=20, pady=10)

        tk.Button(upload_frame, text="1. Load List Stats CSV", command=self.load_list_stats, bg="#2196F3", fg="white").grid(row=0, column=0, padx=5)
        tk.Button(upload_frame, text="2. Load Agent Performance CSV", command=self.load_agent_stats, bg="#4CAF50", fg="white").grid(row=0, column=1, padx=5)
        
        self.lbl_summary = tk.Label(self.tab_dash, text="Upload files to see optimization plan.", font=("Arial", 12, "bold"), fg="darkblue")
        self.lbl_summary.pack(pady=10)

        # Analysis Console
        self.console = tk.Text(self.tab_dash, height=15, bg="#f4f4f4", font=("Courier", 10))
        self.console.pack(fill="both", expand=True, padx=20, pady=10)

        # TAB 2: LIST DETAILS
        self.tab_lists = ttk.Frame(self.tabs)
        self.tabs.add(self.tab_lists, text=" 📊 List Analysis ")
        self.tree_lists = ttk.Treeview(self.tab_lists, columns=("ID", "Name", "Rate", "Status", "Fix"), show="headings")
        self.tree_lists.heading("ID", text="List ID"); self.tree_lists.heading("Name", text="Name")
        self.tree_lists.heading("Rate", text="Answer %"); self.tree_lists.heading("Status", text="Status")
        self.tree_lists.heading("Fix", text="Recommendation")
        self.tree_lists.pack(fill="both", expand=True, padx=10, pady=10)

    def load_list_stats(self):
        path = filedialog.askopenfilename()
        if not path: return
        self.list_data = []
        current = None
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if '"LIST ID:' in line:
                    p = [i.strip('"') for i in line.split('","')]
                    current = {'id': p[0].replace('LIST ID: ', ''), 'name': p[1], 'active': p[2] == 'ACTIVE', 'rate': 0.0}
                    self.list_data.append(current)
                elif current and '"Human Answer:"' in line:
                    rate_str = line.split('","')[2].replace('"', '').replace('%', '')
                    current['rate'] = float(rate_str) if rate_str.strip() else 0.0
        self.refresh_list_tab()
        self.log("✅ List Stats loaded.")

    def load_agent_stats(self):
        path = filedialog.askopenfilename()
        if not path: return
        waits = []
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) > 9 and ":" in row[9]: # WAITAVG column
                    time_parts = row[9].split(":")
                    if len(time_parts) == 3:
                        sec = int(time_parts[1])*60 + int(time_parts[2])
                        waits.append(sec)
        if waits:
            self.agent_wait_avg = sum(waits) / len(waits)
            self.log(f"✅ Agent Performance loaded. Avg Wait: {self.agent_wait_avg:.1f}s")
            self.run_optimization_logic()

    def run_optimization_logic(self):
        self.console.delete('1.0', tk.END)
        self.log("--- SYSTEM OPTIMIZATION PLAN ---")
        
        # Scenario 1: High Wait Time
        if self.agent_wait_avg > 15:
            self.log(f"CRITICAL: Avg Wait Time is {self.agent_wait_avg:.1f}s (Target < 15s).")
            
            toxic_lists = [l for l in self.list_data if l['active'] and l['rate'] < 1.0]
            if toxic_lists:
                self.log(f"CAUSE: You have {len(toxic_lists)} active lists with < 1% answer rate.")
                for l in toxic_lists:
                    self.log(f"ACTION: DEACTIVATE List {l['id']} ({l['name']}) immediately.")
            
            self.log("ACTION: Increase Campaign 'Max Adapt Dial Level' by 1.0.")
            self.log("ACTION: Check 'Lead Recycle' delay. Ensure NA is set to 7200s.")
        else:
            self.log("HEALTHY: Wait times are within targets. No drastic changes needed.")

    def refresh_list_tab(self):
        for i in self.tree_lists.get_children(): self.tree_lists.delete(i)
        for l in self.list_data:
            rec = "Keep" if l['rate'] > 1.0 else "⚠️ DEACTIVATE"
            self.tree_lists.insert("", "end", values=(l['id'], l['name'], f"{l['rate']}%", "ACTIVE" if l['active'] else "INACTIVE", rec))

    def log(self, msg):
        self.console.insert(tk.END, msg + "\n")
        self.console.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk(); app = VicidialCockpit(root); root.mainloop()
