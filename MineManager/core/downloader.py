import requests
import os
import json
import shutil
from config import CACHE_DIR, BASE_DIR

class ServerDownloader:
    def download_server(self, server_type, version, dest_folder, status_callback):
        """
        Downloads server jar to dest_folder/server.jar.
        :param status_callback: func(str, float) -> update message and progress (0.0 to 1.0)
        """
        try:
            url = self._get_download_url(server_type, version, status_callback)
            if not url:
                return False, "Could not resolve download URL."

            # Determine cache path
            if not os.path.exists(os.path.join(BASE_DIR, CACHE_DIR)):
                os.makedirs(os.path.join(BASE_DIR, CACHE_DIR))

            # Generate a unique filename for the cache
            # We need the filename from url to be sure, or construct one
            cache_name = f"{server_type.lower()}-{version}.jar"
            cache_path = os.path.join(BASE_DIR, CACHE_DIR, cache_name)
            
            dest_path = os.path.join(dest_folder, "server.jar")

            # Check if in cache
            if os.path.exists(cache_path):
                status_callback("Found in cache! Copying...", 1.0)
                shutil.copy2(cache_path, dest_path)
                status_callback("Setup Complete!", 1.0)
                return True, None

            # Not in cache, download to cache first
            status_callback(f"Downloading {server_type} {version}...", 0.1)
            
            # Using stream=True with timeout
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            block_size = 32768  # 32KB chunks
            wrote = 0
            last_percent = 0
            
            # Download to cache_path
            with open(cache_path, 'wb') as f:
                for chunk in response.iter_content(block_size):
                    if chunk:
                        f.write(chunk)
                        wrote += len(chunk)
                        if total_size > 0:
                            progress = 0.1 + (0.8 * (wrote / total_size)) # 10% to 90%
                            current_percent = int((wrote / total_size) * 100)
                            
                            # Only update UI if integer percentage changes to prevent event flood
                            if current_percent > last_percent:
                                status_callback(f"Downloading... {current_percent}%", progress)
                                last_percent = current_percent
            
            # Copy from cache to dest
            status_callback("Finalizing...", 0.95)
            shutil.copy2(cache_path, dest_path)
            
            status_callback("Download Complete!", 1.0)
            return True, None

        except requests.exceptions.Timeout:
            return False, "Connection timed out."
        except Exception as e:
            return False, str(e)

    def _get_download_url(self, server_type, version, status_callback):
        status_callback(f"Resolving URL for {server_type}...", 0.05)
        
        try:
            if server_type.lower() == "paper":
                # PaperMC API
                api_url = f"https://api.papermc.io/v2/projects/paper/versions/{version}/builds"
                r = requests.get(api_url, timeout=15)
                if r.status_code != 200: return None
                data = r.json()
                # Get latest build
                builds = data.get('builds', [])
                if not builds: return None
                latest_build = builds[-1]
                build_num = latest_build['build'] if isinstance(latest_build, dict) else latest_build
                file_name = latest_build['downloads']['application']['name'] if isinstance(latest_build, dict) else f"paper-{version}-{build_num}.jar"
                
                return f"https://api.papermc.io/v2/projects/paper/versions/{version}/builds/{build_num}/downloads/{file_name}"

            elif server_type.lower() == "purpur":
                # Purpur API
                return f"https://api.purpurmc.org/v2/purpur/{version}/latest/download"

            elif server_type.lower() == "vanilla":
                # Mojang Manifest
                manifest_url = "https://piston-meta.mojang.com/mc/game/version_manifest.json"
                r = requests.get(manifest_url, timeout=15)
                data = r.json()
                
                version_url = None
                for v in data.get('versions', []):
                    if v['id'] == version:
                        version_url = v['url']
                        break
                
                if not version_url: return None
                
                # Get Version JSON
                r2 = requests.get(version_url, timeout=15)
                v_data = r2.json()
                return v_data['downloads']['server']['url']

            elif server_type.lower() == "fabric":
                # Fabric Installer
                loader_url = "https://meta.fabricmc.net/v2/versions/loader"
                r = requests.get(loader_url, timeout=15)
                loaders = r.json()
                if not loaders: return None
                latest_loader = loaders[0]['version']
                
                # Get latest installer version
                installer_url = "https://meta.fabricmc.net/v2/versions/installer"
                r2 = requests.get(installer_url, timeout=15)
                installers = r2.json()
                if not installers: return None
                latest_installer = installers[0]['version']
                
                return f"https://meta.fabricmc.net/v2/versions/loader/{version}/{latest_loader}/{latest_installer}/server/jar"

        except Exception as e:
            print(f"Error resolving URL: {e}")
            return None
        
        return None

    def get_versions(self, server_type):
        """
        Fetch available versions list for the given type.
        :return: (list of versions, error message or None)
        """
        try:
            if server_type.lower() == "paper":
                r = requests.get("https://api.papermc.io/v2/projects/paper", timeout=15)
                if r.status_code == 200:
                    # Reverse to get latest first
                    return r.json().get("versions", [])[::-1], None

            elif server_type.lower() == "purpur":
                r = requests.get("https://api.purpurmc.org/v2/purpur", timeout=15)
                if r.status_code == 200:
                    return r.json().get("versions", [])[::-1], None

            elif server_type.lower() == "vanilla":
                r = requests.get("https://piston-meta.mojang.com/mc/game/version_manifest.json", timeout=15)
                if r.status_code == 200:
                    versions = []
                    for v in r.json().get("versions", []):
                        if v["type"] == "release":
                            versions.append(v["id"])
                    # Already latest first
                    return versions, None

            elif server_type.lower() == "fabric":
                r = requests.get("https://meta.fabricmc.net/v2/versions/game", timeout=15)
                if r.status_code == 200:
                    versions = []
                    for v in r.json():
                        if v.get("stable", False):
                            versions.append(v["version"])
                    return versions, None

        except requests.exceptions.ConnectionError:
            return [], "No Internet Connection"
        except requests.exceptions.Timeout:
            return [], "Connection Timed Out"
        except Exception as e:
            return [], f"Error: {str(e)}"
        
        return [], "Unknown Error"
