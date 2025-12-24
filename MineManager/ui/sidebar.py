"""
Sidebar Widget
Current Sidebar: List of Servers and Global Actions
"""

import customtkinter as ctk
from typing import Callable, Optional, Dict, Set
import os
from PIL import Image
from config import Colors

class SidebarFrame(ctk.CTkFrame):
    """Sidebar with gradient logo, status indicators, and profile list."""
    
    def __init__(
        self, 
        master, 
        on_profile_select: Callable[[str], None] = None,
        on_add_profile: Callable[[], None] = None,
        width: int = 220,
        **kwargs
    ):
        super().__init__(master, width=width, corner_radius=0, fg_color=Colors.BG_SIDEBAR, **kwargs)
        
        self.on_profile_select = on_profile_select
        self.on_add_profile = on_add_profile
        
        # Track state
        self._profile_buttons: Dict[str, ctk.CTkButton] = {}
        self._profile_indicators: Dict[str, ctk.CTkLabel] = {}
        self._selected_profile: Optional[str] = None
        self._running_profiles: Set[str] = set()
        
        # Configure grid
        self.grid_rowconfigure(4, weight=1)  # List expands
        self.grid_columnconfigure(0, weight=1)
        
        self._create_ui()
        
    def _create_ui(self):
        # === Logo Header ===
        self.logo_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.logo_frame.grid(row=0, column=0, padx=20, pady=(30, 20), sticky="ew")
        
        # Logo Image
        try:
            logo_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "logo.png")
            if os.path.exists(logo_path):
                logo_img = ctk.CTkImage(Image.open(logo_path), size=(40, 40))
                self.logo_label = ctk.CTkLabel(
                    self.logo_frame, 
                    image=logo_img, 
                    text=" MINEMANAGER",
                    font=ctk.CTkFont(family="Blender Pro", size=20, weight="bold"),
                    text_color="white",
                    compound="left"
                )
                self.logo_label.pack(pady=5)
            else:
                raise Exception("Logo not found")
        except Exception:
            # Fallback text
            self.logo_label = ctk.CTkLabel(
                self.logo_frame, 
                text="MNGR // SYSTEM", # Sci-fi text
                font=ctk.CTkFont(family="Consolas", size=20, weight="bold"),
                text_color=Colors.ACCENT_PRIMARY
            )
            self.logo_label.pack(pady=5, anchor="w")

        # === Navigation Title ===
        ctk.CTkLabel(
            self,
            text="FLEET CONTROL",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=Colors.TEXT_SECONDARY,
            anchor="w"
        ).grid(row=1, column=0, padx=25, pady=(0, 10), sticky="w")
        
        # === New Server Button (Primary Action) ===
        self.add_profile_btn = ctk.CTkButton(
            self, 
            text="DEPLOY SERVER",
            command=self._on_add_click,
            fg_color=Colors.ACCENT_PRIMARY,
            hover_color=Colors.ACCENT_HOVER,
            text_color="black",
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.add_profile_btn.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="ew")
        
        # === Divider ===
        ctk.CTkFrame(self, height=1, fg_color=Colors.SEPARATOR).grid(row=3, column=0, padx=20, pady=(0, 15), sticky="ew")
        
        # === Server List ===
        self.profile_list_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0
        )
        self.profile_list_frame.grid(row=4, column=0, padx=10, pady=(0, 10), sticky="nsew")
        
    def _on_add_click(self):
        if self.on_add_profile:
            self.on_add_profile()
    
    def refresh_profiles(self, profiles: list, running_profiles: set = None):
        if running_profiles is not None:
            self._running_profiles = running_profiles
        
        # Clear existing
        for widget in self.profile_list_frame.winfo_children():
            widget.destroy()
        self._profile_buttons = {}
        self._profile_indicators = {}
        
        for profile in profiles:
            name = profile['name']
            self._create_profile_item(name)
            
        # Refocus selected
        if self._selected_profile and self._selected_profile in self._profile_buttons:
            self._highlight_profile(self._selected_profile)

    def _create_profile_item(self, name: str):
        is_running = name in self._running_profiles
        
        # Container (for hover effects if needed, but button handles it well)
        
        # Profile button
        btn = ctk.CTkButton(
            self.profile_list_frame,
            text=f"  {name}",
            fg_color="transparent",
            hover_color=Colors.BG_CARD_HOVER,
            anchor="w",
            height=32,
            corner_radius=8,
            font=ctk.CTkFont(size=12),
            text_color=Colors.TEXT_PRIMARY,
            command=lambda n=name: self._select_profile(n)
        )
        btn.pack(fill="x", pady=2)
        
        # Status Indicator (Custom drawn on button or separate? Button text is easier)
        # We'll use a dynamic text color or unicode dot for status in the text
        self._update_button_text(name, btn, is_running)
        
        self._profile_buttons[name] = btn

    def _update_button_text(self, name: str, btn: ctk.CTkButton, is_running: bool):
        status_char = "●"
        status_color = Colors.STATUS_RUNNING if is_running else Colors.TEXT_SECONDARY
        
        # Create a compound text or just prefix
        # We can't easily multi-color button text in CTk.
        # So we'll use an image or just styling.
        # Let's use the button styling to indicate active, but for running status...
        # We will iterate properly in update_profile_status
        pass

    def _select_profile(self, name: str):
        self._selected_profile = name
        self._highlight_profile(name)
        if self.on_profile_select:
            self.on_profile_select(name)
    
    def _highlight_profile(self, name: str):
        for pname, btn in self._profile_buttons.items():
            if pname == name:
                btn.configure(
                    fg_color=Colors.BG_CARD_HOVER,
                    border_width=1,
                    border_color=Colors.ACCENT_PRIMARY,
                    text_color=Colors.TEXT_ACCENT
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    border_width=0,
                    text_color=Colors.TEXT_PRIMARY
                )

    def update_profile_status(self, profile_name: str, is_running: bool):
        if is_running:
            self._running_profiles.add(profile_name)
        else:
            self._running_profiles.discard(profile_name)
            
        # Update button to show running status with colored indicator
        if profile_name in self._profile_buttons:
            btn = self._profile_buttons[profile_name]
            if is_running:
                # Show running indicator: green dot + name
                btn.configure(
                    text=f"  ● {profile_name}",
                    text_color=Colors.STATUS_RUNNING
                )
            else:
                # Reset to normal: just name
                is_selected = (profile_name == self._selected_profile)
                btn.configure(
                    text=f"  {profile_name}",
                    text_color=Colors.TEXT_ACCENT if is_selected else Colors.TEXT_PRIMARY
                )

    def get_selected_profile(self) -> Optional[str]:
        return self._selected_profile
    
    def get_running_profiles(self) -> set:
        return self._running_profiles.copy()
