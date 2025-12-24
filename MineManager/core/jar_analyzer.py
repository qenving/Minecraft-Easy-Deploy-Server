import zipfile
import yaml
import json
import os

class JarAnalyzer:
    def analyze(self, jar_path):
        """
        Analyzes a jar file to determine if it is a Paper Plugin or Fabric Mod.
        Returns a dict with metadata.
        """
        result = {
            "valid": False,
            "type": "Unknown",
            "name": "Unknown",
            "version": "Unknown",
            "api": None, # For plugins
            "depends": [], # For fabric
            "error": None
        }

        if not os.path.exists(jar_path) or not jar_path.endswith(".jar"):
            result["error"] = "Invalid file"
            return result

        try:
            with zipfile.ZipFile(jar_path, 'r') as z:
                # Check for plugin.yml (Paper/Spigot)
                if "plugin.yml" in z.namelist():
                    try:
                        with z.open("plugin.yml") as f:
                            data = yaml.safe_load(f)
                            result["valid"] = True
                            result["type"] = "Plugin"
                            result["name"] = data.get("name", "Unknown")
                            result["version"] = str(data.get("version", "Unknown"))
                            result["api"] = data.get("api-version", "Unknown")
                            # Some plugins use 'depend' or 'softdepend'
                            return result
                    except Exception as e:
                        result["error"] = f"Failed to parse plugin.yml: {e}"
                        return result

                # Check for fabric.mod.json (Fabric)
                elif "fabric.mod.json" in z.namelist():
                    try:
                        with z.open("fabric.mod.json") as f:
                            data = json.load(f)
                            result["valid"] = True
                            result["type"] = "Mod"
                            result["name"] = data.get("name", data.get("id", "Unknown"))
                            result["version"] = data.get("version", "Unknown")
                            result["depends"] = data.get("depends", {})
                            return result
                    except Exception as e:
                        result["error"] = f"Failed to parse fabric.mod.json: {e}"
                        return result
                
                else:
                    result["error"] = "No plugin.yml or fabric.mod.json found"
                    return result

        except zipfile.BadZipFile:
            result["error"] = "Corrupt or invalid Jar file"
        except Exception as e:
            result["error"] = str(e)
        
        return result
