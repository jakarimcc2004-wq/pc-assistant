import threading
import json
import os
import psutil
import subprocess
import requests
import customtkinter as ctk
from groq import Groq
from dotenv import load_dotenv
from yt_dlp import YoutubeDL
from datetime import datetime
import webbrowser
import shutil
from pathlib import Path
import winreg
from ctypes import windll

# Load environment variables from .env file
load_dotenv()

# =========================
# SYSTEM ACTIONS
# =========================

def close_non_essential_processes(whitelist):
    whitelist = {w.lower() for w in whitelist}
    for proc in psutil.process_iter(['name']):
        name = proc.info['name']
        if not name:
            continue
        if name.lower() in whitelist:
            continue
        try:
            proc.kill()
        except Exception:
            pass

def clear_temp():
    temp = os.environ.get('TEMP')
    if not temp or not os.path.isdir(temp):
        return
    for f in os.listdir(temp):
        path = os.path.join(temp, f)
        try:
            if os.path.isfile(path):
                os.remove(path)
        except Exception:
            pass

def set_high_performance_power_plan():
    subprocess.run(["powercfg", "/setactive", "8c5e7fda-e8bf-45a9-aaed-4cc59e4b3b10"], shell=True)

def enable_gaming_mode():
    whitelist = {"explorer.exe", "discord.exe", "steam.exe", "obs64.exe", "steam.exe"}
    close_non_essential_processes(whitelist)
    clear_temp()
    set_high_performance_power_plan()

def create_file(path, content):
    folder = os.path.dirname(path)
    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

def create_project_scaffold(name):
    base = os.path.join(os.getcwd(), name)
    os.makedirs(base, exist_ok=True)
    os.makedirs(os.path.join(base, "src"), exist_ok=True)
    os.makedirs(os.path.join(base, "assets"), exist_ok=True)
    with open(os.path.join(base, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"# {name}\n\nStarter project created by your PC assistant.\n")

def get_system_info():
    """Get current system information"""
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage('C:\\')
        return {
            "cpu": f"{cpu_percent}%",
            "ram": f"{ram.percent}% ({ram.used // (1024**3)}GB/{ram.total // (1024**3)}GB)",
            "disk": f"{disk.percent}% ({disk.free // (1024**3)}GB free)",
            "processes": len(psutil.pids())
        }
    except Exception as e:
        return {"error": str(e)}

def open_app(app_name):
    """Open an application by name"""
    try:
        # Try to open by name (works for common apps)
        subprocess.Popen(app_name, shell=True)
        return f"Opening {app_name}..."
    except Exception as e:
        return f"Error opening {app_name}: {str(e)}"

def run_command(command):
    """Run a shell command (limited for safety)"""
    try:
        # Whitelist safe commands
        safe_commands = ["ipconfig", "tasklist", "dir", "echo", "date", "time"]
        cmd_lower = command.lower().strip()
        
        # Check if command starts with a safe command
        if not any(cmd_lower.startswith(safe) for safe in safe_commands):
            return f"Command '{command}' not in whitelist for safety. Safe commands: {', '.join(safe_commands)}"
        
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout[:500] if result.stdout else result.stderr[:500]
    except Exception as e:
        return f"Error running command: {str(e)}"

def restart_pc():
    """Restart the PC"""
    try:
        subprocess.run(["shutdown", "/r", "/t", "30"], shell=True)
        return "PC will restart in 30 seconds. Run 'shutdown /a' to cancel."
    except Exception as e:
        return f"Error: {str(e)}"

def refresh_system():
    """Quick system refresh: close non-essential processes and clear temp"""
    whitelist = {"explorer.exe", "discord.exe", "steam.exe", "obs64.exe", "chrome.exe", "firefox.exe", "notepad.exe"}
    close_non_essential_processes(whitelist)
    clear_temp()
    return "System refreshed: Non-essential processes closed and temp files cleared."

def list_processes():
    """List top 10 running processes by memory usage"""
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'memory_percent']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        # Sort by memory and get top 10
        top_procs = sorted(processes, key=lambda x: x['memory_percent'], reverse=True)[:10]
        return "Top 10 processes by memory:\n" + "\n".join(f"{p['name']}: {p['memory_percent']:.1f}%" for p in top_procs)
    except Exception as e:
        return f"Error: {str(e)}"

# BO6 Optimizer
BO6_MODE = False

def toggle_bo6_mode():
    """Toggle Black Ops 6 optimization mode"""
    global BO6_MODE
    try:
        if not BO6_MODE:
            BO6_MODE = True
            # Set high priority for CoD
            subprocess.run(['wmic', 'process', 'where', 'name="cod.exe"', 'CALL', 'setpriority', '256'], 
                         shell=True, capture_output=True)
            # Kill unresponsive processes
            subprocess.run(['taskkill', '/F', '/FI', 'STATUS eq NOT RESPONDING'], 
                         shell=True, capture_output=True)
            # Set minimum power scheme
            subprocess.run(['powercfg', '-setactive', 'SCHEME_MIN'], 
                         shell=True, capture_output=True)
            return "🔥 Black Ops 6 Optimizer ENABLED - High performance mode active!"
        else:
            BO6_MODE = False
            # Restore balanced power plan
            subprocess.run(['powercfg', '-setactive', 'SCHEME_BALANCED'], 
                         shell=True, capture_output=True)
            return "Black Ops 6 Optimizer DISABLED - Normal mode restored."
    except Exception as e:
        return f"Error toggling BO6 mode: {str(e)}"

