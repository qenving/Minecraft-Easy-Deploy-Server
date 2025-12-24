"""
MiniGraph Widget
A simple line graph widget for displaying performance metrics
"""

import customtkinter as ctk
import datetime
from config import Colors


class MiniGraph(ctk.CTkFrame):
    """Compact line graph for real-time metrics display."""
    
    def __init__(self, master, width=200, height=80, max_points=60, color="#3498DB", **kwargs):
        super().__init__(master, width=width, height=height, **kwargs)
        
        self.max_points = max_points
        self.line_color = color
        self.canvas = ctk.CTkCanvas(
            self, 
            width=width, 
            height=height, 
            bg=Colors.BG_CARD, 
            highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)
        
        self.data = [0] * max_points
        self.timestamps = []
        self.width = width
        self.height = height
        self.max_val = 100
        
        # Tooltip
        self.tooltip = None
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", self._on_mouse_leave)

    def update_data(self, val, max_v=100):
        """Add new data point and redraw."""
        self.data.pop(0)
        self.data.append(val)
        
        # Store timestamp
        if len(self.timestamps) >= self.max_points:
            self.timestamps.pop(0)
        self.timestamps.append(datetime.datetime.now())
        
        self.max_val = max_v if max_v > 0 else 100
        self.draw()
    
    def _on_mouse_move(self, event):
        """Show tooltip on hover."""
        w = self.winfo_width()
        if w < 10:
            w = self.width
        
        step_x = w / (self.max_points - 1)
        index = int(event.x / step_x)
        
        if 0 <= index < len(self.data) and index < len(self.timestamps):
            val = self.data[index]
            timestamp = self.timestamps[index]
            time_str = timestamp.strftime("%H:%M:%S")
            self._show_tooltip(event.x, event.y, f"{int(val)} MB\n{time_str}")
    
    def _on_mouse_leave(self, event):
        """Hide tooltip."""
        self._hide_tooltip()
    
    def _show_tooltip(self, x, y, text):
        """Display tooltip at position."""
        self._hide_tooltip()
        self.tooltip = self.canvas.create_text(
            x, y - 20, 
            text=text, 
            fill="white", 
            font=("Arial", 10, "bold"),
            tags="tooltip"
        )
        # Background for tooltip
        bbox = self.canvas.bbox(self.tooltip)
        if bbox:
            self.canvas.create_rectangle(
                bbox[0] - 5, bbox[1] - 2,
                bbox[2] + 5, bbox[3] + 2,
                fill=Colors.BG_SIDEBAR, outline=Colors.BORDER_ACCENT, width=2,
                tags="tooltip_bg"
            )
            self.canvas.tag_raise(self.tooltip)
    
    def _hide_tooltip(self):
        """Remove tooltip."""
        self.canvas.delete("tooltip")
        self.canvas.delete("tooltip_bg")

    def draw(self):
        """Redraw the graph."""
        self.canvas.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10:
            w = self.width
        if h < 10:
            h = self.height
        
        step_x = w / (self.max_points - 1)
        
        # Grid lines
        for i in range(1, 4):
            y = i * (h / 4)
            self.canvas.create_line(0, y, w, y, fill=Colors.GRID_LINE, width=1)

        # Data points
        coords = []
        for i, val in enumerate(self.data):
            x = i * step_x
            ratio = val / self.max_val
            if ratio > 1:
                ratio = 1
            y = h - (ratio * h)
            coords.append(x)
            coords.append(y)
            
        if len(coords) >= 4:
            self.canvas.create_line(coords, fill=self.line_color, width=2, smooth=True)
    
    def reset(self):
        """Reset all data."""
        self.data = [0] * self.max_points
        self.timestamps = []
        self.draw()
