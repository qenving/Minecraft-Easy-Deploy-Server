"""
Content Dialog
Mods/Plugins manager dialog
"""

import customtkinter as ctk
import tkinter.filedialog as fd
from typing import Callable
from config import Colors


class ContentDialog(ctk.CTkToplevel):
    """Dialog for managing mods and plugins."""
    
    def __init__(
        self, 
        master, 
        profile: dict, 
        addon_manager,
        jar_analyzer_class,
        addon_browser_class,
        on_change: Callable = None
    ):
        super().__init__(master, fg_color=Colors.BG_MAIN)
        
        self.profile = profile
        self.addon_manager = addon_manager
        self.jar_analyzer_class = jar_analyzer_class
        self.addon_browser_class = addon_browser_class
        self.on_change = on_change
        
        folder_name = addon_manager.get_target_folder(profile)
        self.title(f"Content Manager - {profile['name']}")
        self.geometry("600x500")
        self.transient(master)
        self.grab_set()
        
        # List Area
        self.list_frame = ctk.CTkScrollableFrame(
            self, 
            label_text=f"Installed {folder_name.capitalize() if folder_name else 'Content'}"
        )
        self.list_frame.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Button Frame
        button_frame = ctk.CTkFrame(self, fg_color="transparent")
        button_frame.pack(fill="x", padx=15, pady=10)
        
        ctk.CTkButton(
            button_frame, 
            text="Import .jar", 
            command=self._import_file
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        ctk.CTkButton(
            button_frame, 
            text="Browse Online", 
            fg_color=Colors.BLUE, 
            hover_color=Colors.BLUE_HOVER, 
            command=self._open_browser
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Initial load
        self._refresh_list()
    
    def _refresh_list(self):
        """Refresh the addon list."""
        for w in self.list_frame.winfo_children():
            w.destroy()
        
        addons = self.addon_manager.list_addons(self.profile)
        
        if not addons:
            ctk.CTkLabel(self.list_frame, text="No addons found.", text_color="gray").pack(pady=20)
            return
        
        for addon in addons:
            self._build_addon_row(addon)
    
    def _build_addon_row(self, addon):
        """Build a row for an addon."""
        f = ctk.CTkFrame(self.list_frame)
        f.pack(fill="x", pady=2)
        
        name_lbl = ctk.CTkLabel(f, text=addon['name'], anchor="w")
        name_lbl.pack(side="left", padx=10, fill="x", expand=True)
        
        def toggle():
            self.addon_manager.toggle_addon(self.profile, addon)
            self._refresh_list()
            if self.on_change:
                self.on_change()
        
        btn_text = "Disable" if addon['enabled'] else "Enable"
        btn_col = Colors.STATUS_STOPPED if addon['enabled'] else Colors.GREEN
        ctk.CTkButton(f, text=btn_text, width=80, fg_color=btn_col, command=toggle).pack(side="right", padx=5)
        
        def delete():
            if self.addon_manager.delete_addon(self.profile, addon['filename']):
                self._refresh_list()
                if self.on_change:
                    self.on_change()
        
        ctk.CTkButton(
            f, text="Del", width=40, fg_color=Colors.RED, hover_color=Colors.RED_HOVER, command=delete
        ).pack(side="right", padx=5)
    
    def _import_file(self):
        """Import a jar file."""
        file_path = fd.askopenfilename(filetypes=[("JAR Files", "*.jar")])
        if not file_path:
            return
        
        # Analyze jar
        analyzer = self.jar_analyzer_class()
        res = analyzer.analyze(file_path)
        
        if not res["valid"]:
            self._show_error("Invalid File", res.get("error", "Unknown Error"))
            return
        
        # Show verification dialog
        self._show_install_confirm(file_path, res)
    
    def _show_error(self, title, message):
        """Show error popup."""
        err_win = ctk.CTkToplevel(self)
        err_win.geometry("300x150")
        err_win.title(title)
        ctk.CTkLabel(err_win, text=title, text_color=Colors.RED, 
                    font=ctk.CTkFont(weight="bold")).pack(pady=10)
        ctk.CTkLabel(err_win, text=message, wraplength=250).pack(pady=5)
    
    def _show_install_confirm(self, file_path, res):
        """Show installation confirmation dialog."""
        conf = ctk.CTkToplevel(self)
        conf.title(f"Install {res['type']}?")
        conf.geometry("350x300")
        conf.transient(self)
        conf.grab_set()
        
        ctk.CTkLabel(conf, text=f"Verify {res['type']}", 
                    font=ctk.CTkFont(size=18, weight="bold")).pack(pady=15)
        
        # Metadata
        info_frame = ctk.CTkFrame(conf, fg_color="transparent")
        info_frame.pack(pady=10)
        
        def row(k, v):
            r = ctk.CTkFrame(info_frame, fg_color="transparent")
            r.pack(fill="x")
            ctk.CTkLabel(r, text=k+":", width=100, anchor="e", 
                        font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            ctk.CTkLabel(r, text=str(v), anchor="w").pack(side="left", padx=5)
        
        row("Name", res['name'])
        row("Version", res['version'])
        if res.get('api'):
            row("Target API", res['api'])
        
        # Compatibility warning
        server_ver = self.profile['version']
        plugin_api = str(res.get('api', ''))
        
        if res['type'] == 'Plugin' and plugin_api:
            main_ver = ".".join(server_ver.split(".")[:2])
            if main_ver not in plugin_api and plugin_api not in main_ver:
                ctk.CTkLabel(conf, text="⚠ Version mismatch detected!", 
                            text_color="orange").pack(pady=5)
        
        def do_install():
            succ, err = self.addon_manager.install_addon(self.profile, file_path)
            if succ:
                self._refresh_list()
                if self.on_change:
                    self.on_change()
                conf.destroy()
            else:
                ctk.CTkLabel(conf, text=f"Install Failed: {err}", text_color="red").pack(pady=5)
        
        ctk.CTkButton(conf, text="Install Now", command=do_install, fg_color=Colors.GREEN, hover_color=Colors.GREEN_HOVER).pack(pady=10)
        ctk.CTkButton(conf, text="Cancel", command=conf.destroy, fg_color=Colors.BG_CARD, hover_color=Colors.BG_CARD_HOVER).pack(pady=5)
    
    def _open_browser(self):
        """Open online addon browser."""
        self.addon_browser_class(self, self.profile, self._refresh_list)
