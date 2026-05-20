#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
import tempfile
import webbrowser
import re
import shutil
import ctypes
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# ------------------- Admin Elevation -------------------
def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    if not is_admin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit()

# ------------------- Main GUI Class -------------------
class MdsystemCleaner:
    def __init__(self, root):
        self.root = root
        self.root.title("Mdsystem Cleaner - PC Assistant")
        self.root.geometry("850x650")
        self.root.configure(bg="#2c3e50")
        
        # Style
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook", background="#2c3e50", tabposition='nw')
        style.configure("TNotebook.Tab", background="#34495e", foreground="white", padding=[10,5])
        style.map("TNotebook.Tab", background=[("selected", "#1abc9c")])
        
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self.tab_repair = ttk.Frame(self.notebook)
        self.tab_network = ttk.Frame(self.notebook)
        self.tab_cleanup = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_repair, text="🔧 System Repair")
        self.notebook.add(self.tab_network, text="🌐 Network Tools")
        self.notebook.add(self.tab_cleanup, text="🧹 Disk Cleanup")
        
        # Setup each tab
        self.setup_repair_tab()
        self.setup_network_tab()
        self.setup_cleanup_tab()
        
        # Shared output area (for repair tab only – but we can also show info)
        self.output_text = scrolledtext.ScrolledText(
            self.tab_repair, wrap=tk.WORD, width=90, height=20,
            bg="#ecf0f1", fg="#2c3e50", font=("Consolas", 10)
        )
        self.output_text.pack(pady=10, padx=10, fill='both', expand=True)
        # Color tags
        self.output_text.tag_config("green", foreground="#27ae60")
        self.output_text.tag_config("red", foreground="#e74c3c")
        self.output_text.tag_config("yellow", foreground="#f39c12")
        self.output_text.tag_config("blue", foreground="#2980b9")
        
    # ------------------- Logging to output text -------------------
    def log(self, message, tag=None):
        self.output_text.insert(tk.END, message + "\n", tag)
        self.output_text.see(tk.END)
        self.root.update_idletasks()
    
    def clear_output(self):
        self.output_text.delete(1.0, tk.END)
    
    # ------------------- Repair Tab -------------------
    def setup_repair_tab(self):
        frame = tk.Frame(self.tab_repair, bg="#2c3e50")
        frame.pack(pady=10, padx=10, fill='x')
        
        tk.Button(frame, text="🔋 Run Power Efficiency Report", command=self.run_powercfg,
                  bg="#3498db", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="🔍 Run SFC Scannow", command=self.run_sfc,
                  bg="#9b59b6", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="💊 Run DISM RestoreHealth", command=self.run_dism,
                  bg="#e67e22", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="🗑️ Clear Output", command=self.clear_output,
                  bg="#7f8c8d", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
    
    def run_powercfg(self):
        def task():
            self.log("\n=== Power Efficiency Report ===", "blue")
            self.log("Running powercfg /energy (takes ~60 seconds)...")
            energy_file = os.path.join(tempfile.gettempdir(), "energy_report.html")
            try:
                proc = subprocess.run(["powercfg", "/energy", "/output", energy_file],
                                      capture_output=True, text=True, timeout=120)
                output = proc.stdout + proc.stderr
                # Count errors/warnings
                err_match = re.search(r"(\d+) errors", output, re.I)
                warn_match = re.search(r"(\d+) warnings", output, re.I)
                err_count = int(err_match.group(1)) if err_match else 0
                warn_count = int(warn_match.group(1)) if warn_match else 0
                
                if err_count > 0:
                    self.log(f"⚠️ Errors found: {err_count}", "red")
                elif warn_count > 0:
                    self.log(f"⚠️ Warnings found: {warn_count}", "yellow")
                else:
                    self.log("✅ No energy efficiency problems found.", "green")
                
                if os.path.exists(energy_file):
                    self.log(f"📄 Full report saved: {energy_file}")
                    webbrowser.open(energy_file)
                else:
                    self.log("❌ Report file not created.", "red")
            except Exception as e:
                self.log(f"Error: {e}", "red")
        threading.Thread(target=task, daemon=True).start()
    
    def run_sfc(self):
        def task():
            self.log("\n=== System File Checker ===", "blue")
            self.log("Running sfc /scannow... This may take several minutes.")
            try:
                proc = subprocess.run(["sfc", "/scannow"], capture_output=True, text=True)
                output = proc.stdout + proc.stderr
                if "did not find any integrity violations" in output:
                    self.log("✅ SFC result: No integrity violations found.", "green")
                elif "found corrupt files and successfully repaired them" in output:
                    self.log("🟡 SFC result: Corrupt files found and REPAIRED.", "yellow")
                elif "found corrupt files but was unable to fix" in output:
                    self.log("🔴 SFC result: Corrupt files found but could NOT fix them.", "red")
                else:
                    self.log("⚠️ Unknown SFC result. Showing output:", "yellow")
                    self.log(output[:500], "yellow")
            except Exception as e:
                self.log(f"Error: {e}", "red")
        threading.Thread(target=task, daemon=True).start()
    
    def run_dism(self):
        def task():
            self.log("\n=== DISM RestoreHealth ===", "blue")
            self.log("Running DISM /Online /Cleanup-Image /RestoreHealth ...")
            self.log("This can take 10-15 minutes. Please wait.")
            try:
                proc = subprocess.Popen(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"],
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in proc.stdout:
                    self.log(line.strip(), "blue")
                proc.wait()
                if proc.returncode == 0:
                    self.log("✅ DISM completed successfully.", "green")
                else:
                    self.log("❌ DISM encountered an error.", "red")
            except Exception as e:
                self.log(f"Error: {e}", "red")
        threading.Thread(target=task, daemon=True).start()
    
    # ------------------- Network Tab -------------------
    def setup_network_tab(self):
        frame_top = tk.Frame(self.tab_network, bg="#2c3e50")
        frame_top.pack(pady=10)
        
        btns = [
            ("📡 IPConfig /Release", self.run_ip_release),
            ("🔄 IPConfig /Renew", self.run_ip_renew),
            ("🧹 Flush DNS", self.run_flushdns),
            ("❌ Clear Log", self.clear_network_log)
        ]
        for text, cmd in btns:
            tk.Button(frame_top, text=text, command=cmd,
                      bg="#16a085", fg="white", font=("Arial", 10, "bold"), padx=8).pack(side=tk.LEFT, padx=5)
        
        self.network_log = scrolledtext.ScrolledText(
            self.tab_network, wrap=tk.WORD, width=90, height=25,
            bg="#ecf0f1", fg="#2c3e50", font=("Consolas", 10)
        )
        self.network_log.pack(pady=10, padx=10, fill='both', expand=True)
        # Color tags
        self.network_log.tag_config("green", foreground="#27ae60")
        self.network_log.tag_config("red", foreground="#e74c3c")
        self.network_log.tag_config("yellow", foreground="#f39c12")
    
    def log_network(self, message, tag=None):
        self.network_log.insert(tk.END, message + "\n", tag)
        self.network_log.see(tk.END)
        self.root.update_idletasks()
    
    def clear_network_log(self):
        self.network_log.delete(1.0, tk.END)
    
    def run_ip_release(self):
        self.run_ip_command("ipconfig /release", "Releasing IP address...")
    
    def run_ip_renew(self):
        self.run_ip_command("ipconfig /renew", "Renewing IP address... (may take a while)")
    
    def run_flushdns(self):
        self.run_ip_command("ipconfig /flushdns", "Flushing DNS cache...")
    
    def run_ip_command(self, cmd, msg):
        def task():
            self.log_network(f"\n>>> {msg}", "yellow")
            try:
                proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
                output = proc.stdout + proc.stderr
                if proc.returncode == 0:
                    self.log_network(output.strip(), "green")
                else:
                    self.log_network(output.strip(), "red")
            except Exception as e:
                self.log_network(f"Error: {e}", "red")
        threading.Thread(target=task, daemon=True).start()
    
    # ------------------- Disk Cleanup Tab -------------------
    def setup_cleanup_tab(self):
        frame = tk.Frame(self.tab_cleanup, bg="#2c3e50")
        frame.pack(pady=10)
        
        tk.Button(frame, text="🗑️ Delete Temp Files", command=self.clean_temp,
                  bg="#e67e22", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="🚀 Delete Prefetch", command=self.clean_prefetch,
                  bg="#e67e22", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="📁 Clear Recent Files", command=self.clean_recent,
                  bg="#e67e22", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="♻️ Empty Recycle Bin", command=self.empty_recycle_bin,
                  bg="#e67e22", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        tk.Button(frame, text="🧹 Run All Cleaners", command=self.run_all_cleaners,
                  bg="#c0392b", fg="white", font=("Arial", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=5)
        
        self.cleanup_log = scrolledtext.ScrolledText(
            self.tab_cleanup, wrap=tk.WORD, width=90, height=25,
            bg="#ecf0f1", fg="#2c3e50", font=("Consolas", 10)
        )
        self.cleanup_log.pack(pady=10, padx=10, fill='both', expand=True)
        self.cleanup_log.tag_config("green", foreground="#27ae60")
        self.cleanup_log.tag_config("red", foreground="#e74c3c")
    
    def log_cleanup(self, message, tag=None):
        self.cleanup_log.insert(tk.END, message + "\n", tag)
        self.cleanup_log.see(tk.END)
        self.root.update_idletasks()
    
    def clean_temp(self):
        def task():
            self.log_cleanup("\n=== Cleaning Temporary Files ===", "green")
            paths = [
                os.environ.get('TEMP', ''),
                os.environ.get('TMP', ''),
                r"C:\Windows\Temp"
            ]
            total_freed = 0
            for path in paths:
                if not path or not os.path.exists(path):
                    continue
                self.log_cleanup(f"Scanning: {path}")
                try:
                    for root, dirs, files in os.walk(path):
                        for name in files:
                            try:
                                file_path = os.path.join(root, name)
                                size = os.path.getsize(file_path)
                                os.remove(file_path)
                                total_freed += size
                            except:
                                pass
                except Exception as e:
                    self.log_cleanup(f"Error cleaning {path}: {e}", "red")
            self.log_cleanup(f"✅ Freed {self.format_bytes(total_freed)} from temp files.", "green")
        threading.Thread(target=task, daemon=True).start()
    
    def clean_prefetch(self):
        def task():
            self.log_cleanup("\n=== Cleaning Prefetch Files ===", "green")
            prefetch_path = r"C:\Windows\Prefetch"
            count = 0
            if os.path.exists(prefetch_path):
                for file in Path(prefetch_path).glob("*.pf"):
                    try:
                        file.unlink()
                        count += 1
                    except:
                        pass
                self.log_cleanup(f"✅ Deleted {count} prefetch files.", "green")
            else:
                self.log_cleanup("Prefetch folder not found.", "red")
        threading.Thread(target=task, daemon=True).start()
    
    def clean_recent(self):
        def task():
            self.log_cleanup("\n=== Clearing Recent Files ===", "green")
            recent = os.path.join(os.environ['APPDATA'], r"Microsoft\Windows\Recent")
            if os.path.exists(recent):
                count = 0
                for file in Path(recent).iterdir():
                    try:
                        if file.is_file():
                            file.unlink()
                            count += 1
                    except:
                        pass
                self.log_cleanup(f"✅ Cleared {count} recent items.", "green")
            else:
                self.log_cleanup("Recent folder not found.", "red")
        threading.Thread(target=task, daemon=True).start()
    
    def empty_recycle_bin(self):
        def task():
            self.log_cleanup("\n=== Emptying Recycle Bin ===", "green")
            try:
                # Windows API method
                import ctypes
                ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0)
                self.log_cleanup("✅ Recycle Bin emptied.", "green")
            except:
                self.log_cleanup("❌ Failed to empty Recycle Bin.", "red")
        threading.Thread(target=task, daemon=True).start()
    
    def run_all_cleaners(self):
        self.clean_temp()
        self.clean_prefetch()
        self.clean_recent()
        self.empty_recycle_bin()
    
    @staticmethod
    def format_bytes(size):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"

# ------------------- Entry Point -------------------
if __name__ == "__main__":
    run_as_admin()  # Elevate if not admin
    root = tk.Tk()
    app = MdsystemCleaner(root)
    root.mainloop()