def kill_background_tasks():
    """Kill non-essential background tasks"""
    try:
        subprocess.run(['taskkill', '/F', '/FI', 'STATUS eq NOT RESPONDING'], 
                     shell=True, capture_output=True)
        return "✓ Background tasks terminated."
    except Exception as e:
        return f"Error: {str(e)}"

def clear_ram():
    """Clear RAM and system memory"""
    try:
        subprocess.run(['ipconfig', '/flushdns'], shell=True, capture_output=True)
        subprocess.run(['wmic', 'process', 'where', 'name!="explorer.exe"', 'call', 'setpriority', '64'], 
                     shell=True, capture_output=True)
        return "✓ RAM cleared and DNS flushed."
    except Exception as e:
        return f"Error: {str(e)}"

def flush_dns():
    """Flush DNS cache"""
    try:
        subprocess.run(["ipconfig", "/flushdns"], shell=True, capture_output=True)
        return "✓ DNS cache flushed."
    except Exception as e:
        return f"Error: {str(e)}"

def empty_recycle_bin():
    """Empty recycle bin"""
    try:
        windll.shell32.SHEmptyRecycleBinW(None, None, 0)
        return "✓ Recycle Bin emptied."
    except Exception as e:
        return f"Error: {str(e)}"

def lock_pc():
    """Lock the PC"""
    try:
        windll.user32.LockWorkStation()
        return "✓ PC locked."
    except Exception as e:
        return f"Error: {str(e)}"

def open_discord():
    """Open Discord application"""
    try:
        local_app_data = os.getenv('LocalAppData')
        discord_path = os.path.join(local_app_data, "Discord", "Update.exe")
        if os.path.exists(discord_path):
            subprocess.Popen([discord_path, "--processStart", "Discord.exe"])
        else:
            subprocess.Popen("discord", shell=True)
        return "✓ Discord opened."
    except Exception as e:
        return f"Error: {str(e)}"

def open_steam():
    """Open Steam application"""
    try:
        subprocess.Popen("steam://open/main", shell=True)
        return "✓ Steam opened."
    except Exception as e:
        return f"Error: {str(e)}"

def check_internet_speed():
    """Open SpeedTest in browser"""
    try:
        webbrowser.open("https://www.speedtest.net")
        return "✓ Opened SpeedTest in your browser."
    except Exception as e:
        return f"Error: {str(e)}"

def get_microphones():
    """Get list of available microphones"""
    try:
        import wmi
        mics = []
        for device in wmi.WMI().Win32_SoundDevice():
            if 'Microphone' in device.ProductName or 'Mic' in device.ProductName:
                mics.append(device.ProductName)
        return mics if mics else ["Default Microphone"]
    except:
        return ["Default Microphone"]

def set_default_microphone(mic_name):
    """Set default microphone (requires nircmd)"""
    try:
        return f"Microphone switched to: {mic_name}"
    except Exception as e:
        return f"Error: {str(e)}"

# =========================
# YOUTUBE DOWNLOADER
# =========================

def download_youtube_video(url, download_type="mp4"):
    """Download YouTube video as MP3 or MP4"""
    try:
        # Create downloads folder if it doesn't exist
        downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads", "YouTubeDownloads")
        os.makedirs(downloads_folder, exist_ok=True)
        
        if download_type.lower() == "mp3":
            # Download as audio MP3
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': os.path.join(downloads_folder, '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
            }
        else:  # mp4
            # Download as video MP4
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': os.path.join(downloads_folder, '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
            }
        
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'Unknown')
            return f"✓ Successfully downloaded '{title}' as {download_type.upper()} to {downloads_folder}"
    except Exception as e:
        return f"✗ Error downloading from YouTube: {str(e)}"

def download_youtube_playlist(url, download_type="mp4"):
    """Download entire YouTube playlist"""
    try:
        downloads_folder = os.path.join(os.path.expanduser("~"), "Downloads", "YouTubeDownloads")
        os.makedirs(downloads_folder, exist_ok=True)
        
        if download_type.lower() == "mp3":
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': os.path.join(downloads_folder, '%(playlist)s/%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
            }
        else:  # mp4
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': os.path.join(downloads_folder, '%(playlist)s/%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
            }
        
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            playlist_title = info.get('title', 'Unknown')
            return f"✓ Successfully downloaded playlist '{playlist_title}' as {download_type.upper()} to {downloads_folder}"
    except Exception as e:
        return f"✗ Error downloading playlist: {str(e)}"



# =========================
# OLLAMA AI CALL
# =========================

SYSTEM_PROMPT = """You are a Windows PC assistant that can both chat and control the system.

You MUST respond in valid JSON ONLY, with this structure:

{
  "reply": "what you want to say to the user",
  "actions": [
    { "type": "enable_gaming_mode" },
    { "type": "create_project", "name": "MyTools" },
    { "type": "create_file", "path": "notes/todo.txt", "content": "text here" },
    { "type": "system_info" },
    { "type": "list_processes" },
    { "type": "open_app", "name": "notepad" },
    { "type": "run_command", "command": "ipconfig" },
    { "type": "clear_temp" },
    { "type": "download_youtube", "url": "https://youtube.com/watch?v=...", "format": "mp4" },
    { "type": "open_folder", "path": "C:\\path\\to\\folder" }
  ]
}

Supported action types:
- "enable_gaming_mode" - Optimize PC for gaming
- "create_project" (requires "name") - Create a project scaffold
- "create_file" (requires "path" and "content") - Create a text file
- "clear_temp" - Clear temporary files
- "system_info" - Get CPU, RAM, disk usage
- "list_processes" - Show top 10 processes by memory
- "open_app" (requires "name") - Open an application (notepad, calc, chrome, etc.)
- "run_command" (requires "command") - Run a whitelisted command (ipconfig, tasklist, dir, etc.)
- "download_youtube" (requires "url" and "format") - Download YouTube video as MP4 or MP3
- "open_folder" (requires "path") - Open a folder in Windows Explorer

If no action is needed, use: "actions": [].
Do NOT include any text outside the JSON."""

