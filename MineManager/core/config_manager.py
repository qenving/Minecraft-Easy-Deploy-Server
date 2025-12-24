import os

class ConfigManager:
    DEFAULT_PROPERTIES = {
        "server-port": "25565",
        "motd": "A Minecraft Server",
        "max-players": "20",
        "online-mode": "true",
        "difficulty": "easy",
        "gamemode": "survival",
        "white-list": "false",
        "enable-command-block": "false",
        "spawn-protection": "16",
        "view-distance": "10"
    }

    def load_properties(self, file_path):
        """Reads server.properties file into a dictionary."""
        props = self.DEFAULT_PROPERTIES.copy()
        
        if not os.path.exists(file_path):
            return props

        try:
            with open(file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, value = line.split("=", 1)
                        props[key.strip()] = value.strip()
        except Exception as e:
            print(f"Error reading properties: {e}")
        
        return props

    def save_properties(self, file_path, props_dict):
        """Writes dictionary back to server.properties."""
        lines = []
        lines.append("#Minecraft server properties")
        lines.append("#(Edited by MineManager)")
        
        # Sort or keep order? Sorting is cleaner usually
        for key in sorted(props_dict.keys()):
            val = props_dict[key]
            lines.append(f"{key}={val}")
            
        try:
            with open(file_path, 'w') as f:
                f.write("\n".join(lines))
            return True, None
        except Exception as e:
            return False, str(e)

    def load_eula(self, server_path):
        """Checks if eula.txt exists and is set to true."""
        eula_path = os.path.join(server_path, "eula.txt")
        if not os.path.exists(eula_path):
            return False
        
        try:
            with open(eula_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    # Skip comments and empty lines
                    if not line or line.startswith("#"):
                        continue
                    # Parse key=value format
                    if "=" in line:
                        key, value = line.split("=", 1)
                        if key.strip().lower() == "eula" and value.strip().lower() == "true":
                            return True
        except Exception as e:
            print(f"Error reading eula.txt: {e}")
        return False

    def save_eula(self, server_path, accepted):
        """Creates or updates eula.txt."""
        from datetime import datetime
        eula_path = os.path.join(server_path, "eula.txt")
        try:
            with open(eula_path, 'w') as f:
                f.write("#By changing the setting below to TRUE you are indicating your agreement to our EULA (https://aka.ms/MinecraftEULA).\n")
                f.write(f"#{datetime.now().strftime('%a %b %d %H:%M:%S %Z %Y')}\n")
                f.write(f"eula={'true' if accepted else 'false'}\n")
            return True, ""
        except Exception as e:
            return False, str(e)
