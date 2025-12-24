import os
import shutil

class AddonManager:
    def get_target_folder(self, profile):
        """Returns the folder name (mods/plugins) or None if vanilla."""
        t = profile['type'].lower()
        if t in ["paper", "purpur"]:
            return "plugins"
        elif t == "fabric":
            return "mods"
        return None

    def get_addon_path(self, profile):
        sub = self.get_target_folder(profile)
        if not sub: return None
        return os.path.join(profile['path'], sub)

    def list_addons(self, profile):
        """
        Returns list of dicts:
        {'name': 'MyMod.jar', 'enabled': True/False, 'filename': 'actual_filename'}
        """
        folder = self.get_addon_path(profile)
        if not folder or not os.path.exists(folder):
            return []
        
        addons = []
        for f in os.listdir(folder):
            if f.endswith(".jar"):
                addons.append({'name': f, 'enabled': True, 'filename': f})
            elif f.endswith(".jar.disabled"):
                real_name = f.replace(".disabled", "")
                addons.append({'name': real_name, 'enabled': False, 'filename': f})
        
        return sorted(addons, key=lambda x: x['name'])

    def toggle_addon(self, profile, addon_entry):
        folder = self.get_addon_path(profile)
        if not folder: return
        
        old_path = os.path.join(folder, addon_entry['filename'])
        
        if addon_entry['enabled']:
            # Disable it: name.jar -> name.jar.disabled
            new_name = addon_entry['filename'] + ".disabled"
        else:
            # Enable it: name.jar.disabled -> name.jar
            new_name = addon_entry['filename'].replace(".disabled", "")

        new_path = os.path.join(folder, new_name)
        
        try:
            os.rename(old_path, new_path)
            return True, None
        except Exception as e:
            return False, str(e)

    def install_addon(self, profile, source_file):
        folder = self.get_addon_path(profile)
        if not folder: return False, "Not supported"
        
        if not os.path.exists(folder):
            os.makedirs(folder)
            
        try:
            shutil.copy(source_file, folder)
            return True, None
        except Exception as e:
            return False, str(e)

    def delete_addon(self, profile, filename):
        folder = self.get_addon_path(profile)
        if not folder: return False
        
        path = os.path.join(folder, filename)
        try:
            if os.path.exists(path):
                os.remove(path)
                return True
        except:
            pass
        return False
