import json
import os
import time
import shutil
from typing import List, Dict, Optional

PROFILES_FILE = "profiles.json"
INSTANCES_DIR = "instances"

class ProfileManager:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.profiles_path = os.path.join(base_dir, PROFILES_FILE)
        self.instances_path = os.path.join(base_dir, INSTANCES_DIR)
        
        self._ensure_paths()
        self.cleanup_profiles()

    def _ensure_paths(self):
        """Ensure necessary directories and files exist."""
        if not os.path.exists(self.instances_path):
            os.makedirs(self.instances_path)
            
        if not os.path.exists(self.profiles_path):
            self.save_profiles([])

    def load_profiles(self) -> List[Dict]:
        """Load profiles from the JSON file."""
        try:
            with open(self.profiles_path, 'r') as f:
                data = json.load(f)
                return data.get("profiles", [])
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def save_profiles(self, profiles: List[Dict]):
        """Save the list of profiles to the JSON file."""
        with open(self.profiles_path, 'w') as f:
            json.dump({"profiles": profiles}, f, indent=4)

    def cleanup_profiles(self):
        """Remove profiles whose instance directories no longer exist."""
        profiles = self.load_profiles()
        valid_profiles = []
        changed = False
        
        for p in profiles:
            if os.path.exists(p.get('path', '')):
                valid_profiles.append(p)
            else:
                print(f"[ProfileManager] Removing stale profile: {p.get('name')} (Path not found)")
                changed = True
        
        if changed:
            self.save_profiles(valid_profiles)

    def delete_profile(self, name: str) -> bool:
        """Delete a profile and its instance directory."""
        profiles = self.load_profiles()
        
        # Find and remove profile
        profile_to_delete = None
        for p in profiles:
            if p['name'] == name:
                profile_to_delete = p
                profiles.remove(p)
                break
        
        if not profile_to_delete:
            return False
        
        # Save updated profiles
        self.save_profiles(profiles)
        
        # Try to delete instance directory (silently fail if files are in use)
        instance_path = profile_to_delete['path']
        if os.path.exists(instance_path):
            try:
                # First attempt - normal delete
                shutil.rmtree(instance_path)
            except PermissionError:
                # Files in use - try force delete with retry
                try:
                    time.sleep(0.5)  # Wait a bit
                    shutil.rmtree(instance_path, ignore_errors=True)
                except Exception:
                    # Still failed - silently ignore
                    # Directory will be orphaned but profile is removed from list
                    pass
            except Exception:
                # Any other error - silently ignore
                pass
        
        return True

    def create_profile(self, name: str, server_type: str, version: str, port: int, ram: int) -> Optional[str]:
        """
        Create a new profile entry and its directory.
        Returns error message if failed, None if success.
        """
        if not name:
            return "Profile name cannot be empty."
        
        # Check for duplicates
        current_profiles = self.load_profiles()
        for p in current_profiles:
            if p['name'] == name:
                return f"Profile '{name}' already exists."

        # Create instance folder
        instance_folder = os.path.join(self.instances_path, name)
        try:
            os.makedirs(instance_folder, exist_ok=False)
        except FileExistsError:
            return f"Directory for '{name}' already exists in instances/."
        except OSError as e:
            return f"Failed to create directory: {e}"

        # Add profile
        new_profile = {
            "name": name,
            "type": server_type,
            "version": version,
            "port": int(port),
            "ram": int(ram),
            "path": instance_folder # Absolute path to this instance
        }
        
        current_profiles.append(new_profile)
        self.save_profiles(current_profiles)
        return None

    def get_profile(self, name: str) -> Optional[Dict]:
        profiles = self.load_profiles()
        for p in profiles:
            if p['name'] == name:
                return p
        return None
