# MineManager Configuration
# Centralized constants and settings

import os

# ============== PATHS ==============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_FILE = "profiles.json"
INSTANCES_DIR = "instances"
DDNS_CONFIG_FILE = "ddns_config.json"
CACHE_DIR = "cache"

# ============== WINDOW ==============
WINDOW_TITLE = "Preman Minecraft"
WINDOW_SIZE = "1200x750"
SIDEBAR_WIDTH = 220

# ============== COLORS ==============
class Colors:
    # Scheme: Future Dark (Neon/Cyberpunk)
    
    # Backgrounds
    BG_MAIN = "#1A1A1A"      # Main Window
    BG_SIDEBAR = "#121212"   # Darker Sidebar
    BG_CARD = "#232323"      # Card/Container background
    BG_CARD_HOVER = "#2D2D2D"
    BG_CONSOLE = "#0F0F0F"   # Console Background
    
    # Accents
    ACCENT_PRIMARY = "#00E5FF"   # Neon Cyan (Primary Actions)
    ACCENT_HOVER = "#00B8D4"
    ACCENT_SECONDARY = "#D500F9" # Neon Purple
    ACCENT_DANGER = "#FF2E63"    # Neon Red (Stop/Danger)
    
    # Functional Colors
    GREEN = "#00E676"        # Success/Low Load
    GREEN_HOVER = "#00C853"  # Darker green for hover
    YELLOW = "#FFEA00"       # Warning/Medium Load
    RED = "#FF1744"          # Error/High Load
    RED_HOVER = "#D32F2F"    # Darker red for hover
    BLUE = "#2979FF"         # Info/Content
    
    # Text
    TEXT_PRIMARY = "#FFFFFF"
    TEXT_SECONDARY = "#B0B3BE"
    TEXT_ACCENT = "#00E5FF"
    TEXT_CONSOLE = "#00FF41" # Hacker Green
    
    # Borders & Lines
    BORDER_PRIMARY = "#333333"
    BORDER_ACCENT = "#00E5FF"
    SEPARATOR = "#242838"
    
    # Grid/Graph
    GRID_LINE = "#242838"
    GRAPH_LINE = "#00E5FF"
    
    # Status
    STATUS_RUNNING = "#00E676"
    STATUS_STOPPED = "#B0B3BE"
    STATUS_STARTING = "#FFEA00"
    STATUS_ERROR = "#FF1744"

# ============== ANIMATIONS ==============
class Animation:
    DURATION_FAST = 150  # ms
    DURATION_NORMAL = 300  # ms
    DURATION_SLOW = 500  # ms
    
    HOVER_SCALE = 1.05
    BUTTON_LIFT = 2  # pixels

# ============== SERVER ==============
DEFAULT_PORT = 25565
DEFAULT_RAM = 4
JAVA_XMX_FORMAT = "-Xmx{ram}G"

# ============== DDNS ==============
DDNS_UPDATE_INTERVAL = 300  # 5 minutes

# ============== PERFORMANCE ==============
GRAPH_MAX_POINTS = 60
GRAPH_HEIGHT = 80

# ============== SERVER TYPES ==============
SERVER_TYPES = ["Paper", "Purpur", "Vanilla", "Fabric"]
RAM_OPTIONS = ["2", "4", "6", "8", "12", "16", "24", "32"]
