import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess
import threading
import sys
import ctypes
import os
import signal
import time
import queue
import re

# Configuration
SERVICES = {
    'Dashboard': {'script': 'professional_dashboard_v2.py', 'port': 5009},
    'Trading Bot': {'script': 'main_full_autonomous.py', 'port': None}
}

# Theme Colors (Dark Mode)
THEME = {
    'bg': '#1e1e1e',
    'fg': '#d4d4d4',
    'accent': '#007acc',
    'success': '#4ec9b0',
    'error': '#f44747',
    'warning': '#ce9178',
    'panel_bg': '#252526',
    'button_bg': '#3c3c3c',
    'button_fg': '#ffffff'
}

class ServiceManagerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Trading System Mission Control")
        self.root.geometry("950x650")
        self.root.configure(bg=THEME['bg'])
        
        # State
        self.processes = {}
        self.threads = {}
        self.log_queues = {}
        self.stop_events = {}
        self.is_running = False

        # Apply Dark Theme
        self.setup_theme()
        
        # Main Layout
        self.create_header()
        self.create_controls()
        self.create_log_area()
        
        # Start status loop
        self.root.after(1000, self.update_ui_from_queues)

    def is_admin(self):
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False

    def setup_theme(self):
        style = ttk.Style()
        style.theme_use('clam') # 'clam' allows more customization
        
        # Global
        style.configure('.', background=THEME['bg'], foreground=THEME['fg'], font=('Segoe UI', 10))
        
        # TFrame
        style.configure('TFrame', background=THEME['bg'])
        
        # TLabel
        style.configure('TLabel', background=THEME['bg'], foreground=THEME['fg'])
        style.configure('Header.TLabel', font=('Segoe UI', 18, 'bold'), foreground=THEME['fg'])
        style.configure('Status.TLabel', font=('Segoe UI', 12, 'bold'))
        
        # TButton
        style.configure('TButton', 
            background=THEME['button_bg'], 
            foreground=THEME['button_fg'], 
            borderwidth=1, 
            focuscolor=THEME['accent'],
            padding=6
        )
        style.map('TButton',
            background=[('active', THEME['accent']), ('disabled', '#333333')],
            foreground=[('disabled', '#888888')]
        )
        
        style.configure('Big.TButton', font=('Segoe UI', 12, 'bold'), padding=12)

        # Notebook
        style.configure('TNotebook', background=THEME['bg'], borderwidth=0)
        style.configure('TNotebook.Tab', 
            background=THEME['panel_bg'], 
            foreground=THEME['fg'], 
            padding=[10, 4], 
            font=('Segoe UI', 10)
        )
        style.map('TNotebook.Tab', 
            background=[('selected', THEME['accent'])], 
            foreground=[('selected', '#ffffff')]
        )

    def create_header(self):
        header_frame = ttk.Frame(self.root, padding="20 20 20 10")
        header_frame.pack(fill="x")
        
        # Logo handling (PIL Support for JPG)
        try:
            from PIL import Image, ImageTk
            if os.path.exists("logo.jpg"):
                original = Image.open("logo.jpg")
                # Resize to reasonable height (e.g. 50px)
                height = 50
                ratio = (height / float(original.size[1]))
                width = int((float(original.size[0]) * float(ratio)))
                resized = original.resize((width, height), Image.Resampling.LANCZOS)
                
                self.logo_img = ImageTk.PhotoImage(resized)
                logo_lbl = ttk.Label(header_frame, image=self.logo_img)
                logo_lbl.pack(side="left", padx=(0, 15))
        except ImportError:
            print("Pillow library not found. Logo disabled.")
        except Exception as e:
            print(f"Logo load error: {e}")

        lbl = ttk.Label(header_frame, text="TRADING BOT CONTROL", style='Header.TLabel')
        lbl.pack(side="left", anchor="center")
        
        status_text = "STATUS: OFFLINE"
        status_color = THEME['error']
        
        if self.is_admin():
            admin_text = " (ADMIN)"
        else:
            admin_text = ""
            
        self.status_lbl = ttk.Label(header_frame, text=status_text + admin_text, 
                                    style='Status.TLabel', foreground=status_color)
        self.status_lbl.pack(side="right", anchor="center")

    def create_controls(self):
        ctrl_frame = ttk.Frame(self.root, padding="20 10 20 10")
        ctrl_frame.pack(fill="x")
        
        # Use Green/Red specific styles for big buttons
        style = ttk.Style()
        style.configure('Start.Big.TButton', background='#2e7d32', foreground='white')
        style.map('Start.Big.TButton', background=[('active', '#1b5e20'), ('disabled', '#333333')])
        
        style.configure('Stop.Big.TButton', background='#c62828', foreground='white')
        style.map('Stop.Big.TButton', background=[('active', '#b71c1c'), ('disabled', '#333333')])

        self.start_btn = ttk.Button(ctrl_frame, text="▶ START SYSTEM", style="Start.Big.TButton", command=self.start_all_services)
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.stop_btn = ttk.Button(ctrl_frame, text="⏹ STOP SYSTEM", style="Stop.Big.TButton", command=self.stop_all_services)
        self.stop_btn.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.stop_btn.state(['disabled'])

    def create_log_area(self):
        log_frame = ttk.Frame(self.root, padding="20 10 20 20")
        log_frame.pack(fill="both", expand=True)
        
        self.notebook = ttk.Notebook(log_frame)
        self.notebook.pack(fill="both", expand=True)
        
        self.log_widgets = {}
        
        for name in SERVICES:
            page = ttk.Frame(self.notebook)
            self.notebook.add(page, text=f" {name} Log ")
            
            # Use dark/light colors for logs
            text_area = scrolledtext.ScrolledText(page, state='disabled', height=20, 
                                                font=('Consolas', 9), 
                                                bg=THEME['panel_bg'], 
                                                fg=THEME['fg'],
                                                insertbackground='white',
                                                selectbackground=THEME['accent'])
            text_area.pack(fill="both", expand=True)
            
            # Tag configuration for colors
            text_area.tag_config('INFO', foreground=THEME['success'])
            text_area.tag_config('WARNING', foreground=THEME['warning'])
            text_area.tag_config('ERROR', foreground=THEME['error'])
            text_area.tag_config('SYSTEM', foreground=THEME['accent'], font=('Consolas', 9, 'bold'))
            
            self.log_widgets[name] = text_area
            self.log_queues[name] = queue.Queue()

    def log(self, name, message, level='INFO'):
        self.log_queues[name].put((message, level))

    def update_ui_from_queues(self):
        for name, q in self.log_queues.items():
            while not q.empty():
                msg, level = q.get()
                widget = self.log_widgets[name]
                widget.configure(state='normal')
                widget.insert(tk.END, msg + '\n', level)
                # Auto-scroll if near bottom
                widget.see(tk.END)
                widget.configure(state='disabled')
        
        self.root.after(100, self.update_ui_from_queues)

    def reader_thread(self, name, pipe):
        """Reads output from subprocess pipe and logs it"""
        while True:
            line = pipe.readline()
            if not line: break
            try:
                msg = line.strip()
                if msg:
                    level = 'INFO'
                    if 'ERROR' in msg.upper() or 'EXCEPTION' in msg.upper(): level = 'ERROR'
                    elif 'WARNING' in msg.upper(): level = 'WARNING'
                    self.log(name, msg, level)
            except: pass

    def start_all_services(self):
        if self.is_running: return
        
        self.start_btn.state(['disabled'])
        self.stop_btn.state(['!disabled'])
        self.is_running = True
        self.status_lbl.config(text="SYSTEM STATUS: ONLINE 🟢", foreground=THEME['success'])
        
        for name, config in SERVICES.items():
            self.start_service(name)
            time.sleep(1)

    def start_service(self, name):
        script = config = SERVICES[name]['script']
        self.log(name, f"--- Starting {name} ---", 'SYSTEM')
        
        # Windows specific startup info to hide window
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        
        process = subprocess.Popen(
            [sys.executable, script],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, # Merge stderr into stdout
            startupinfo=startupinfo,
            creationflags=subprocess.CREATE_NO_WINDOW,
            bufsize=1,
            text=True, # Support line buffering and strings
            cwd=os.getcwd()
        )
        
        self.processes[name] = process
        
        # Start reader thread
        t = threading.Thread(target=self.reader_thread, args=(name, process.stdout), daemon=True)
        t.start()
        self.threads[name] = t

    def stop_all_services(self):
        self.stop_btn.state(['disabled'])
        
        for name in SERVICES:
            self.stop_service(name)
            
        self.is_running = False
        self.status_lbl.config(text="SYSTEM STATUS: OFFLINE 🔴", foreground=THEME['error'])
        self.start_btn.state(['!disabled'])

    def kill_process_by_port(self, port):
        """Finds process using specific port and kills it"""
        try:
            # Netstat to find PID
            cmd = f'netstat -ano | findstr :{port}'
            output = subprocess.check_output(cmd, shell=True).decode()
            
            pids = set()
            for line in output.splitlines():
                if 'LISTENING' in line:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        pids.add(parts[-1])
            
            for pid in pids:
                if pid != '0':
                    subprocess.run(f'taskkill /F /PID {pid}', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True
        except:
            return False
        return False

    def stop_service(self, name):
        script = SERVICES[name]['script']
        port = SERVICES[name]['port']
        
        self.log(name, f"--- Stopping {name} ---", 'SYSTEM')
        
        # 1. Kill tracked process
        if name in self.processes:
            try:
                self.processes[name].terminate()
            except: pass
            del self.processes[name]
            
        # 2. Aggressive Kill Loop (Window Title)
        try:
            subprocess.run(f'taskkill /F /FI "WINDOWTITLE eq {script}*" /T', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # 3. Kill by Command Line (WMIC)
            for _ in range(2):
                subprocess.run(f'wmic process where "name=\'python.exe\' and commandline like \'%{script}%\'" call terminate', shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(0.5)

            # 4. Specific Port Kill (Vital for Dashboard)
            if port:
                killed = self.kill_process_by_port(port)
                if killed:
                    self.log(name, f"Port {port} process terminated.", 'WARNING')
                
            self.log(name, "Stop command sent.", 'SYSTEM')
        except Exception as e:
            self.log(name, f"Stop check error: {e}", 'ERROR')

    def on_close(self):
        if self.is_running:
            if messagebox.askokcancel("Çıkış", "Sistem çalışıyor. Kapatılsın mı?"):
                self.stop_all_services()
                self.root.destroy()
        else:
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ServiceManagerApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
