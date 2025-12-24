"""
Profile Dialog
Create new server profile dialog
"""

import customtkinter as ctk
import threading
from typing import Callable
from config import Colors


class ProfileDialog(ctk.CTkToplevel):
    """Dialog for creating a new server profile."""
    
    def __init__(
        self, 
        master, 
        profile_manager,
        downloader_class,
        on_create: Callable[[str], None] = None,
        position: tuple = None
    ):
        super().__init__(master, fg_color=Colors.BG_MAIN)
        
        self.profile_manager = profile_manager
        self.downloader_class = downloader_class
        self.on_create = on_create
        
        self.title("Add New Profile")
        
        # Position near parent
        if position:
            self.geometry(f"450x650+{position[0]+100}+{position[1]+100}")
        else:
            self.geometry("450x650")
        
        self.transient(master)
        self.grab_set()
        
        self._create_widgets()
        
        # Load initial versions
        self.after(100, lambda: self._update_versions("Paper"))
    
    def _create_widgets(self):
        """Create dialog widgets."""
        
        # Header
        ctk.CTkLabel(self, text="Create Server Profile", 
                    font=ctk.CTkFont(size=18, weight="bold")).pack(pady=20)
        
        # Name Entry
        self.entry_name = ctk.CTkEntry(self, placeholder_text="Profile Name")
        self.entry_name.pack(pady=10, padx=20, fill="x")
        
        # Server Type
        ctk.CTkLabel(self, text="Server Type:", anchor="w").pack(padx=25, fill="x")
        
        self.type_var = ctk.StringVar(value="Paper")
        self.type_menu = ctk.CTkOptionMenu(
            self, 
            variable=self.type_var, 
            values=["Paper", "Purpur", "Vanilla", "Fabric"], 
            command=self._update_versions
        )
        self.type_menu.pack(pady=5, padx=20, fill="x")
        
        # Version
        ctk.CTkLabel(self, text="Version:", anchor="w").pack(padx=25, fill="x")
        self.ver_menu = ctk.CTkOptionMenu(self, values=["Select Type First"])
        self.ver_menu.pack(pady=5, padx=20, fill="x")
        
        # Port
        self.entry_port = ctk.CTkEntry(self, placeholder_text="Port (e.g., 25565)")
        self.entry_port.pack(pady=10, padx=20, fill="x")
        
        # IP Address Selection
        ctk.CTkLabel(self, text="Server IP:", anchor="w").pack(padx=25, fill="x")
        
        # Get local IPs
        import socket
        local_ips = ["0.0.0.0 (All Interfaces)", "127.0.0.1 (Localhost)"]
        try:
            hostname = socket.gethostname()
            host_ips = socket.gethostbyname_ex(hostname)[2]
            for ip in host_ips:
                if ip not in ["127.0.0.1"]:
                    local_ips.append(f"{ip} (Local)")
        except Exception:
            pass
        
        local_ips.append("Custom...")
        
        self.ip_var = ctk.StringVar(value="0.0.0.0 (All Interfaces)")
        self.ip_menu = ctk.CTkOptionMenu(
            self, 
            variable=self.ip_var,
            values=local_ips,
            command=self._on_ip_change
        )
        self.ip_menu.pack(pady=5, padx=20, fill="x")
        
        # Custom IP entry (hidden by default)
        self.custom_ip_entry = ctk.CTkEntry(self, placeholder_text="Enter custom IP...")
        self.custom_ip_entry.pack(pady=5, padx=20, fill="x")
        self.custom_ip_entry.pack_forget()  # Hide initially
        
        # RAM
        ctk.CTkLabel(self, text="RAM (GB):", anchor="w").pack(padx=25, fill="x")
        self.ram_menu = ctk.CTkOptionMenu(self, values=["2", "4", "6", "8", "12", "16", "24", "32"])
        self.ram_menu.pack(pady=5, padx=20, fill="x")
        self.ram_menu.set("4")
        
        # Progress
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=(10, 0), padx=20, fill="x")
        self.progress_bar.pack_forget()  # Hide initially
        
        self.status_lbl = ctk.CTkLabel(self, text="", text_color=Colors.TEXT_SECONDARY)
        self.status_lbl.pack(pady=5)
        
        self.error_label = ctk.CTkLabel(self, text="", text_color=Colors.RED)
        self.error_label.pack(pady=5)
        
        # Create Button
        self.btn_create = ctk.CTkButton(
            self, 
            text="Create Profile", 
            command=self._submit, 
            fg_color=Colors.ACCENT_PRIMARY,
            text_color="black",
            hover_color=Colors.ACCENT_HOVER
        )
        self.btn_create.pack(pady=20)
    
    def _update_versions(self, choice):
        """Fetch available versions for selected server type."""
        self.ver_menu.set("Loading...")
        self.ver_menu.configure(state="disabled")
        
        def fetch():
            downloader = self.downloader_class()
            # Expect result as (versions_list, error_message)
            result = downloader.get_versions(choice)
            
            # Unpack result safely (handle legacy list return if needed, though we updated it)
            if isinstance(result, tuple) and len(result) == 2:
                vers, error_msg = result
            else:
                vers, error_msg = result, None

            def update_menu():
                if vers:
                    self.ver_menu.configure(values=vers)
                    self.ver_menu.set(vers[0])
                    self.ver_menu.configure(state="normal")
                else:
                    msg = error_msg if error_msg else "Error"
                    self.ver_menu.set(msg)
                    self.ver_menu.configure(values=[msg], state="normal")
            
            self.after(0, update_menu)
        
        threading.Thread(target=fetch, daemon=True).start()
    
    def _on_ip_change(self, choice):
        """Handle IP selection change."""
        if "Custom..." in choice:
            self.custom_ip_entry.pack(pady=5, padx=20, fill="x")
        else:
            self.custom_ip_entry.pack_forget()
    
    def _get_selected_ip(self) -> str:
        """Get the selected IP address."""
        choice = self.ip_var.get()
        
        if "Custom..." in choice:
            return self.custom_ip_entry.get().strip()
        elif "0.0.0.0" in choice:
            return "0.0.0.0"
        elif "127.0.0.1" in choice:
            return "127.0.0.1"
        else:
            # Extract IP from "192.168.x.x (Local)" format
            return choice.split(" ")[0]

    
    def _submit(self):
        """Create the profile."""
        name = self.entry_name.get().strip()
        v_type = self.type_var.get()
        version = self.ver_menu.get()
        port = self.entry_port.get().strip()
        ram = self.ram_menu.get()
        
        # Validation
        if not name or not port:
            self.error_label.configure(text="Name and Port are required!")
            return
        
        if version in ["Loading...", "Error", "Select Type First"]:
            self.error_label.configure(text="Please wait for versions to load.")
            return
        
        if not port.isdigit():
            self.error_label.configure(text="Port must be a number.")
            return
        
        # Create profile
        err = self.profile_manager.create_profile(name, v_type, version, int(port), int(ram))
        if err:
            self.error_label.configure(text=err)
            return
        
        # Get profile and save IP to server.properties
        profile = self.profile_manager.get_profile(name)
        selected_ip = self._get_selected_ip()
        
        # Save IP to server.properties (will be created during download)
        # Store it temporarily so we can set it after download
        self._selected_ip = selected_ip
        
        self.entry_name.configure(state="disabled")
        self.btn_create.configure(state="disabled", text="Setting up...")
        self.progress_bar.pack(pady=(10, 0), padx=20, fill="x")
        
        threading.Thread(
            target=self._download_thread,
            args=(name, v_type, version, profile['path']),
            daemon=True
        ).start()
    
    def _download_thread(self, name, v_type, version, path):
        """Download server in background."""
        downloader = self.downloader_class()
        
        def update_ui(msg, val):
            def safe_update():
                try:
                    if self.status_lbl.winfo_exists():
                        self.status_lbl.configure(text=msg, text_color=Colors.ACCENT_PRIMARY)
                    if self.progress_bar.winfo_exists():
                        self.progress_bar.set(val)
                except Exception:
                    pass
            
            try:
                self.after(0, safe_update)
            except Exception:
                pass
        
        success, err = downloader.download_server(v_type, version, path, update_ui)
        
        if success:
            self.after(0, lambda: self._on_success(name))
        else:
            self.after(0, lambda: self.error_label.configure(text=f"Download Failed: {err}"))
    
    def _on_success(self, name):
        """Handle successful profile creation."""
        # Save IP to server.properties
        if hasattr(self, '_selected_ip') and self._selected_ip:
            try:
                import os
                from core.config_manager import ConfigManager
                
                profile = self.profile_manager.get_profile(name)
                if profile:
                    props_path = os.path.join(profile['path'], "server.properties")
                    config_mgr = ConfigManager()
                    props = config_mgr.load_properties(props_path)
                    props['server-ip'] = self._selected_ip
                    config_mgr.save_properties(props_path, props)
            except Exception:
                pass  # Silently fail if can't save IP
        
        if self.on_create:
            self.on_create(name)
        self.destroy()
