import customtkinter as ctk
import threading
import time
import os
import json
import requests
from PIL import Image
from io import BytesIO

class PlayerManager(ctk.CTkToplevel):
    def __init__(self, master, runner):
        super().__init__(master)
        self.runner = runner
        self.title("Player Manager")
        self.geometry("600x500")
        self.transient(master)
        self.grab_set()

        # Header
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(self.header_frame, text="Online Players", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        
        # Search
        self.entry_search = ctk.CTkEntry(self.header_frame, placeholder_text="Search player...", width=200)
        self.entry_search.pack(side="right")
        self.entry_search.bind("<KeyRelease>", lambda e: self.update_list())

        # Player List (Scrollable)
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Register callback with runner for instant updates
        if self.runner and hasattr(self.runner, 'player_update_callback'):
            self.runner.player_update_callback = lambda: self.after(0, self.update_list)
        
        # Track time labels for smooth updates
        self.player_time_labels = {}  # name -> label widget
        self.player_ping_labels = {}  # name -> ping label widget
        
        self.update_list()
        self.start_time_updater()

    def start_time_updater(self):
        """Update playtime display every second WITHOUT rebuilding list"""
        if self.winfo_exists():
            # Only update time labels, don't rebuild
            self.update_time_labels()
            self.after(1000, self.start_time_updater)
    
    def update_time_labels(self):
        """Update only the time labels for existing players"""
        if not self.runner or not self.runner.is_running_flag:
            return
        
        players = self.runner.get_players()
        for name, join_time in players.items():
            # Update time
            if name in self.player_time_labels:
                label = self.player_time_labels[name]
                if label.winfo_exists():
                    now = time.time()
                    elapsed = int(now - join_time)
                    h = elapsed // 3600
                    m = (elapsed % 3600) // 60
                    s = elapsed % 60
                    time_str = f"{h}h {m}m" if h > 0 else f"{m}m {s}s"
                    label.configure(text=f"Time: {time_str}")
            
            # Update ping
            if name in self.player_ping_labels:
                ping_label = self.player_ping_labels[name]
                if ping_label.winfo_exists():
                    ping = self.runner.get_player_ping(name)
                    if ping < 0:
                        ping_label.configure(text="Ping: N/A", text_color="#95A5A6")
                    else:
                        ping_color = "#2ECC71" if ping < 50 else "#F39C12" if ping < 100 else "#E74C3C"
                        ping_label.configure(text=f"Ping: {ping}ms", text_color=ping_color)

    def update_list(self):
        if not self.winfo_exists(): return
        try:
            # Clear current list
            for widget in self.scroll_frame.winfo_children():
                widget.destroy()
            
            # Clear time label tracking
            self.player_time_labels = {}
            self.player_ping_labels = {}

            if not self.runner or not getattr(self.runner, 'is_running_flag', False):
                 ctk.CTkLabel(self.scroll_frame, text="Server Offline.\nStart server to see players.", text_color="gray").pack(pady=20)
                 return

            players = self.runner.get_players() # Dict {name: start_time}
            query = self.entry_search.get().lower()
            
            if not players:
                ctk.CTkLabel(self.scroll_frame, text="No players online.", text_color="gray").pack(pady=20)
                return

            for name, join_time in players.items():
                if query and query not in name.lower():
                    continue
                    
                self._build_player_row(name, join_time)
        except Exception as e:
            # Ignore UI errors if window closing
            pass

    def _build_player_row(self, name, join_time):
        row = ctk.CTkFrame(self.scroll_frame)
        row.pack(fill="x", pady=2)
        
        # Info
        info_frame = ctk.CTkFrame(row, fg_color="transparent")
        info_frame.pack(side="left", padx=10, fill="y")
        
        ctk.CTkLabel(info_frame, text=name, font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        
        # Playtime
        now = time.time()
        elapsed = int(now - join_time)
        h = elapsed // 3600
        m = (elapsed % 3600) // 60
        s = elapsed % 60
        time_str = f"{h}h {m}m" if h > 0 else f"{m}m {s}s"
        
        time_label = ctk.CTkLabel(info_frame, text=f"Time: {time_str}", font=ctk.CTkFont(size=11), text_color="gray")
        time_label.pack(anchor="w")
        
        # Ping
        ping = self.runner.get_player_ping(name) if self.runner else 0
        if ping < 0:
            ping_str = "Ping: N/A"
            ping_color = "#95A5A6"  # Gray for N/A
        else:
            ping_color = "#2ECC71" if ping < 50 else "#F39C12" if ping < 100 else "#E74C3C"
            ping_str = f"Ping: {ping}ms"
        ping_label = ctk.CTkLabel(info_frame, text=ping_str, font=ctk.CTkFont(size=11), text_color=ping_color)
        ping_label.pack(anchor="w")
        
        # Store reference for smooth updates
        self.player_time_labels[name] = time_label
        self.player_ping_labels[name] = ping_label

        # Actions
        actions_frame = ctk.CTkFrame(row, fg_color="transparent")
        actions_frame.pack(side="right", padx=5)
        
        # Check if player is OP
        is_op = self.is_player_op(name)
        
        def kick():
            self.runner.write_command(f"kick {name}")
        
        def ban():
            # Create dialog for ban reason
            dialog = ctk.CTkToplevel(self)
            dialog.title("Ban Player")
            dialog.geometry("400x200")
            dialog.transient(self)
            dialog.grab_set()
            
            ctk.CTkLabel(dialog, text=f"Ban {name}?", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
            
            ctk.CTkLabel(dialog, text="Reason (optional):").pack(pady=5)
            reason_entry = ctk.CTkEntry(dialog, width=300, placeholder_text="Enter ban reason...")
            reason_entry.pack(pady=5)
            
            def confirm_ban():
                reason = reason_entry.get().strip()
                if reason:
                    self.runner.write_command(f"ban {name} {reason}")
                else:
                    self.runner.write_command(f"ban {name}")
                dialog.destroy()
            
            def cancel():
                dialog.destroy()
            
            btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
            btn_frame.pack(pady=20)
            
            ctk.CTkButton(btn_frame, text="Ban", command=confirm_ban, fg_color="#C0392B", hover_color="#922B21", width=100).pack(side="left", padx=5)
            ctk.CTkButton(btn_frame, text="Cancel", command=cancel, fg_color="gray", width=100).pack(side="left", padx=5)
            
        def op():
            self.runner.write_command(f"op {name}")
            # Refresh after short delay to let server process the command
            self.after(500, self.update_list)
        
        def deop():
            self.runner.write_command(f"deop {name}")
            # Refresh after short delay to let server process the command
            self.after(500, self.update_list)

        ctk.CTkButton(actions_frame, text="Kick", command=kick, width=40, fg_color="#C0392B", hover_color="#922B21").pack(side="left", padx=2)
        ctk.CTkButton(actions_frame, text="Ban", command=ban, width=40, fg_color="#7B241C", hover_color="#641E16").pack(side="left", padx=2)
        
        # OP button - disabled if already OP
        btn_op = ctk.CTkButton(actions_frame, text="OP", command=op, width=40, fg_color="#8E44AD", hover_color="#6C3483")
        btn_op.pack(side="left", padx=2)
        if is_op:
            btn_op.configure(state="disabled")
        
        # Deop button - disabled if NOT OP
        btn_deop = ctk.CTkButton(actions_frame, text="Deop", command=deop, width=40, fg_color="#95A5A6", hover_color="#7F8C8D")
        btn_deop.pack(side="left", padx=2)
        if not is_op:
            btn_deop.configure(state="disabled")
    
    def is_player_op(self, name):
        """Check if player is an operator by reading ops.json"""
        if not self.runner or not hasattr(self.runner, 'profile'):
            return False
        
        ops_path = os.path.join(self.runner.profile['path'], "ops.json")
        
        if not os.path.exists(ops_path):
            return False
        
        try:
            with open(ops_path, 'r') as f:
                ops_list = json.load(f)
            
            # Check if player name is in ops list
            for op_entry in ops_list:
                if op_entry.get('name', '').lower() == name.lower():
                    return True
        except:
            pass
        
        return False
