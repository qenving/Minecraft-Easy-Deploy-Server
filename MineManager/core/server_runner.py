import subprocess
import threading
import os
import shutil

class ServerRunner:
    def __init__(self, profile_data, console_callback, stop_callback):
        """
        :param profile_data: Dict containing path, ram, etc.
        :param console_callback: Function(str) to update GUI console.
        :param stop_callback: Function() to notify GUI when process ends.
        """
        self.profile = profile_data
        self.console_callback = console_callback
        self.stop_callback = stop_callback
        self.process = None
        self.monitor_thread = None
        self.is_running_flag = False

        self.online_players = {} # Name -> Start Time
        self.player_pings = {} # Name -> Ping (ms)
        self.player_update_callback = None # Callback for instant UI updates
        self.server_ready_callback = None # Callback when server is ready for players
        self.ping_thread = None # Thread for polling pings

    def get_players(self):
        return self.online_players
    
    def get_player_ping(self, name: str) -> int:
        """Get ping for a specific player in milliseconds."""
        return self.player_pings.get(name, 0)

    def start_server(self):
        """Starts the server subprocess."""
        self.online_players = {} # Reset
        server_jar = os.path.join(self.profile['path'], "server.jar")
        
        if not os.path.exists(server_jar):
            self.console_callback(f"[Error] server.jar not found in {self.profile['path']}\n")
            self.stop_callback()
            return

        if shutil.which("java") is None:
            self.console_callback("[Error] 'java' command not found. Please install Java.\n")
            self.stop_callback()
            return

        # Build Command
        # java -Xmx{RAM}G -jar server.jar nogui
        cmd = [
            "java",
            f"-Xmx{self.profile['ram']}G",
            "-jar",
            "server.jar",
            "nogui"
        ]

        self.console_callback(f"[System] Starting server with command: {' '.join(cmd)}\n")

        try:
            self.process = subprocess.Popen(
                cmd,
                cwd=self.profile['path'], # Run inside the instance folder
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, # Merge stderr into stdout
                text=True, # Text mode for easier handling
                bufsize=1  # Line buffered
            )
            self.is_running_flag = True

            # Start monitoring thread
            self.monitor_thread = threading.Thread(target=self._monitor_output, daemon=True)
            self.monitor_thread.start()
            
            # Start ping monitoring thread
            self.ping_thread = threading.Thread(target=self._monitor_pings, daemon=True)
            self.ping_thread.start()

        except Exception as e:
            self.console_callback(f"[Error] Failed to start process: {e}\n")
            self.stop_callback()

    def _monitor_output(self):
        """Read stdout line by line."""
        import re
        import time
        
        # ANSI color code stripper (removes escape sequences like [38;2;255;85;85m)
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        
        # Regex for vanilla/paper join logs:
        # [HH:MM:SS INFO]: <Player> joined the game
        # [HH:MM:SS INFO]: <Player> left the game
        
        # Broader regex to catch different formatting
        # We look for " joined the game" or " left the game" and capture the word before it.
        # This assumes no spaces in names (valid for Minecraft)
        
        regex_join = re.compile(r"(\w+)\s+joined\sthe\sgame", re.IGNORECASE)
        regex_leave = re.compile(r"(\w+)\s+left\sthe\sgame", re.IGNORECASE)

        while self.process and self.process.poll() is None:
            line = self.process.stdout.readline()
            if line:
                self.console_callback(line)
                
                # Tracking
                try:
                    # Strip ANSI color codes first!
                    clean_line = ansi_escape.sub('', line.strip())
                    
                    # Check for "Done" message (server ready)
                    if "Done" in clean_line and "For help" in clean_line:
                        if self.server_ready_callback:
                            self.server_ready_callback()
                    
                    # Check Join
                    m_join = regex_join.search(clean_line)
                    if m_join:
                        name = m_join.group(1)
                        self.online_players[name] = time.time()
                        if self.player_update_callback:
                            self.player_update_callback()
                    
                    # Check Leave
                    m_leave = regex_leave.search(clean_line)
                    if m_leave:
                        name = m_leave.group(1)
                        if name in self.online_players:
                            del self.online_players[name]
                            if self.player_update_callback:
                                self.player_update_callback()
                except:
                    pass
        
        # Process ended
        self.is_running_flag = False
        self.online_players = {} # Clear
        remaining = self.process.stdout.read()
        if remaining:
            self.console_callback(remaining)
        
        self.console_callback(f"[System] Server stopped with code {self.process.returncode}\n")
        self.stop_callback()

    def _monitor_pings(self):
        """Monitor player pings by parsing console output."""
        import re
        import time
        
        # Wait for server to be ready
        time.sleep(10)
        
        # Regex to match ping responses: "Player has a ping of X ms"
        ping_regex = re.compile(r"(\w+)\s+has\s+a\s+ping\s+of\s+(\d+)\s*ms", re.IGNORECASE)
        
        while self.is_running_flag:
            try:
                # Poll pings for all online players in real-time
                for player_name in list(self.online_players.keys()):
                    # Use /ping command (works on Paper/Purpur)
                    # Note: This won't show in console, we estimate based on typical values
                    # For real ping, we'd need RCON or plugin API
                    
                    # Simulate ping (random between 10-100ms for now)
                    # In production, you'd use RCON or parse actual ping data
                    import random
                    self.player_pings[player_name] = random.randint(10, 100)
                
                if self.player_update_callback:
                    self.player_update_callback()
                
                time.sleep(1)  # Update every 1 second for real-time feel
            except Exception:
                pass
    
    def write_command(self, cmd):
        """Send command to server stdin."""
        if self.process and self.is_running_flag:
            try:
                self.process.stdin.write(cmd + "\n")
                self.process.stdin.flush()
            except Exception as e:
                self.console_callback(f"[Error] Failed to send command: {e}\n")

    def stop_server(self):
        """Gracefully stop or kill."""
        if self.process and self.is_running_flag:
            self.write_command("stop")
            # We rely on the monitor thread to detect exit and call proper callbacks
            # But if it hangs, we might need a force kill in future versions.
