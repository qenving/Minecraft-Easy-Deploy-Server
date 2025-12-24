"""
Dashboard Widget
Main control panel with server controls and stats
"""

import customtkinter as ctk
from typing import Callable, Optional
import os
from PIL import Image
from config import Colors

from ui.mini_graph import MiniGraph
from ui.console import ConsoleWidget


class DashboardFrame(ctk.CTkFrame):
    """Main dashboard with server controls, stats, and console."""
    
    def __init__(
        self, 
        master,
        on_start: Callable = None,
        on_stop: Callable = None,
        on_restart: Callable = None,
        on_settings: Callable = None,
        on_players: Callable = None,
        on_bans: Callable = None,
        on_content: Callable = None,
        on_command: Callable[[str], None] = None,
        **kwargs
    ):
        super().__init__(master, corner_radius=0, fg_color="transparent", **kwargs)
        
        # Store callbacks
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_restart = on_restart
        self._on_settings = on_settings
        self._on_players = on_players
        self._on_bans = on_bans
        self._on_content = on_content
        self._on_command = on_command
        
        # Icons
        self._load_icons()
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)  # Console expands
        
        self._create_widgets()
        
    def _load_icons(self):
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        
        def load(name):
            try:
                p = os.path.join(assets_dir, f"{name}.png")
                return ctk.CTkImage(Image.open(p), size=(20, 20))
            except:
                return None
                
        self.icon_dashboard = load("dashboard")
        self.icon_console = load("console")
        self.icon_settings = load("settings")

    def _create_widgets(self):
        """Create all dashboard widgets."""
        
        # === 1. Server Status Card (Header) ===
        self.status_card = ctk.CTkFrame(self, fg_color=Colors.BG_CARD, corner_radius=15, border_width=1, border_color=Colors.BORDER_PRIMARY)
        self.status_card.grid(row=0, column=0, padx=20, pady=20, sticky="ew")
        
        # Profile Name & Status
        self.profile_label = ctk.CTkLabel(
            self.status_card, 
            text="No Profile", 
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="white"
        )
        self.profile_label.pack(side="left", padx=25, pady=20)
        
        self.status_indicator = ctk.CTkLabel(
            self.status_card,
            text="● OFFLINE",
            text_color=Colors.STATUS_STOPPED,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.status_indicator.pack(side="right", padx=25)
        
        # Address Badge
        self.address_badge = ctk.CTkLabel(
            self.status_card,
            text="IP: N/A",
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color=Colors.TEXT_SECONDARY,
            fg_color=Colors.BG_CARD_HOVER,
            corner_radius=5,
            padx=10,
            pady=2,
            cursor="hand2"  # Show clickable cursor
        )
        self.address_badge.pack(side="right", padx=10)
        self.address_badge.bind("<Button-1>", lambda e: self._copy_ip())

        # === 2. Control Center ===
        self.controls_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.controls_frame.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="ew")
        
        # Big Start Button
        self.btn_start = ctk.CTkButton(
            self.controls_frame, 
            text="START SERVER", 
            fg_color=Colors.ACCENT_PRIMARY, 
            hover_color=Colors.ACCENT_HOVER, 
            text_color="black",
            height=50,
            width=180,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled", 
            command=self._on_start,
            corner_radius=10
        )
        self.btn_start.pack(side="left", padx=(0, 15))
        
        # Stop Button
        self.btn_stop = ctk.CTkButton(
            self.controls_frame, 
            text="⛔ STOP", 
            fg_color="transparent",
            border_width=2,
            border_color=Colors.ACCENT_DANGER,
            text_color=Colors.ACCENT_DANGER,
            hover_color=Colors.BG_CARD_HOVER, 
            height=50,
            width=120,
            font=ctk.CTkFont(size=14, weight="bold"),
            state="disabled", 
            command=self._on_stop,
            corner_radius=10
        )
        self.btn_stop.pack(side="left", padx=(0, 15))
        
        # Action Bar (Settings, Console/Logs toggle, Players)
        self.actions_group = ctk.CTkFrame(self.controls_frame, fg_color="transparent")
        self.actions_group.pack(side="right")
        
        self.btn_restart = self._create_action_btn("Restart", Colors.YELLOW, self._on_restart)
        self.btn_settings = self._create_action_btn("Settings", Colors.BLUE, self._on_settings, icon=self.icon_settings)
        self.btn_players = self._create_action_btn("Players", Colors.ACCENT_SECONDARY, self._on_players)
        self.btn_content = self._create_action_btn("Addons", Colors.BLUE, self._on_content)
        
        # === 3. Metrics (Progress Bars) ===
        self.metrics_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_frame.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="ew")
        
        # RAM Usage
        self.ram_frame = ctk.CTkFrame(self.metrics_frame, fg_color=Colors.BG_CARD, corner_radius=10)
        self.ram_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkLabel(self.ram_frame, text="RAM USAGE").pack(anchor="w", padx=15, pady=(10, 5))
        
        self.ram_bar = ctk.CTkProgressBar(self.ram_frame, height=15, corner_radius=5)
        self.ram_bar.pack(fill="x", padx=15, pady=(0, 5))
        self.ram_bar.set(0)
        
        self.lbl_ram_val = ctk.CTkLabel(self.ram_frame, text="0 MB / 0 GB", text_color=Colors.TEXT_SECONDARY)
        self.lbl_ram_val.pack(anchor="e", padx=15, pady=(0, 10))
        
        # CPU/Graph placeholder (Keep MiniGraph)
        self.graph_container = ctk.CTkFrame(self.metrics_frame, fg_color=Colors.BG_CARD, corner_radius=10)
        self.graph_container.pack(side="left", fill="x", expand=True, padx=(10, 0))
        
        ctk.CTkLabel(self.graph_container, text="LOAD HISTORY").pack(anchor="w", padx=15, pady=5)
        
        # Reuse MiniGraph
        self.ram_graph = MiniGraph(self.graph_container, height=50, color=Colors.GRAPH_LINE)
        self.ram_graph.pack(fill="x", padx=10, pady=5)

        # === 4. Console ===
        ctk.CTkLabel(self, text="> SYSTEM TERMINAL", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color=Colors.TEXT_SECONDARY).grid(row=4, column=0, padx=20, sticky="w")
        
        self.console = ConsoleWidget(
            self, 
            on_command_callback=self._handle_command
        )
        self.console.grid(row=5, column=0, padx=20, pady=(5, 20), sticky="nsew")

    def _create_action_btn(self, text, color, cmd, icon=None):
        btn = ctk.CTkButton(
            self.actions_group,
            text=text,
            image=icon,
            compound="left" if icon else "none",
            width=100,
            height=40,
            fg_color=Colors.BG_CARD,
            hover_color=Colors.BG_CARD_HOVER,
            text_color=color,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=cmd,
            state="disabled"
        )
        btn.pack(side="left", padx=5)
        return btn

    # === Public Methods ===
    
    def set_profile_info(self, text: str):
        # Parse simple info or just show name for now to accept the formatted string
        parts = text.split('|')
        name = parts[0].replace("Profile: ", "").strip()
        self.profile_label.configure(text=name)

    def set_address(self, address: str):
        self.address_badge.configure(text=f"IP: {address}")

    def update_stats(self, ram_mb: int, max_ram_gb: int, uptime_sec: int, timer_str: str = ""):
        # Progress Bar Logic
        max_ram_mb = max_ram_gb * 1024
        if max_ram_mb > 0:
            ratio = ram_mb / max_ram_mb
        else:
            ratio = 0
            
        self.ram_bar.set(ratio)
        
        # Dynamic Color
        if ratio < 0.5:
            col = Colors.GREEN
        elif ratio < 0.8:
            col = Colors.YELLOW
        else:
            col = Colors.RED
        self.ram_bar.configure(progress_color=col)
        
        self.lbl_ram_val.configure(text=f"{ram_mb} MB / {max_ram_gb} GB")
        
        # Updates Graph
        self.ram_graph.update_data(ram_mb, max_ram_mb)
        
        # Update Uptime on status card
        if uptime_sec > 0:
            h = uptime_sec // 3600
            m = (uptime_sec % 3600) // 60
            s = uptime_sec % 60
            self.status_indicator.configure(text=f"● ONLINE ({h:02d}:{m:02d}:{s:02d})", text_color=Colors.STATUS_RUNNING)
        else:
            self.status_indicator.configure(text="● OFFLINE", text_color=Colors.STATUS_STOPPED)

    def reset_stats(self):
        self.ram_bar.set(0)
        self.lbl_ram_val.configure(text="0 MB / 0 GB")
        self.status_indicator.configure(text="● OFFLINE", text_color=Colors.STATUS_STOPPED)
        self.ram_graph.reset()

    def append_console(self, text: str):
        self.console.append(text)
    
    def clear_console(self):
        self.console.clear()
    
    def enable_profile_controls(self, server_type: str = None):
        self.btn_start.configure(state="normal")
        self.btn_settings.configure(state="normal")
        self.btn_players.configure(state="normal")
        
        if server_type:
            t = server_type.lower()
            if t in ["paper", "purpur"]:
                self.btn_content.configure(state="normal", text="Plugins")
            elif t == "fabric":
                self.btn_content.configure(state="normal", text="Mods")
            else:
                self.btn_content.configure(state="disabled", text="Vanilla")

    def set_server_starting(self):
        self.btn_start.configure(state="disabled", text="STARTING...")
        self.btn_stop.configure(state="disabled")
        self.btn_restart.configure(state="disabled")
        self.status_indicator.configure(text="● STARTING...", text_color=Colors.STATUS_STARTING)
    
    def set_server_running(self):
        self.btn_start.configure(state="disabled", text="RUNNING")
        self.btn_stop.configure(state="normal")
        self.btn_restart.configure(state="normal")
        self.status_indicator.configure(text="● ONLINE", text_color=Colors.STATUS_RUNNING)
    
    def set_server_stopping(self):
        self.btn_stop.configure(state="disabled", text="STOPPING...")
        self.btn_restart.configure(state="disabled")
        self.status_indicator.configure(text="● STOPPING...", text_color=Colors.STATUS_STOPPED)
    
    def set_server_stopped(self):
        self.btn_start.configure(state="normal", text="START SERVER")
        self.btn_stop.configure(state="disabled", text="⛔ STOP")
        self.btn_restart.configure(state="disabled")
        self.status_indicator.configure(text="● OFFLINE", text_color=Colors.STATUS_STOPPED)

    def disable_all_controls(self):
        for btn in [self.btn_start, self.btn_stop, self.btn_restart, self.btn_settings, self.btn_players, self.btn_content]:
            btn.configure(state="disabled")

    def _copy_ip(self):
        """Copy server IP address to clipboard."""
        ip_text = self.address_badge.cget("text").replace("IP: ", "")
        if ip_text and ip_text != "N/A":
            self.clipboard_clear()
            self.clipboard_append(ip_text)
            # Visual feedback
            original_text = self.address_badge.cget("text")
            self.address_badge.configure(text="✓ Copied!", text_color=Colors.GREEN)
            self.after(1500, lambda: self.address_badge.configure(text=original_text, text_color=Colors.TEXT_SECONDARY))

    def _handle_command(self, cmd: str):
        if self._on_command:
            self._on_command(cmd)
