"""
MineManager Application
Main application class with multi-server support
"""

import customtkinter as ctk
import os
import time
import threading
import psutil
from typing import Dict

from config import (
    WINDOW_TITLE, WINDOW_SIZE,
    DDNS_UPDATE_INTERVAL, BASE_DIR, Colors
)

# UI Components
from ui.sidebar import SidebarFrame
from ui.dashboard import DashboardFrame
from ui.dialogs.settings_dialog import SettingsDialog
from ui.dialogs.profile_dialog import ProfileDialog
from ui.dialogs.content_dialog import ContentDialog

# Core
from core.profile_manager import ProfileManager
from core.config_manager import ConfigManager
from core.ddns_manager import CloudflareDDNS
from core.server_runner import ServerRunner
from core.addon_manager import AddonManager
from core.downloader import ServerDownloader
from core.jar_analyzer import JarAnalyzer

# Managers
from managers.player_manager import PlayerManager
from managers.ban_manager import BanManager
from managers.addon_browser import AddonBrowser

# Utils
from utils.logger import get_logger, log_info, log_error

# Set Appearance
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class MineManagerApp(ctk.CTk):
    """Main MineManager application with multi-server concurrent support."""
    
    def __init__(self):
        super().__init__()
        
        self.logger = get_logger("MineManagerApp")
        log_info("Starting MineManager...")
        
        # Setup paths
        self.base_dir = BASE_DIR
        self.profile_manager = ProfileManager(self.base_dir)
        self.config_manager = ConfigManager()
        
        # Window setup
        self.title(WINDOW_TITLE)
        self.geometry("1200x750")  # Slightly larger for tabs
        
        # Grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Multi-server state
        self.runners: Dict[str, ServerRunner] = {}  # profile_name -> runner
        self.dashboards: Dict[str, DashboardFrame] = {}  # profile_name -> dashboard
        self.current_tab_profile = None
        
        # Start DDNS updater
        self.ddns = CloudflareDDNS()
        self.ddns.start_loop(interval=DDNS_UPDATE_INTERVAL)
        
        # Create UI
        self._create_ui()
        
        # Load data
        self._refresh_profiles()
        
        log_info("MineManager initialized successfully")
    
    def _create_ui(self):
        """Create the main UI components."""
        
        # Sidebar (darker)
        self.sidebar = SidebarFrame(
            self,
            on_profile_select=self._on_profile_select,
            on_add_profile=self._open_add_profile_dialog,
            width=220
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        # Vertical divider line
        divider = ctk.CTkFrame(self, width=1, fg_color=Colors.BORDER_PRIMARY)
        divider.grid(row=0, column=1, sticky="ns")
        
        # Main content area (lighter than sidebar)
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=Colors.BG_MAIN)
        self.main_frame.grid(row=0, column=2, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        # Update grid weights
        self.grid_columnconfigure(2, weight=1)
        
        # Tabview for multiple servers
        self.tabview = ctk.CTkTabview(self.main_frame, corner_radius=10, fg_color="transparent")
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        
        # Welcome tab (shown when no profile selected)
        self._create_welcome_tab()
    
    def _create_welcome_tab(self):
        """Create welcome/empty state tab."""
        welcome_tab = self.tabview.add("Welcome")
        
        welcome_frame = ctk.CTkFrame(welcome_tab, fg_color="transparent")
        welcome_frame.pack(expand=True)
        
        ctk.CTkLabel(
            welcome_frame,
            text="🎮 Preman Minecraft",
            font=ctk.CTkFont(size=48, weight="bold"),
            text_color=Colors.TEXT_ACCENT  # Neon accent
        ).pack(pady=(50, 10))
        
        ctk.CTkLabel(
            welcome_frame,
            text="Multi-Server Minecraft Manager",
            font=ctk.CTkFont(size=18),
            text_color=Colors.TEXT_SECONDARY
        ).pack(pady=5)
        
        ctk.CTkLabel(
            welcome_frame,
            text="Select a server from the sidebar or create a new one",
            font=ctk.CTkFont(size=14),
            text_color=Colors.TEXT_SECONDARY
        ).pack(pady=30)
        
        ctk.CTkButton(
            welcome_frame,
            text="✚ Create New Server",
            command=self._open_add_profile_dialog,
            height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=Colors.ACCENT_PRIMARY,
            hover_color=Colors.ACCENT_HOVER,
            text_color="black"
        ).pack(pady=10)
    
    def _refresh_profiles(self):
        """Refresh the profile list."""
        profiles = self.profile_manager.load_profiles()
        running_profiles = set(self.runners.keys())
        self.sidebar.refresh_profiles(profiles, running_profiles)
    
    def _on_profile_select(self, name: str):
        """Handle profile selection - switch to or create tab."""
        profile = self.profile_manager.get_profile(name)
        if not profile:
            return
        
        # If tab doesn't exist, create it
        if name not in self.dashboards:
            self._create_server_tab(name, profile)
        
        # Switch to the tab
        self.tabview.set(name)
        self.current_tab_profile = name
        
        log_info(f"Selected profile: {name}")
    
    def _create_server_tab(self, name: str, profile: dict):
        """Create a new tab for a server."""
        # Add tab
        tab = self.tabview.add(name)
        
        # Create dashboard for this server
        dashboard = DashboardFrame(
            tab,
            on_start=lambda: self._start_server(name),
            on_stop=lambda: self._stop_server(name),
            on_restart=lambda: self._restart_server(name),
            on_settings=lambda: self._open_settings(name),
            on_players=lambda: self._open_player_manager(name),
            on_bans=lambda: self._open_ban_manager(name),
            on_content=lambda: self._open_content_dialog(name),
            on_command=lambda cmd: self._send_command(name, cmd)
        )
        dashboard.pack(fill="both", expand=True)
        
        self.dashboards[name] = dashboard
        
        # Initialize dashboard with profile info
        info_text = f"Profile: {profile['name']} | Type: {profile['type']} | Version: {profile['version']} | Port: {profile['port']}"
        dashboard.set_profile_info(info_text)
        dashboard.append_console(f"Loaded profile {name}. Ready to start.\n")
        
        # Update address - use profile port directly to avoid stale server.properties
        props = self.config_manager.load_properties(
            os.path.join(profile['path'], "server.properties")
        )
        ip = props.get("server-ip", "")
        # Use profile port directly, not from server.properties (might be stale)
        port = profile['port']
        disp_ip = ip if ip and ip != "0.0.0.0" else "localhost"
        dashboard.set_address(f"{disp_ip}:{port}")
        
        # Enable controls
        dashboard.enable_profile_controls(profile['type'])
    
    # === Server Operations ===
    
    def _start_server(self, profile_name: str):
        """Start a specific server."""
        if profile_name in self.runners and self.runners[profile_name].is_running_flag:
            return  # Already running
        
        profile = self.profile_manager.get_profile(profile_name)
        if not profile:
            return
        
        # Check port conflict
        if not self._check_port_available(profile):
            self._show_warning(f"Port {profile['port']} is already in use by another server!")
            return
        
        # Check EULA
        if not self.config_manager.load_eula(profile['path']):
            self._show_eula_dialog(profile, profile_name)
            return
        
        dashboard = self.dashboards[profile_name]
        
        # Create runner
        runner = ServerRunner(
            profile,
            console_callback=lambda text: self._thread_safe_console_update(profile_name, text),
            stop_callback=lambda: self._thread_safe_stop_callback(profile_name)
        )
        
        self.runners[profile_name] = runner
        
        # Get timer settings
        props = self.config_manager.load_properties(
            os.path.join(profile['path'], "server.properties")
        )
        timer_enabled = props.get("mgr-timer-enabled", "false") == "true"
        timer_seconds = int(props.get("mgr-timer-seconds", "0"))
        
        # Update UI
        dashboard.set_server_starting()
        
        # Set ready callback
        def on_ready():
            self.after(0, lambda: dashboard.set_server_running())
            self.after(0, lambda: self.sidebar.update_profile_status(profile_name, True))
        
        runner.server_ready_callback = on_ready
        
        # Start server
        runner.start_server()
        self._start_performance_monitor(profile_name, timer_seconds if timer_enabled else 0)
        
        # Update sidebar status
        self.sidebar.update_profile_status(profile_name, True)
        
        log_info(f"Started server: {profile_name}")
    
    def _check_port_available(self, profile: dict) -> bool:
        """Check if port is not used by other running servers."""
        port = profile['port']
        for name, runner in self.runners.items():
            if runner.is_running_flag:
                other_profile = self.profile_manager.get_profile(name)
                if other_profile and other_profile['port'] == port and other_profile['name'] != profile['name']:
                    return False
        return True
    
    def _show_eula_dialog(self, profile, profile_name):
        """Show EULA acceptance dialog."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("EULA Agreement")
        dialog.geometry("400x250")
        dialog.transient(self)
        dialog.grab_set()
        
        ctk.CTkLabel(dialog, text="Minecraft EULA", 
                    font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(20, 10))
        ctk.CTkLabel(dialog, text="You must accept the Minecraft EULA to run this server.", 
                    wraplength=350).pack(pady=10)
        
        def accept():
            self.config_manager.save_eula(profile['path'], True)
            dialog.destroy()
            self._start_server(profile_name)
        
        ctk.CTkButton(dialog, text="I Accept", command=accept, fg_color="green").pack(pady=10)
        ctk.CTkButton(dialog, text="Cancel", command=dialog.destroy, fg_color="red").pack(pady=10)
    
    def _stop_server(self, profile_name: str):
        """Stop a specific server."""
        if profile_name not in self.runners:
            return
        
        runner = self.runners[profile_name]
        dashboard = self.dashboards[profile_name]
        
        dashboard.set_server_stopping()
        runner.stop_server()
        
        log_info(f"Stopping server: {profile_name}")
    
    def _restart_server(self, profile_name: str):
        """Restart a specific server."""
        if profile_name not in self.runners or not self.runners[profile_name].is_running_flag:
            return
        
        dashboard = self.dashboards[profile_name]
        dashboard.append_console("[System] Restarting server...\n")
        dashboard.set_server_stopping()
        
        runner = self.runners[profile_name]
        runner.stop_server()
        
        def wait_and_start():
            while runner.is_running_flag:
                time.sleep(0.5)
            self.after(1000, lambda: self._start_server(profile_name))
        
        threading.Thread(target=wait_and_start, daemon=True).start()
        log_info(f"Restarting server: {profile_name}")
    
    def _send_command(self, profile_name: str, cmd: str):
        """Send command to a specific server."""
        if profile_name in self.runners and cmd:
            self.runners[profile_name].write_command(cmd)
            self.dashboards[profile_name].append_console(f"> {cmd}\n")
    
    def _start_performance_monitor(self, profile_name: str, timer_seconds: int = 0):
        """Start performance monitoring for a specific server."""
        
        def monitor():
            runner = self.runners.get(profile_name)
            if not runner:
                return
            
            dashboard = self.dashboards.get(profile_name)
            if not dashboard:
                return
            
            start_time = time.time()
            timer_end_time = start_time + timer_seconds if timer_seconds > 0 else 0
            
            while runner.is_running_flag:
                if runner.process:
                    try:
                        proc = psutil.Process(runner.process.pid)
                        
                        # RAM
                        try:
                            mem_info = proc.memory_full_info()
                            mem_mb = int(mem_info.uss / 1024 / 1024)
                        except (AttributeError, psutil.AccessDenied):
                            mem_info = proc.memory_info()
                            mem_mb = int(mem_info.rss / 1024 / 1024)
                        
                        # Add child process memory
                        try:
                            for child in proc.children(recursive=True):
                                try:
                                    child_mem = child.memory_info()
                                    mem_mb += int(child_mem.rss / 1024 / 1024)
                                except (psutil.NoSuchProcess, psutil.AccessDenied):
                                    pass
                        except Exception:
                            pass
                        
                        max_ram = runner.profile.get('ram', 4)
                        
                        # Uptime
                        now = time.time()
                        uptime_sec = int(now - start_time)
                        
                        # Timer
                        timer_str = ""
                        if timer_seconds > 0 and timer_end_time > 0:
                            rem = int(timer_end_time - now)
                            if rem <= 0:
                                timer_str = "Timer: 00:00:00"
                                self.after(0, lambda: self._stop_server(profile_name))
                            else:
                                h = rem // 3600
                                m = (rem % 3600) // 60
                                s = rem % 60
                                timer_str = f"Timer: {h:02d}:{m:02d}:{s:02d}"
                        
                        self.after(0, lambda m=mem_mb, mx=max_ram, u=uptime_sec, t=timer_str:
                                  dashboard.update_stats(m, mx, u, t))
                        
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                time.sleep(1)
            
            # Reset on exit
            self.after(0, dashboard.reset_stats)
        
        threading.Thread(target=monitor, daemon=True).start()
    
    def _thread_safe_console_update(self, profile_name: str, text: str):
        """Thread-safe console update for specific server."""
        if profile_name in self.dashboards:
            self.after(0, self.dashboards[profile_name].append_console, text)
    
    def _thread_safe_stop_callback(self, profile_name: str):
        """Thread-safe stop callback for specific server."""
        def reset():
            if profile_name in self.dashboards:
                self.dashboards[profile_name].set_server_stopped()
                self.dashboards[profile_name].append_console("[System] Server stopped.\n")
            
            # Update sidebar status
            self.sidebar.update_profile_status(profile_name, False)
            
            # Clean up runner
            if profile_name in self.runners:
                del self.runners[profile_name]
        
        self.after(0, reset)
    
    def _show_warning(self, message: str):
        """Show a warning popup."""
        top = ctk.CTkToplevel(self)
        top.title("Warning")
        top.geometry("350x150")
        top.transient(self)
        ctk.CTkLabel(top, text=message, font=ctk.CTkFont(size=14), 
                    text_color="orange", wraplength=300).pack(pady=30)
        ctk.CTkButton(top, text="OK", command=top.destroy).pack(pady=10)
    
    # === Dialogs ===
    
    def _open_add_profile_dialog(self):
        """Open add profile dialog."""
        ProfileDialog(
            self,
            self.profile_manager,
            ServerDownloader,
            on_create=lambda name: (self._refresh_profiles(), self._on_profile_select(name)),
            position=(self.winfo_x(), self.winfo_y())
        )
    
    def _open_settings(self, profile_name: str):
        """Open settings dialog for specific profile."""
        profile = self.profile_manager.get_profile(profile_name)
        if not profile:
            return
        
        def on_save(new_props):
            # Sync port to profile if changed
            new_port = new_props.get("server-port")
            if new_port and new_port.isdigit() and int(new_port) != profile['port']:
                all_profiles = self.profile_manager.load_profiles()
                for p in all_profiles:
                    if p['name'] == profile_name:
                        p['port'] = int(new_port)
                        break
                self.profile_manager.save_profiles(all_profiles)
            
            # Refresh dashboard
            if profile_name in self.dashboards:
                dashboard = self.dashboards[profile_name]
                props = self.config_manager.load_properties(
                    os.path.join(profile['path'], "server.properties")
                )
                ip = props.get("server-ip", "")
                port = props.get("server-port", str(profile['port']))
                disp_ip = ip if ip and ip != "0.0.0.0" else "localhost"
                dashboard.set_address(f"{disp_ip}:{port}")
        
        def on_delete():
            success = self.profile_manager.delete_profile(profile['name'])
            if success:
                # Close tab
                if profile_name in self.dashboards:
                    self.tabview.delete(profile_name)
                    del self.dashboards[profile_name]
                
                # Stop runner if running
                if profile_name in self.runners:
                    self.runners[profile_name].stop_server()
                    del self.runners[profile_name]
                
                self._refresh_profiles()
        
        SettingsDialog(
            self,
            profile,
            self.config_manager,
            self.ddns,
            on_save=on_save,
            on_delete=on_delete
        )
    
    def _open_player_manager(self, profile_name: str):
        """Open player manager for specific server."""
        runner = self.runners.get(profile_name)
        PlayerManager(self, runner)
    
    def _open_ban_manager(self, profile_name: str):
        """Open ban manager for specific server."""
        profile = self.profile_manager.get_profile(profile_name)
        runner = self.runners.get(profile_name)
        if profile:
            BanManager(self, profile, runner)
    
    def _open_content_dialog(self, profile_name: str):
        """Open content dialog for specific server."""
        profile = self.profile_manager.get_profile(profile_name)
        if not profile:
            return
        
        ContentDialog(
            self,
            profile,
            AddonManager(),
            JarAnalyzer,
            AddonBrowser
        )