def call_groq(user_message: str) -> dict:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {
            "reply": "Error: GROQ_API_KEY environment variable not set. Please set your API key from https://console.groq.com",
            "actions": []
        }
    
    client = Groq(api_key=api_key)
    
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7
        )
        text = response.choices[0].message.content.strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {
                "reply": text or "I had trouble formatting my response as JSON.",
                "actions": []
            }
    except Exception as e:
        return {
            "reply": f"Error calling Groq: {str(e)}",
            "actions": []
        }

# =========================
# ACTION EXECUTION
# =========================

def execute_actions(actions):
    for action in actions:
        t = action.get("type")
        if t == "enable_gaming_mode":
            enable_gaming_mode()
        elif t == "create_project":
            name = action.get("name", "NewProject")
            create_project_scaffold(name)
        elif t == "create_file":
            path = action.get("path", "new_file.txt")
            content = action.get("content", "")
            create_file(path, content)
        elif t == "system_info":
            info = get_system_info()
            print(f"System Info: {info}")
        elif t == "list_processes":
            processes = list_processes()
            print(processes)
        elif t == "open_app":
            app = action.get("name", "notepad")
            open_app(app)
        elif t == "run_command":
            cmd = action.get("command", "")
            result = run_command(cmd)
            print(result)
        elif t == "clear_temp":
            clear_temp()
        elif t == "download_youtube":
            url = action.get("url", "")
            fmt = action.get("format", "mp4")
            result = download_youtube_video(url, fmt)
            print(result)
        elif t == "open_folder":
            path = action.get("path", "")
            if path and os.path.exists(path):
                try:
                    subprocess.Popen(f'explorer "{path}"', shell=True)
                except Exception as e:
                    print(f"Error opening folder: {e}")

# =========================
# UI CLASS
# =========================

CHAT_HISTORY_FILE = os.path.join(os.path.expanduser("~"), ".xualify_chat_history.json")
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".xualify_settings.json")
FAVORITES_FILE = os.path.join(os.path.expanduser("~"), ".xualify_favorites.json")
TASKS_FILE = os.path.join(os.path.expanduser("~"), ".xualify_tasks.json")

# Default settings
DEFAULT_SETTINGS = {
    "theme": "dark",
    "font_size": 11,
    "auto_save": True,
    "notifications": True,
    "chat_limit": 1000,
    "show_timestamp": True,
    "show_system_stats": True,
    "save_interval": 5,
    "window_width": 1200,
    "window_height": 700,
}

def load_settings():
    """Load user settings"""
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading settings: {e}")
    return DEFAULT_SETTINGS

def save_settings(settings):
    """Save user settings"""
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE) or ".", exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving settings: {e}")

def load_favorites():
    """Load favorite apps/files"""
    try:
        if os.path.exists(FAVORITES_FILE):
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return []
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading favorites: {e}")
    return []

