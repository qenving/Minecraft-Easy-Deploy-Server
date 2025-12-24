"""
Console Widget
Server output display and command input
"""

import customtkinter as ctk
from config import Colors


class ConsoleWidget(ctk.CTkFrame):
    """Console for displaying server output and sending commands."""
    
    def __init__(self, master, on_command_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.on_command_callback = on_command_callback
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Console Output with border for polished look
        self.console_frame = ctk.CTkFrame(
            self,
            fg_color=Colors.BG_CONSOLE,
            corner_radius=8,
            border_width=1,
            border_color=Colors.BORDER_PRIMARY
        )
        self.console_frame.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        self.console_frame.grid_columnconfigure(0, weight=1)
        self.console_frame.grid_rowconfigure(0, weight=1)
        
        self.textbox = ctk.CTkTextbox(
            self.console_frame, 
            activate_scrollbars=True, 
            fg_color=Colors.BG_CONSOLE, 
            text_color=Colors.TEXT_CONSOLE,
            font=ctk.CTkFont(family="Consolas", size=12),
            corner_radius=0
        )
        self.textbox.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        self.textbox.configure(state="disabled")  # Read-only
        
        # Input Area
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.grid(row=1, column=0, sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        self.cmd_entry = ctk.CTkEntry(
            self.input_frame, 
            placeholder_text="Enter command...",
            fg_color=Colors.BG_CARD,
            text_color=Colors.TEXT_PRIMARY,
            placeholder_text_color=Colors.TEXT_SECONDARY
        )
        self.cmd_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.cmd_entry.bind("<Return>", lambda event: self._send_command())
        
        self.btn_send = ctk.CTkButton(
            self.input_frame, 
            text="Send", 
            width=60, 
            fg_color=Colors.ACCENT_PRIMARY,
            text_color="black",
            hover_color=Colors.ACCENT_HOVER,
            command=self._send_command
        )
        self.btn_send.grid(row=0, column=1)
    
    def append(self, text: str):
        """Append text to console output with aggressive auto-scroll."""
        self.textbox.configure(state="normal")
        self.textbox.insert("end", text)
        self.textbox.see("end")  # Scroll to end
        self.textbox.yview_moveto(1.0)  # Force scroll to bottom
        self.textbox.configure(state="disabled")
    
    def clear(self):
        """Clear all console output."""
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.configure(state="disabled")
    
    def _send_command(self):
        """Send command to callback."""
        cmd = self.cmd_entry.get()
        if cmd and self.on_command_callback:
            self.on_command_callback(cmd)
            self.cmd_entry.delete(0, "end")
    
    def get_entry(self) -> ctk.CTkEntry:
        """Get the command entry widget."""
        return self.cmd_entry
