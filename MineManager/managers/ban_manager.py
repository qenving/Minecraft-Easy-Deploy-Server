import customtkinter as ctk
import json
import os

class BanManager(ctk.CTkToplevel):
    def __init__(self, master, profile, runner):
        super().__init__(master)
        self.profile = profile
        self.runner = runner
        self.title("Banned Players")
        self.geometry("500x400")
        self.transient(master)
        self.grab_set()

        # Header
        ctk.CTkLabel(self, text="Banned Players", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        
        # List
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self.load_banned_players()

    def load_banned_players(self):
        # Clear
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        
        banned_path = os.path.join(self.profile['path'], "banned-players.json")
        
        if not os.path.exists(banned_path):
            ctk.CTkLabel(self.scroll_frame, text="No banned players.", text_color="gray").pack(pady=20)
            return
        
        try:
            with open(banned_path, 'r') as f:
                banned_list = json.load(f)
        except:
            ctk.CTkLabel(self.scroll_frame, text="Error reading ban list.", text_color="red").pack(pady=20)
            return
        
        if not banned_list:
            ctk.CTkLabel(self.scroll_frame, text="No banned players.", text_color="gray").pack(pady=20)
            return
        
        for entry in banned_list:
            self._build_ban_row(entry, banned_path, banned_list)

    def _build_ban_row(self, entry, banned_path, banned_list):
        row = ctk.CTkFrame(self.scroll_frame)
        row.pack(fill="x", pady=2)
        
        # Info
        info_frame = ctk.CTkFrame(row, fg_color="transparent")
        info_frame.pack(side="left", padx=10, fill="both", expand=True)
        
        name = entry.get('name', 'Unknown')
        reason = entry.get('reason', 'No reason')
        
        ctk.CTkLabel(info_frame, text=name, font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        ctk.CTkLabel(info_frame, text=f"Reason: {reason}", font=ctk.CTkFont(size=10), text_color="gray").pack(anchor="w")
        
        # Unban button
        def unban():
            # Remove from list
            banned_list.remove(entry)
            
            # Save
            try:
                with open(banned_path, 'w') as f:
                    json.dump(banned_list, f, indent=4)
                
                # Also send command if server is running
                if self.runner and self.runner.is_running_flag:
                    self.runner.write_command(f"pardon {name}")
                
                # Refresh
                self.load_banned_players()
            except Exception as e:
                print(f"Unban error: {e}")
        
        ctk.CTkButton(row, text="Unban", command=unban, width=80, fg_color="#27AE60", hover_color="#1E8449").pack(side="right", padx=5)
