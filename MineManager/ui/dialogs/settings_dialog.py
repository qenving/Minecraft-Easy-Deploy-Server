"""
Settings Dialog
Server configuration dialog
"""

import customtkinter as ctk
import os
import socket
from PIL import Image
from typing import Callable
from config import Colors


class SettingsDialog(ctk.CTkToplevel):
    """Dialog for editing server settings."""
    
    def __init__(
        self, 
        master, 
        profile: dict, 
        config_manager, 
        ddns_manager,
        on_save: Callable = None,
        on_delete: Callable = None
    ):
        super().__init__(master, fg_color=Colors.BG_MAIN)
        
        self.profile = profile
        self.config_manager = config_manager
        self.ddns_manager = ddns_manager
        self.on_save = on_save
        self.on_delete = on_delete
        
        self.title(f"Settings - {profile['name']}")
        self.geometry("600x700")
        self.transient(master)
        self.grab_set()
        
        # Load properties
        self.props_path = os.path.join(profile['path'], "server.properties")
        self.properties = config_manager.load_properties(self.props_path)
        self.eula_accepted = config_manager.load_eula(profile['path'])
        
        # Widget tracking
        self.widget_map = {}
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create all dialog widgets."""
        
        # EULA Switch
        self.eula_var = ctk.BooleanVar(value=self.eula_accepted)
        ctk.CTkSwitch(self, text="Accept Minecraft EULA", variable=self.eula_var).pack(pady=10)
        
        # Tabs
        tabview = ctk.CTkTabview(self)
        tabview.pack(fill="both", expand=True, padx=10, pady=10)
        
        tab_gen = tabview.add("General")
        tab_game = tabview.add("Gameplay")
        tab_net = tabview.add("Network")
        tab_adv = tabview.add("Advanced")
        
        # Scrollable frames
        frame_gen = ctk.CTkScrollableFrame(tab_gen, fg_color="transparent")
        frame_gen.pack(fill="both", expand=True)
        
        frame_game = ctk.CTkScrollableFrame(tab_game, fg_color="transparent")
        frame_game.pack(fill="both", expand=True)
        
        frame_net = ctk.CTkScrollableFrame(tab_net, fg_color="transparent")
        frame_net.pack(fill="both", expand=True)
        
        frame_adv = ctk.CTkScrollableFrame(tab_adv, fg_color="transparent")
        frame_adv.pack(fill="both", expand=True)
        
        # === Server Icon ===
        self._create_icon_section(frame_gen)
        
        # === General Options ===
        self._add_control(frame_gen, "MOTD", "motd")
        self._add_control(frame_gen, "Max Players", "max-players")
        self._add_control(frame_gen, "Whitelist", "white-list", "switch")
        self._add_control(frame_gen, "Online Mode", "online-mode", "switch")
        self._add_control(frame_gen, "Command Blocks", "enable-command-block", "switch")
        
        # === Timer Settings ===
        self._create_timer_section(frame_gen)
        
        # === Gameplay ===
        self._add_control(frame_game, "Gamemode", "gamemode", "option", 
                         ["survival", "creative", "adventure", "spectator"])
        self._add_control(frame_game, "Difficulty", "difficulty", "option", 
                         ["peaceful", "easy", "normal", "hard"])
        self._add_control(frame_game, "Hardcore", "hardcore", "switch")
        self._add_control(frame_game, "PvP", "pvp", "switch")
        self._add_control(frame_game, "View Distance", "view-distance")
        self._add_control(frame_game, "Level Seed", "level-seed")
        
        # === Network ===
        self._add_control(frame_net, "Server Port", "server-port")
        
        # Local IP detection
        local_ips = self._get_local_ips()
        self._add_control(frame_net, "Server IP", "server-ip", "option", local_ips)
        
        # DDNS Section
        self._create_ddns_section(frame_net)
        
        # === Advanced (remaining properties) ===
        used_keys = list(self.widget_map.keys())
        for k, v in self.properties.items():
            if k not in used_keys and k != "rcon.password":
                self._add_control(frame_adv, k, k)
        
        # Save Button
        ctk.CTkButton(self, text="Save Settings", command=self._save, fg_color=Colors.GREEN, hover_color=Colors.GREEN_HOVER).pack(pady=10)
        
        # Danger Zone
        ctk.CTkLabel(self, text="- Danger Zone -", text_color=Colors.RED, 
                    font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(20, 5))
        ctk.CTkButton(self, text="Delete Profile", command=self._confirm_delete, 
                     fg_color=Colors.RED, hover_color=Colors.RED_HOVER).pack(pady=(0, 20))
    
    def _create_icon_section(self, parent):
        """Create server icon section."""
        ctk.CTkLabel(parent, text="Server Icon", 
                    font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5))
        
        icon_frame = ctk.CTkFrame(parent, fg_color="transparent")
        icon_frame.pack(fill="x", padx=10, pady=5)
        
        self.icon_path = os.path.join(self.profile['path'], "server-icon.png")
        
        self.lbl_icon = ctk.CTkLabel(icon_frame, text="No Icon", width=64, height=64, fg_color="black")
        self.lbl_icon.pack(side="left", padx=10)
        self._load_icon_preview()
        
        btn_frame = ctk.CTkFrame(icon_frame, fg_color="transparent")
        btn_frame.pack(side="left", fill="both", expand=True)
        
        ctk.CTkButton(btn_frame, text="Upload Image", command=self._upload_icon, width=100).pack(pady=2)
        ctk.CTkButton(btn_frame, text="Remove", command=self._remove_icon, 
                     fg_color=Colors.RED, hover_color=Colors.RED_HOVER, width=100).pack(pady=2)
    
    def _load_icon_preview(self):
        """Load and display server icon."""
        if os.path.exists(self.icon_path):
            try:
                img = ctk.CTkImage(Image.open(self.icon_path), size=(64, 64))
                self.lbl_icon.configure(image=img, text="")
                self.lbl_icon.image = img
            except Exception:
                self.lbl_icon.configure(image=None, text="Error")
        else:
            self.lbl_icon.configure(image=None, text="No Icon")
    
    def _upload_icon(self):
        """Upload new server icon."""
        import tkinter.filedialog as fd
        path = fd.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
        if path:
            try:
                img = Image.open(path)
                img = img.resize((64, 64))
                img.save(self.icon_path, "PNG")
                self._load_icon_preview()
            except Exception as e:
                print(f"Icon Error: {e}")
    
    def _remove_icon(self):
        """Remove server icon."""
        if os.path.exists(self.icon_path):
            os.remove(self.icon_path)
            self._load_icon_preview()
    
    def _create_timer_section(self, parent):
        """Create session timer section."""
        ctk.CTkLabel(parent, text="Session Timer", 
                    font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5))
        
        timer_frame = ctk.CTkFrame(parent)
        timer_frame.pack(fill="x", pady=5)
        
        t_en = self.properties.get("mgr-timer-enabled", "false") == "true"
        t_sec = int(self.properties.get("mgr-timer-seconds", "0"))
        
        self.timer_enabled_var = ctk.BooleanVar(value=t_en)
        ctk.CTkSwitch(timer_frame, text="Enable Timer (Restart Required)", 
                     variable=self.timer_enabled_var).pack(pady=5, padx=10, anchor="w")
        
        time_input_f = ctk.CTkFrame(timer_frame, fg_color="transparent")
        time_input_f.pack(fill="x", padx=10, pady=5)
        
        # Parse time
        cur_h = t_sec // 3600
        cur_m = (t_sec % 3600) // 60
        cur_s = t_sec % 60
        
        self.ent_h = self._add_time_entry(time_input_f, "Hours", cur_h)
        self.ent_m = self._add_time_entry(time_input_f, "Mins", cur_m)
        self.ent_s = self._add_time_entry(time_input_f, "Secs", cur_s)
    
    def _add_time_entry(self, parent, label, value):
        """Add a time entry field."""
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(side="left", padx=5)
        ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=10)).pack()
        e = ctk.CTkEntry(f, width=50)
        e.insert(0, str(value))
        e.pack()
        return e
    
    def _get_timer_seconds(self):
        """Get total timer seconds."""
        try:
            h = int(self.ent_h.get())
            m = int(self.ent_m.get())
            s = int(self.ent_s.get())
            return h * 3600 + m * 60 + s
        except ValueError:
            return 0
    
    def _create_ddns_section(self, parent):
        """Create Cloudflare DDNS section."""
        ctk.CTkLabel(parent, text="Cloudflare DDNS", 
                    font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(15, 5))
        
        ddns_frame = ctk.CTkFrame(parent)
        ddns_frame.pack(fill="x", pady=5)
        
        config = self.ddns_manager.config
        
        self.ddns_enabled_var = ctk.BooleanVar(value=config.get("enabled", False))
        ctk.CTkSwitch(ddns_frame, text="Enable Auto-Update", 
                     variable=self.ddns_enabled_var).pack(pady=5, padx=10, anchor="w")
        
        self.ddns_token = self._add_ddns_input(ddns_frame, "API Token", config.get("api_token", ""), "*")
        self.ddns_zone = self._add_ddns_input(ddns_frame, "Zone ID", config.get("zone_id", ""))
        self.ddns_record = self._add_ddns_input(ddns_frame, "Record Name", config.get("record_name", ""))
    
    def _add_ddns_input(self, parent, label, value, show=None):
        """Add a DDNS input field."""
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=2, padx=10)
        ctk.CTkLabel(f, text=label, width=100, anchor="w").pack(side="left")
        e = ctk.CTkEntry(f, show=show)
        e.insert(0, value)
        e.pack(side="right", fill="x", expand=True)
        return e
    
    def _get_local_ips(self):
        """Get list of local IP addresses."""
        try:
            hostname = socket.gethostname()
            local_ips = socket.gethostbyname_ex(hostname)[2]
            local_ips.insert(0, "")  # Empty for auto
            if "0.0.0.0" not in local_ips:
                local_ips.insert(1, "0.0.0.0")
        except Exception:
            local_ips = ["", "0.0.0.0", "127.0.0.1"]
        return local_ips
    
    def _add_control(self, parent, label, key, kind="entry", options=None):
        """Add a property control."""
        val = self.properties.get(key, "")
        
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=2)
        ctk.CTkLabel(f, text=label, width=150, anchor="w").pack(side="left")
        
        if kind == "switch":
            var = ctk.BooleanVar(value=(val.lower() == "true"))
            w = ctk.CTkSwitch(f, text="", variable=var, onvalue=True, offvalue=False)
            w.pack(side="right")
            self.widget_map[key] = ('switch', var)
        elif kind == "option":
            var = ctk.StringVar(value=val if val in options else options[0])
            w = ctk.CTkOptionMenu(f, variable=var, values=options)
            w.pack(side="right", fill="x", expand=True)
            self.widget_map[key] = ('entry', w)
        else:
            w = ctk.CTkEntry(f)
            w.insert(0, str(val))
            w.pack(side="right", fill="x", expand=True)
            self.widget_map[key] = ('entry', w)
    
    def _save(self):
        """Save all settings."""
        # Save EULA
        self.config_manager.save_eula(self.profile['path'], self.eula_var.get())
        
        # Save DDNS
        self.ddns_manager.save_config(
            self.ddns_token.get().strip(),
            self.ddns_zone.get().strip(),
            self.ddns_record.get().strip(),
            self.ddns_enabled_var.get()
        )
        
        # Collect properties
        new_props = self.properties.copy()
        for key, (kind, widget) in self.widget_map.items():
            if kind == "switch":
                new_props[key] = "true" if widget.get() else "false"
            else:
                new_props[key] = str(widget.get()).strip()
        
        # Timer properties
        new_props["mgr-timer-enabled"] = "true" if self.timer_enabled_var.get() else "false"
        new_props["mgr-timer-seconds"] = str(self._get_timer_seconds())
        
        # Save to file
        success, err = self.config_manager.save_properties(self.props_path, new_props)
        if not success:
            print(f"Error saving: {err}")
            return
        
        if self.on_save:
            self.on_save(new_props)
        
        self.destroy()
    
    def _confirm_delete(self):
        """Show delete confirmation dialog."""
        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirm Delete")
        confirm.geometry("350x200")
        confirm.transient(self)
        confirm.grab_set()
        
        ctk.CTkLabel(confirm, text=f"Are you sure you want to delete\n'{self.profile['name']}'?", 
                    font=ctk.CTkFont(size=16, weight="bold")).pack(pady=20)
        ctk.CTkLabel(confirm, text="This action cannot be undone.\nAll server files will be lost.", 
                    text_color="red").pack(pady=5)
        
        def do_delete():
            if self.on_delete:
                self.on_delete()
            confirm.destroy()
            self.destroy()
        
        ctk.CTkButton(confirm, text="DELETE FOREVER", fg_color=Colors.RED, 
                     hover_color=Colors.RED_HOVER, command=do_delete).pack(pady=20)
