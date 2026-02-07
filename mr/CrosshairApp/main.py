import customtkinter as ctk
import subprocess
import json
import os
import time
import shutil
from tkinter import filedialog, messagebox
from datetime import datetime

# -----------------------------
# Paths / storage helpers
# -----------------------------
SETTINGS_FILE = "settings.json"
SERVERS_FILE = "servers.json"

def load_json(path, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return json.load(f)
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8", errors="ignore") as f:
        json.dump(data, f, indent=4)

settings = load_json(SETTINGS_FILE, {
    "fivem_path": "",
    "fivem_data_path": ""
})
servers = load_json(SERVERS_FILE, [])

def save_settings():
    save_json(SETTINGS_FILE, settings)

def save_servers():
    save_json(SERVERS_FILE, servers)

# -----------------------------
# FiveM helpers
# -----------------------------
def open_fivem_app():
    fivem_path = settings.get("fivem_path", "")
    if not os.path.exists(fivem_path):
        messagebox.showerror("Error", "FiveM path not set or invalid in Settings.")
        return
    try:
        subprocess.Popen([fivem_path])
    except Exception as e:
        messagebox.showerror("Error", f"Failed to open FiveM:\n{e}")

def connect_to_server(ip_or_code, port=None):
    raw = ip_or_code.strip()
    if not raw:
        messagebox.showerror("Error", "Please enter an IP, hostname, or join code.")
        return

    # Join code / cfx.re handling
    if "cfx.re/join/" in raw:
        code = raw.split("cfx.re/join/")[1].replace("/", "").replace("\\", "")
        url = f"fivem://connect/cfx.re/join-{code}"
    elif len(raw) == 6 and raw.isalnum() and (port is None or port == ""):
        url = f"fivem://connect/cfx.re/join-{raw}"
    else:
        if port is None or port == "":
            port = "30120"
        url = f"fivem://connect/{raw}:{port}"

    try:
        subprocess.Popen(["cmd", "/c", "start", url])
    except Exception as e:
        messagebox.showerror("Error", f"Failed to send connect URL:\n{e}")

# -----------------------------
# IP getter (from CitizenFX log)
# -----------------------------
def get_last_server_ip():
    data_path = settings.get("fivem_data_path", "")
    if not data_path or not os.path.exists(data_path):
        messagebox.showerror(
            "Error",
            "FiveM data path not set or invalid.\nSet it in Settings (FiveM.app folder)."
        )
        return None

    log_dir = os.path.join(data_path, "logs")
    log_file = os.path.join(log_dir, "CitizenFX.log")

    if not os.path.exists(log_file):
        messagebox.showerror("Error", "CitizenFX.log not found. Join a server first.")
        return None

    last_ip = None
    try:
        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                # Typical line: "Connecting to 123.45.67.89:30120"
                if "Connecting to" in line and ":" in line:
                    parts = line.split("Connecting to", 1)[1].strip()
                    last_ip = parts  # e.g. "123.45.67.89:30120"
    except Exception as e:
        messagebox.showerror("Error", f"Failed to read log:\n{e}")
        return None

    if not last_ip:
        messagebox.showinfo("Info", "No recent server connection found in log.")
        return None

    return last_ip

# -----------------------------
# Resource dumper (client cache)
# -----------------------------
def dump_client_resources():
    data_path = settings.get("fivem_data_path", "")
    if not data_path or not os.path.exists(data_path):
        messagebox.showerror(
            "Error",
            "FiveM data path not set or invalid.\nSet it in Settings (FiveM.app folder)."
        )
        return

    cache_root = os.path.join(data_path, "data", "cache")
    if not os.path.exists(cache_root):
        messagebox.showerror("Error", "Cache folder not found under FiveM data path.")
        return

    # We'll dump from these subfolders if they exist
    subfolders = ["subprocess", "priv", "browser"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dump_root = os.path.join(os.getcwd(), "dumps", f"client_cache_{timestamp}")

    try:
        os.makedirs(dump_root, exist_ok=True)
        for sub in subfolders:
            src = os.path.join(cache_root, sub)
            if os.path.exists(src):
                dst = os.path.join(dump_root, sub)
                shutil.copytree(src, dst, dirs_exist_ok=True)
        messagebox.showinfo("Dump Complete", f"Resources dumped to:\n{dump_root}")
    except Exception as e:
        messagebox.showerror("Error", f"Failed to dump resources:\n{e}")

# -----------------------------
# UI setup
# -----------------------------
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("FiveM Connector")
app.geometry("1000x600")

sidebar = ctk.CTkFrame(app, width=200, corner_radius=0)
sidebar.pack(side="left", fill="y")

main = ctk.CTkFrame(app)
main.pack(side="left", fill="both", expand=True, padx=20, pady=20)

# -----------------------------
# Screen builders
# -----------------------------
def clear_main():
    for w in main.winfo_children():
        w.destroy()

def show_home():
    clear_main()

    header = ctk.CTkLabel(main, text="Connect to a FiveM Server", font=("Segoe UI", 22, "bold"))
    header.pack(pady=10)

    ip_entry = ctk.CTkEntry(main, placeholder_text="Server IP / Host / Join Code (e.g. 123.45.67.89 or vzxdre)")
    ip_entry.pack(pady=10, fill="x")

    port_entry = ctk.CTkEntry(main, placeholder_text="Port (leave empty for join codes)")
    port_entry.pack(pady=10, fill="x")

    # Open FiveM button
    open_btn = ctk.CTkButton(main, text="Open FiveM", command=open_fivem_app)
    open_btn.pack(pady=10)

    def connect_now():
        ip_or_code = ip_entry.get()
        port = port_entry.get().strip()
        if port == "":
            port = None
        connect_to_server(ip_or_code, port)

    connect_btn = ctk.CTkButton(main, text="Connect", command=connect_now)
    connect_btn.pack(pady=10)

    # Save server with custom name
    name_entry = ctk.CTkEntry(main, placeholder_text="Saved server name (optional)")
    name_entry.pack(pady=10, fill="x")

    def save_server():
        ip_or_code = ip_entry.get().strip()
        port = port_entry.get().strip()
        name = name_entry.get().strip()

        if not ip_or_code:
            messagebox.showerror("Error", "Enter an IP / host / join code first.")
            return

        if not name:
            # default name
            name = ip_or_code if not port else f"{ip_or_code}:{port}"

        port_val = port if port else None

        servers.append({
            "name": name,
            "ip": ip_or_code,
            "port": port_val
        })
        save_servers()
        messagebox.showinfo("Saved", f"Server '{name}' saved.")

    save_btn = ctk.CTkButton(main, text="Save Server", command=save_server)
    save_btn.pack(pady=10)

def show_saved():
    clear_main()

    list_label = ctk.CTkLabel(main, text="Saved Servers", font=("Segoe UI", 18))
    list_label.pack(pady=10)

    frame = ctk.CTkScrollableFrame(main, height=450)
    frame.pack(fill="both", expand=True)

    def refresh():
        for w in frame.winfo_children():
            w.destroy()

        for s in servers:
            row = ctk.CTkFrame(frame)
            row.pack(fill="x", pady=5)

            label = ctk.CTkLabel(row, text=f"{s['name']}  ({s['ip']}{':' + s['port'] if s['port'] else ''})")
            label.pack(side="left", padx=10)

            def connect_closure(ip=s["ip"], port=s["port"]):
                connect_to_server(ip, port)

            c_btn = ctk.CTkButton(row, text="Connect", width=80, command=connect_closure)
            c_btn.pack(side="right", padx=5)

            def delete_closure(server=s):
                servers.remove(server)
                save_servers()
                refresh()

            d_btn = ctk.CTkButton(row, text="Delete", width=80, fg_color="red", command=delete_closure)
            d_btn.pack(side="right", padx=5)

    refresh()

def show_tools():
    clear_main()

    header = ctk.CTkLabel(main, text="Tools", font=("Segoe UI", 22, "bold"))
    header.pack(pady=10)

    # IP getter section
    ip_frame = ctk.CTkFrame(main)
    ip_frame.pack(fill="x", pady=10)

    ip_label = ctk.CTkLabel(ip_frame, text="Server IP Getter (from CitizenFX.log)", font=("Segoe UI", 16, "bold"))
    ip_label.pack(pady=5)

    result_entry = ctk.CTkEntry(ip_frame, placeholder_text="Last server IP:port will appear here")
    result_entry.pack(pady=5, fill="x")

    def fetch_ip():
        last = get_last_server_ip()
        if last:
            result_entry.delete(0, "end")
            result_entry.insert(0, last)

    fetch_btn = ctk.CTkButton(ip_frame, text="Get Last Server IP", command=fetch_ip)
    fetch_btn.pack(pady=5)

    def save_from_ip():
        val = result_entry.get().strip()
        if not val:
            messagebox.showerror("Error", "No IP:port to save.")
            return

        # Split IP:port
        if ":" in val:
            ip, port = val.split(":", 1)
        else:
            ip, port = val, None

        name = f"Server {len(servers) + 1}"

        servers.append({
            "name": name,
            "ip": ip,
            "port": port
        })
        save_servers()
        messagebox.showinfo("Saved", f"Server '{name}' saved from log.")

    save_ip_btn = ctk.CTkButton(ip_frame, text="Save as Server", command=save_from_ip)
    save_ip_btn.pack(pady=5)

    # Resource dumper section
    dump_frame = ctk.CTkFrame(main)
    dump_frame.pack(fill="x", pady=20)

    dump_label = ctk.CTkLabel(dump_frame, text="Client Resource Dumper", font=("Segoe UI", 16, "bold"))
    dump_label.pack(pady=5)

    dump_info = ctk.CTkLabel(
        dump_frame,
        text="Dumps cached client resources from FiveM's cache folders\n"
             "(subprocess / priv / browser) into a local 'dumps' folder."
    )
    dump_info.pack(pady=5)

    dump_btn = ctk.CTkButton(dump_frame, text="Dump Client Resources", command=dump_client_resources)
    dump_btn.pack(pady=10)

def show_settings():
    clear_main()

    label = ctk.CTkLabel(main, text="Settings", font=("Segoe UI", 22, "bold"))
    label.pack(pady=10)

    # FiveM.exe path
    exe_label = ctk.CTkLabel(main, text="FiveM Application Path (FiveM.exe):")
    exe_label.pack(pady=5)

    exe_entry = ctk.CTkEntry(main, width=500)
    exe_entry.insert(0, settings.get("fivem_path", ""))
    exe_entry.pack(pady=5)

    def browse_exe():
        file_path = filedialog.askopenfilename(title="Select FiveM.exe")
        if file_path:
            exe_entry.delete(0, "end")
            exe_entry.insert(0, file_path)

    exe_browse_btn = ctk.CTkButton(main, text="Browse", command=browse_exe)
    exe_browse_btn.pack(pady=5)

    # FiveM data path (FiveM.app)
    data_label = ctk.CTkLabel(main, text="FiveM Data Path (FiveM.app folder):")
    data_label.pack(pady=10)

    data_entry = ctk.CTkEntry(main, width=500)
    data_entry.insert(0, settings.get("fivem_data_path", ""))
    data_entry.pack(pady=5)

    def browse_data():
        folder = filedialog.askdirectory(title="Select FiveM.app folder")
        if folder:
            data_entry.delete(0, "end")
            data_entry.insert(0, folder)

    data_browse_btn = ctk.CTkButton(main, text="Browse", command=browse_data)
    data_browse_btn.pack(pady=5)

    def save_all():
        settings["fivem_path"] = exe_entry.get().strip()
        settings["fivem_data_path"] = data_entry.get().strip()
        save_settings()
        messagebox.showinfo("Saved", "Settings saved.")

    save_btn = ctk.CTkButton(main, text="Save Settings", command=save_all)
    save_btn.pack(pady=15)

# -----------------------------
# Sidebar buttons
# -----------------------------
title_label = ctk.CTkLabel(sidebar, text="FiveM Connector", font=("Segoe UI", 18, "bold"))
title_label.pack(pady=20)

home_btn = ctk.CTkButton(sidebar, text="Home", command=show_home)
home_btn.pack(pady=5)

saved_btn = ctk.CTkButton(sidebar, text="Saved Servers", command=show_saved)
saved_btn.pack(pady=5)

tools_btn = ctk.CTkButton(sidebar, text="Tools", command=show_tools)
tools_btn.pack(pady=5)

settings_btn = ctk.CTkButton(sidebar, text="Settings", command=show_settings)
settings_btn.pack(pady=5)

# -----------------------------
# Start on Home
# -----------------------------
show_home()
app.mainloop()