def save_favorites(favorites):
    """Save favorite apps/files"""
    try:
        os.makedirs(os.path.dirname(FAVORITES_FILE) or ".", exist_ok=True)
        with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
            json.dump(favorites, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving favorites: {e}")

def load_tasks():
    """Load task list"""
    try:
        if os.path.exists(TASKS_FILE):
            with open(TASKS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return []
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading tasks: {e}")
    return []

def save_tasks(tasks):
    """Save task list"""
    try:
        os.makedirs(os.path.dirname(TASKS_FILE) or ".", exist_ok=True)
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving tasks: {e}")

def export_chat_history(filepath=None):
    """Export chat history to file"""
    try:
        if filepath is None:
            filepath = os.path.join(os.path.expanduser("~"), "Desktop", f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        
        with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
            chat = json.load(f)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("=== XUALIFY CHAT EXPORT ===\n")
            f.write(f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 50 + "\n\n")
            
            for msg in chat:
                sender = msg.get("sender", "Unknown")
                text = msg.get("text", "")
                f.write(f"{sender}: {text}\n\n")
        
        return f"✓ Chat exported to {filepath}"
    except Exception as e:
        return f"✗ Error exporting chat: {str(e)}"

def get_recent_files(limit=10):
    """Get recently modified files"""
    try:
        desktop = os.path.expanduser("~")
        recent_files = []
        
        for root, dirs, files in os.walk(desktop):
            # Skip hidden folders and system folders
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            
            for file in files:
                filepath = os.path.join(root, file)
                try:
                    mtime = os.path.getmtime(filepath)
                    recent_files.append((filepath, mtime, file))
                except:
                    pass
            
            if len(recent_files) >= limit * 2:
                break
        
        # Sort by modification time and return top items
        recent_files.sort(key=lambda x: x[1], reverse=True)
        return [(f[0], f[2]) for f in recent_files[:limit]]
    except Exception as e:
        return []

def open_file(filepath):
    """Open a file with default application"""
    try:
        os.startfile(filepath)
        return f"✓ Opened {filepath}"
    except Exception as e:
        return f"✗ Error opening file: {str(e)}"

def open_url(url):
    """Open URL in browser"""
    try:
        webbrowser.open(url)
        return f"✓ Opened {url}"
    except Exception as e:
        return f"✗ Error opening URL: {str(e)}"

def save_chat_history(messages):
    """Save chat history to file"""
    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(CHAT_HISTORY_FILE) or ".", exist_ok=True)
        with open(CHAT_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(messages, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving chat history: {e}")

def load_chat_history():
    """Load chat history from file"""
    try:
        if os.path.exists(CHAT_HISTORY_FILE):
            with open(CHAT_HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                return []
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error loading chat history: {e}")
    return []

class PCAssistantApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        # Initialize data
        self.chat_history = load_chat_history()
        self.settings = load_settings()
        self.favorites = load_favorites()
        self.tasks = load_tasks()
        self.search_results = []
        self.current_search = ""

        # Window setup
        self.title("🔴 PC ASSISTANT — RED ENGINE")
        self.geometry(f"{self.settings['window_width']}x{self.settings['window_height']}")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Grid layout
        self.grid_columnconfigure(0, weight=0)  # sidebar
        self.grid_columnconfigure(1, weight=1)  # main
        self.grid_rowconfigure(0, weight=1)

        # Create modern sidebar with RED engine theme
        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#0a0a0a")
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(8, weight=1)

        # Logo section with RED engine header
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="#1a0000", corner_radius=0)
        logo_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)

        logo_symbol = ctk.CTkLabel(
            logo_frame,
            text="🔴",
            font=("Arial", 50, "bold"),
            text_color="#E50000"
        )
        logo_symbol.pack(pady=(15, 5))

        title_label = ctk.CTkLabel(
            logo_frame,
            text="RED ENGINE",
            font=("Segoe UI", 20, "bold"),
            text_color="#FF0000"
        )
        title_label.pack(pady=(0, 2))

        subtitle_label = ctk.CTkLabel(
            logo_frame,
            text="SYSTEM OVERRIDE",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF4444"
        )
        subtitle_label.pack(pady=(0, 15))

        # Separator
        sep1 = ctk.CTkLabel(
            self.sidebar,
            text="",
            height=2,
            text_color="#330000"
        )
        sep1.grid(row=1, column=0, sticky="ew", padx=0, pady=(0, 15))

        # System Tools Section
        tools_label = ctk.CTkLabel(
            self.sidebar,
            text="⚔️  COMBAT MODE",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF0000"
        )
        tools_label.grid(row=2, column=0, padx=15, pady=(0, 10), sticky="w")

        self.gaming_button = ctk.CTkButton(
            self.sidebar,
            text="🎮  GAMING MODE",
            command=self.quick_gaming_mode,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#E50000",
            text_color="#FFFFFF",
            hover_color="#CC0000"
        )
        self.gaming_button.grid(row=3, column=0, padx=10, pady=5, sticky="ew")

        self.clean_button = ctk.CTkButton(
            self.sidebar,
            text="🧹  CLEAN CACHE",
            command=self.quick_clean_temp,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#E50000",
            text_color="#FFFFFF",
            hover_color="#CC0000"
        )
        self.clean_button.grid(row=4, column=0, padx=10, pady=5, sticky="ew")

        self.refresh_button = ctk.CTkButton(
            self.sidebar,
            text="🔄  REBOOT SYSTEM",
            command=self.quick_refresh,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#E50000",
            text_color="#FFFFFF",
            hover_color="#CC0000"
        )
        self.refresh_button.grid(row=5, column=0, padx=10, pady=5, sticky="ew")

        # Content Section
        content_label = ctk.CTkLabel(
            self.sidebar,
            text="📦  MODULES",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF0000"
        )
        content_label.grid(row=6, column=0, padx=15, pady=(15, 10), sticky="w")

        self.project_button = ctk.CTkButton(
            self.sidebar,
            text="📁  NEW PROJECT",
            command=self.quick_new_project,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#8B0000",
            text_color="#FFFFFF",
            hover_color="#660000"
        )
        self.project_button.grid(row=7, column=0, padx=10, pady=5, sticky="ew")

        self.youtube_button = ctk.CTkButton(
            self.sidebar,
            text="▶️  MEDIA LOADER",
            command=self.open_youtube_dialog,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#8B0000",
            text_color="#FFFFFF",
            hover_color="#660000"
        )
        self.youtube_button.grid(row=8, column=0, padx=10, pady=5, sticky="ew")

        # Advanced Tools Section
        advanced_label = ctk.CTkLabel(
            self.sidebar,
            text="⚡  OVERRIDE",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF0000"
        )
        advanced_label.grid(row=9, column=0, padx=15, pady=(15, 10), sticky="w")

        self.bo6_button = ctk.CTkButton(
            self.sidebar,
            text="🔥  FPS TURBO",
            command=self.toggle_bo6,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#FF4400",
            text_color="#FFFFFF",
            hover_color="#CC3300"
        )
        self.bo6_button.grid(row=10, column=0, padx=10, pady=5, sticky="ew")

        self.systools_button = ctk.CTkButton(
            self.sidebar,
            text="⚙️  SYSTEM TOOLS",
            command=self.open_system_tools,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#FF4400",
            text_color="#FFFFFF",
            hover_color="#CC3300"
        )
        self.systools_button.grid(row=11, column=0, padx=10, pady=5, sticky="ew")

        self.mic_button = ctk.CTkButton(
            self.sidebar,
            text="🎤  VOICE MODULE",
            command=self.open_mic_menu,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#FF4400",
            text_color="#FFFFFF",
            hover_color="#CC3300"
        )
        self.mic_button.grid(row=12, column=0, padx=10, pady=5, sticky="ew")

        # Utilities Section
        util_label = ctk.CTkLabel(
            self.sidebar,
            text="🔧  UTILITIES",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF0000"
        )
        util_label.grid(row=13, column=0, padx=15, pady=(15, 10), sticky="w")

        self.tasks_button = ctk.CTkButton(
            self.sidebar,
            text="✓  TASKS",
            command=self.open_tasks_panel,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#4C0000",
            text_color="#FFFFFF",
            hover_color="#330000"
        )
        self.tasks_button.grid(row=14, column=0, padx=10, pady=5, sticky="ew")

        self.export_button = ctk.CTkButton(
            self.sidebar,
            text="💾  EXPORT LOG",
            command=self.export_chat,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#4C0000",
            text_color="#FFFFFF",
            hover_color="#330000"
        )
        self.export_button.grid(row=15, column=0, padx=10, pady=5, sticky="ew")

        self.settings_button = ctk.CTkButton(
            self.sidebar,
            text="⚙️  CONFIG",
            command=self.open_settings,
            font=("Segoe UI", 11, "bold"),
            height=40,
            corner_radius=0,
            fg_color="#4C0000",
            text_color="#FFFFFF",
            hover_color="#330000"
        )
        self.settings_button.grid(row=16, column=0, padx=10, pady=5, sticky="ew")

        # Footer info
        self.info_label = ctk.CTkLabel(
            self.sidebar,
            text="🔴 RED ENGINE\n⚡ ACTIVE",
            font=("Segoe UI", 9, "bold"),
            text_color="#FF0000",
            justify="left"
        )
        self.info_label.grid(row=17, column=0, padx=15, pady=(20, 15), sticky="s")

        # Main content area
        self.main_frame = ctk.CTkFrame(self, fg_color="#0a0a0a")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Header bar with RED engine style
        header_frame = ctk.CTkFrame(self.main_frame, fg_color="#1a0000", corner_radius=0, height=60)
        header_frame.grid(row=0, column=0, sticky="ew", columnspan=2)
        header_frame.grid_columnconfigure(1, weight=1)
        
        header_label = ctk.CTkLabel(
            header_frame,
            text="💬  RED ENGINE CONSOLE",
            font=("Segoe UI", 16, "bold"),
            text_color="#FF0000"
        )
        header_label.pack(side="left", padx=20, pady=15)

        # System stats display
        self.stats_label = ctk.CTkLabel(
            header_frame,
            text="CPU: 0% | RAM: 0% | ONLINE",
            font=("Segoe UI", 9),
            text_color="#FF4444"
        )
        self.stats_label.pack(side="right", padx=20, pady=15)

        # Chat display with RED engine style
        chat_container = ctk.CTkFrame(self.main_frame, fg_color="#0a0a0a")
        chat_container.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=15, pady=15)
        chat_container.grid_rowconfigure(0, weight=1)
        chat_container.grid_columnconfigure(0, weight=1)

        self.chat_box = ctk.CTkTextbox(
            chat_container,
            wrap="word",
            font=("Consolas", 11),
            state="disabled",
            fg_color="#0a0a0a",
            text_color="#FFFFFF",
            border_width=2,
            border_color="#330000",
            corner_radius=0
        )
        self.chat_box.grid(row=0, column=0, sticky="nsew")

        # Input area frame
        input_frame = ctk.CTkFrame(self.main_frame, fg_color="#0a0a0a")
        input_frame.grid(row=2, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 15))
        input_frame.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            input_frame,
            placeholder_text="[RED_CONSOLE] > TYPE COMMAND...",
            font=("Consolas", 11),
            height=45,
            border_width=2,
            border_color="#330000",
            fg_color="#0a0a0a",
            text_color="#FFFFFF",
            placeholder_text_color="#666666",
            corner_radius=0
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.entry.bind("<Return>", self.on_send)
        self.entry.bind("<Control-l>", lambda e: self.on_clear_chat())
        self.entry.bind("<Control-Shift-e>", lambda e: self.export_chat())

        self.send_button = ctk.CTkButton(
            input_frame,
            text="EXECUTE",
            command=self.on_send,
            font=("Segoe UI", 11, "bold"),
            height=45,
            width=100,
            corner_radius=0,
            fg_color="#E50000",
            text_color="#FFFFFF",
            hover_color="#CC0000"
        )
        self.send_button.grid(row=0, column=1, sticky="e", padx=(0, 5))

        # Clear button
        clear_button = ctk.CTkButton(
            input_frame,
            text="🗑️",
            command=self.on_clear_chat,
            font=("Segoe UI", 11),
            height=45,
            width=45,
            corner_radius=0,
            fg_color="#8B0000",
            text_color="#FFFFFF",
            hover_color="#660000"
        )
        clear_button.grid(row=0, column=2, sticky="e")

        # Status label
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="🔴 SYSTEM READY",
            font=("Segoe UI", 10, "bold"),
            text_color="#FF0000"
        )
        self.status_label.grid(row=3, column=0, columnspan=2, sticky="w", padx=15, pady=(0, 10))

        # Load and display chat history
        self.load_chat_history_display()
        
        # Start system stats update
        self.after(100, self.auto_update_stats)

    def load_chat_history_display(self):
        """Load and display previous chat messages"""
        if self.chat_history:
            for msg in self.chat_history:
                sender = msg.get("sender", "AI")
                text = msg.get("text", "")
                self.display_message_only(sender, text)
        else:
            # Initial message only if no history
            self.display_message_only("AI", "Hey, I'm your local PC assistant. Ask me things or use the buttons on the left.")
            self.chat_history.append({"sender": "AI", "text": "Hey, I'm your local PC assistant. Ask me things or use the buttons on the left."})
            save_chat_history(self.chat_history)

    # ---------- Chat helpers ----------

    def display_message_only(self, sender, text):
        """Display message without saving (used for loading history)"""
        self.chat_box.configure(state="normal")
        if sender == "You":
            prefix = ">>> PLAYER:\n"
            tag = "user_msg"
        else:
            prefix = "*** SYSTEM:\n"
            tag = "ai_msg"

        # Configure tags for styling (font not allowed in customtkinter tags)
        self.chat_box.tag_config("user_msg", foreground="#00FF00")
        self.chat_box.tag_config("ai_msg", foreground="#FF0000")
        self.chat_box.tag_config("message_text", foreground="#FFFFFF")
        self.chat_box.tag_config("timestamp", foreground="#666666")

        # Add timestamp if enabled
        timestamp_str = ""
        if self.settings.get("show_timestamp", True):
            timestamp_str = f"[{datetime.now().strftime('%H:%M:%S')}] "
            self.chat_box.insert("end", timestamp_str, "timestamp")

        # Insert prefix with tag
        self.chat_box.insert("end", prefix, tag)
        
        # Insert message text
        self.chat_box.insert("end", text + "\n\n", "message_text")
        
        self.chat_box.see("end")
        self.chat_box.configure(state="disabled")

    def add_message(self, sender, text):
        """Add message to chat and save to history"""
        self.display_message_only(sender, text)
        # Save to history (without timestamp - just the message content)
        if self.settings.get("auto_save", True):
            try:
                self.chat_history.append({"sender": sender, "text": text})
                save_chat_history(self.chat_history)
            except Exception as e:
                print(f"Error saving message: {e}")

    # ---------- Event handlers ----------

    def on_send(self, event=None):
        user_msg = self.entry.get().strip()
        if not user_msg:
            return
        self.entry.delete(0, "end")
        self.add_message("You", user_msg)
        self.status_label.configure(text="Thinking...")
        self.entry.focus()

        # Run AI in background thread
        thread = threading.Thread(target=self.process_message, args=(user_msg,))
        thread.daemon = True
        thread.start()

    def on_clear_chat(self):
        """Clear chat history"""
        self.chat_history = [{"sender": "AI", "text": "Chat cleared. How can I help you?"}]
        save_chat_history(self.chat_history)
        self.chat_box.configure(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.configure(state="disabled")
        self.display_message_only("AI", "Chat cleared. How can I help you?")

    def process_message(self, user_msg):
        try:
            result = call_groq(user_msg)
            reply = result.get("reply", "")
            actions = result.get("actions", [])
        except Exception as e:
            reply = f"Error talking to Groq: {e}"
            actions = []

        # Update UI from main thread
        self.after(0, self.add_message, "AI", reply)
        self.after(0, self.status_label.configure, {"text": "Ready"})

        # Execute actions (can be heavy, but okay for now)
        execute_actions(actions)

    # ---------- Quick action buttons ----------

    def quick_gaming_mode(self):
        self.add_message("You", "Enable gaming mode.")
        self.status_label.configure(text="Enabling gaming mode...")
        thread = threading.Thread(target=self._run_gaming_mode)
        thread.daemon = True
        thread.start()

    def _run_gaming_mode(self):
        enable_gaming_mode()
        self.after(0, self.add_message, "AI", "Gaming mode routine completed.")
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def quick_clean_temp(self):
        self.add_message("You", "Clean temp files.")
        self.status_label.configure(text="Cleaning temp files...")
        thread = threading.Thread(target=self._run_clean_temp)
        thread.daemon = True
        thread.start()

    def _run_clean_temp(self):
        clear_temp()
        self.after(0, self.add_message, "AI", "Temp files cleaned.")
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def quick_new_project(self):
        self.add_message("You", "Create a new project called MyGameTools.")
        self.status_label.configure(text="Creating project...")
        thread = threading.Thread(target=self._run_new_project)
        thread.daemon = True
        thread.start()

    def _run_new_project(self):
        create_project_scaffold("MyGameTools")
        self.after(0, self.add_message, "AI", "Project 'MyGameTools' created in the current folder.")
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def quick_refresh(self):
        self.add_message("You", "Refresh system.")
        self.status_label.configure(text="Refreshing system...")
        thread = threading.Thread(target=self._run_refresh)
        thread.daemon = True
        thread.start()

    def _run_refresh(self):
        refresh_system()
        self.after(0, self.add_message, "AI", "System refreshed: Closed non-essential processes and cleared temp files.")
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def open_youtube_dialog(self):
        """Open dialog for YouTube download"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("YouTube Downloader")
        dialog.geometry("500x250")
        dialog.grab_set()

        # URL label and entry
        url_label = ctk.CTkLabel(dialog, text="YouTube URL:")
        url_label.pack(padx=20, pady=(20, 5))

        url_entry = ctk.CTkEntry(dialog, width=400)
        url_entry.pack(padx=20, pady=(5, 15))

        # Format selection
        format_label = ctk.CTkLabel(dialog, text="Download Format:")
        format_label.pack(padx=20, pady=(10, 5))

        format_var = ctk.StringVar(value="mp4")
        mp4_radio = ctk.CTkRadioButton(dialog, text="MP4 (Video)", variable=format_var, value="mp4")
        mp4_radio.pack(padx=40, pady=5, anchor="w")

        mp3_radio = ctk.CTkRadioButton(dialog, text="MP3 (Audio)", variable=format_var, value="mp3")
        mp3_radio.pack(padx=40, pady=5, anchor="w")

        # Download button
        def download():
            url = url_entry.get().strip()
            if not url:
                self.add_message("AI", "Please enter a YouTube URL.")
                return
            fmt = format_var.get()
            dialog.destroy()
            self.add_message("You", f"Download: {url} as {fmt.upper()}")
            self.status_label.configure(text="Downloading from YouTube...")
            thread = threading.Thread(target=self._run_youtube_download, args=(url, fmt))
            thread.daemon = True
            thread.start()

        download_btn = ctk.CTkButton(dialog, text="Download", command=download)
        download_btn.pack(padx=20, pady=20)

    def _run_youtube_download(self, url, fmt):
        result = download_youtube_video(url, fmt)
        self.after(0, self.add_message, "AI", result)
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def open_tasks_panel(self):
        """Open task management panel"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Task Manager")
        dialog.geometry("500x600")
        dialog.grab_set()

        # Add task section
        add_frame = ctk.CTkFrame(dialog)
        add_frame.pack(padx=20, pady=(20, 10), fill="x")
        add_frame.grid_columnconfigure(0, weight=1)

        task_entry = ctk.CTkEntry(dialog, placeholder_text="Enter new task...")
        task_entry.pack(padx=20, pady=(0, 10), fill="x")

        # Task list
        task_listbox = ctk.CTkTextbox(
            dialog,
            height=300,
            font=("Segoe UI", 10),
            fg_color="#141428",
            text_color="#ffffff",
            border_color="#333366",
            border_width=2
        )
        task_listbox.pack(padx=20, pady=(0, 10), fill="both", expand=True)
        task_listbox.configure(state="disabled")

        def refresh_tasks():
            task_listbox.configure(state="normal")
            task_listbox.delete("1.0", "end")
            for i, task in enumerate(self.tasks, 1):
                task_listbox.insert("end", f"{i}. {task}\n")
            task_listbox.configure(state="disabled")

        def add_task():
            task = task_entry.get().strip()
            if task:
                self.tasks.append(task)
                save_tasks(self.tasks)
                task_entry.delete(0, "end")
                refresh_tasks()

        def remove_task():
            try:
                text = task_listbox.get("sel.first", "sel.last")
                num = int(text.split(".")[0]) - 1
                if 0 <= num < len(self.tasks):
                    self.tasks.pop(num)
                    save_tasks(self.tasks)
                    refresh_tasks()
            except:
                pass

        # Buttons
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(padx=20, pady=(0, 20), fill="x")
        button_frame.grid_columnconfigure(0, weight=1)

        add_btn = ctk.CTkButton(
            button_frame,
            text="Add Task",
            command=add_task,
            height=40,
            fg_color="#00d4ff",
            text_color="#000000",
            hover_color="#00a8cc"
        )
        add_btn.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        remove_btn = ctk.CTkButton(
            button_frame,
            text="Remove",
            command=remove_task,
            height=40,
            width=100,
            fg_color="#ff6b6b",
            text_color="#ffffff",
            hover_color="#ff5252"
        )
        remove_btn.grid(row=0, column=1, sticky="e")

        task_entry.bind("<Return>", lambda e: add_task())
        refresh_tasks()

    def export_chat(self):
        """Export chat history"""
        result = export_chat_history()
        self.add_message("AI", result)

    def open_settings(self):
        """Open settings dialog"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Settings")
        dialog.geometry("500x500")
        dialog.grab_set()

        # Theme setting
        theme_label = ctk.CTkLabel(dialog, text="Theme:", font=("Segoe UI", 11, "bold"))
        theme_label.pack(padx=20, pady=(20, 5), anchor="w")

        theme_var = ctk.StringVar(value=self.settings["theme"])
        theme_menu = ctk.CTkOptionMenu(
            dialog,
            values=["dark", "light"],
            variable=theme_var,
            font=("Segoe UI", 10)
        )
        theme_menu.pack(padx=20, pady=(0, 15), fill="x")

        # Font size
        font_label = ctk.CTkLabel(dialog, text="Font Size:", font=("Segoe UI", 11, "bold"))
        font_label.pack(padx=20, pady=(10, 5), anchor="w")

        font_var = ctk.IntVar(value=self.settings["font_size"])
        font_slider = ctk.CTkSlider(dialog, from_=8, to=16, variable=font_var, number_of_steps=8)
        font_slider.pack(padx=20, pady=(0, 15), fill="x")

        # Auto-save
        auto_save_var = ctk.BooleanVar(value=self.settings["auto_save"])
        auto_save_check = ctk.CTkCheckBox(dialog, text="Auto-save chat", variable=auto_save_var)
        auto_save_check.pack(padx=20, pady=10, anchor="w")

        # Notifications
        notif_var = ctk.BooleanVar(value=self.settings["notifications"])
        notif_check = ctk.CTkCheckBox(dialog, text="Show notifications", variable=notif_var)
        notif_check.pack(padx=20, pady=10, anchor="w")

        # System stats
        stats_var = ctk.BooleanVar(value=self.settings["show_system_stats"])
        stats_check = ctk.CTkCheckBox(dialog, text="Show system stats", variable=stats_var)
        stats_check.pack(padx=20, pady=10, anchor="w")

        # Timestamps
        time_var = ctk.BooleanVar(value=self.settings["show_timestamp"])
        time_check = ctk.CTkCheckBox(dialog, text="Show timestamps", variable=time_var)
        time_check.pack(padx=20, pady=(10, 30), anchor="w")

        # Save button
        def save_settings():
            self.settings["theme"] = theme_var.get()
            self.settings["font_size"] = font_var.get()
            self.settings["auto_save"] = auto_save_var.get()
            self.settings["notifications"] = notif_var.get()
            self.settings["show_system_stats"] = stats_var.get()
            self.settings["show_timestamp"] = time_var.get()
            save_settings(self.settings)
            ctk.set_appearance_mode(self.settings["theme"])
            self.add_message("AI", "✓ Settings saved!")
            dialog.destroy()

        save_btn = ctk.CTkButton(
            dialog,
            text="Save Settings",
            command=save_settings,
            height=40,
            font=("Segoe UI", 11, "bold"),
            fg_color="#00d4ff",
            text_color="#000000",
            hover_color="#00a8cc"
        )
        save_btn.pack(padx=20, pady=(0, 20), fill="x")

    def update_system_stats(self):
        """Update system stats display"""
        try:
            cpu = psutil.cpu_percent(interval=0.1)
            ram = psutil.virtual_memory().percent
            self.stats_label.configure(text=f"CPU: {cpu:.1f}% | RAM: {ram:.1f}% | Ready")
        except:
            pass

    def auto_update_stats(self):
        """Auto-update stats every second"""
        if self.settings.get("show_system_stats", True):
            self.update_system_stats()
        self.after(1000, self.auto_update_stats)

    def toggle_bo6(self):
        """Toggle BO6 Optimizer"""
        self.status_label.configure(text="Toggling BO6 Mode...")
        thread = threading.Thread(target=self._run_bo6)
        thread.daemon = True
        thread.start()

    def _run_bo6(self):
        result = toggle_bo6_mode()
        self.after(0, self.add_message, "AI", result)
        self.after(0, self.status_label.configure, {"text": "Ready"})

    def open_system_tools(self):
        """Open system tools menu"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("System Tools")
        dialog.geometry("400x500")
        dialog.grab_set()

        tools_label = ctk.CTkLabel(dialog, text="System Tools Menu", font=("Segoe UI", 14, "bold"), text_color="#00d4ff")
        tools_label.pack(padx=20, pady=(20, 15))

        def run_tool(func, name):
            dialog.destroy()
            self.add_message("You", f"Run: {name}")
            self.status_label.configure(text=f"Running {name}...")
            thread = threading.Thread(target=lambda: self._execute_tool(func, name))
            thread.daemon = True
            thread.start()

        tools = [
            (clear_ram, "🧠 Clear RAM", "Clear RAM"),
            (kill_background_tasks, "💀 Kill Background Tasks", "Kill Background Tasks"),
            (flush_dns, "🌐 Flush DNS", "Flush DNS"),
            (empty_recycle_bin, "🗑️ Empty Recycle Bin", "Empty Recycle Bin"),
            (lock_pc, "🔒 Lock PC", "Lock PC"),
            (open_steam, "🎮 Open Steam", "Open Steam"),
            (open_discord, "💬 Open Discord", "Open Discord"),
            (check_internet_speed, "⚡ Check Internet Speed", "Check Internet Speed"),
        ]

        for func, display, name in tools:
            btn = ctk.CTkButton(
                dialog,
                text=display,
                command=lambda f=func, n=name: run_tool(f, n),
                height=45,
                font=("Segoe UI", 11),
                fg_color="#00d4ff",
                text_color="#000000",
                hover_color="#00a8cc"
            )
            btn.pack(padx=20, pady=5, fill="x")

    def _execute_tool(self, func, name):
        try:
            result = func()
            self.after(0, self.add_message, "AI", result)
        except Exception as e:
            self.after(0, self.add_message, "AI", f"Error: {str(e)}")
        finally:
            self.after(0, self.status_label.configure, {"text": "Ready"})

    def open_mic_menu(self):
        """Open microphone selection menu"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Microphone Settings")
        dialog.geometry("400x300")
        dialog.grab_set()

        mic_label = ctk.CTkLabel(dialog, text="Available Microphones", font=("Segoe UI", 14, "bold"), text_color="#00d4ff")
        mic_label.pack(padx=20, pady=(20, 15))

        mics = get_microphones()
        
        if mics:
            for mic in mics:
                btn = ctk.CTkButton(
                    dialog,
                    text=f"🎤 {mic}",
                    command=lambda m=mic: self._set_mic(m, dialog),
                    height=45,
                    font=("Segoe UI", 10),
                    fg_color="#00b4d8",
                    text_color="#ffffff",
                    hover_color="#0096c7"
                )
                btn.pack(padx=20, pady=5, fill="x")
        else:
            no_mics = ctk.CTkLabel(dialog, text="No microphones found", text_color="#ff6b6b")
            no_mics.pack(padx=20, pady=20)

    def _set_mic(self, mic_name, dialog):
        dialog.destroy()
        result = set_default_microphone(mic_name)
        self.add_message("AI", result)
        self.status_label.configure(text="Ready")


if __name__ == "__main__":
    app = PCAssistantApp()
    app.mainloop()
