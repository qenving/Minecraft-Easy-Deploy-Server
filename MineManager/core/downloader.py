import requests
import os
import json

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

            status_callback(f"Downloading {server_type} {version}...", 0.1)
            
            dest_path = os.path.join(dest_folder, "server.jar")
            
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            block_size = 8192
            wrote = 0
            
            with open(dest_path, 'wb') as f:
                for chunk in response.iter_content(block_size):
                    if chunk:
                        f.write(chunk)
                        wrote += len(chunk)
                        if total_size > 0:
                            progress = 0.1 + (0.9 * (wrote / total_size))
                            status_callback(f"Downloading... {int(progress*100)}%", progress)

            status_callback("Download Complete!", 1.0)
            return True, None

        except Exception as e:
            return False, str(e)

    def _get_download_url(self, server_type, version, status_callback):
        status_callback(f"Resolving URL for {server_type}...", 0.05)
        
        if server_type.lower() == "paper":
            # PaperMC API
            # 1. Get builds
            api_url = f"https://api.papermc.io/v2/projects/paper/versions/{version}/builds"
            r = requests.get(api_url)
            if r.status_code != 200: return None
            data = r.json()
            # Get latest build
            builds = data.get('builds', [])
            if not builds: return None
            latest_build = builds[-1] # is a dict or int depending on api version, usually dict in v2
            build_num = latest_build['build'] if isinstance(latest_build, dict) else latest_build
            file_name = latest_build['downloads']['application']['name'] if isinstance(latest_build, dict) else f"paper-{version}-{build_num}.jar"
            
            return f"https://api.papermc.io/v2/projects/paper/versions/{version}/builds/{build_num}/downloads/{file_name}"

        elif server_type.lower() == "purpur":
            # Purpur API
            return f"https://api.purpurmc.org/v2/purpur/{version}/latest/download"

        elif server_type.lower() == "vanilla":
            # Mojang Manifest
            manifest_url = "https://piston-meta.mojang.com/mc/game/version_manifest.json"
            r = requests.get(manifest_url)
            data = r.json()
            
            version_url = None
            for v in data.get('versions', []):
                if v['id'] == version:
                    version_url = v['url']
                    break
            
            if not version_url: return None
            
            # Get Version JSON
            r2 = requests.get(version_url)
            v_data = r2.json()
            return v_data['downloads']['server']['url']

        elif server_type.lower() == "fabric":
            # Fabric Installer
            # Correct endpoint: /v2/versions/loader/{game_version}/{loader_version}/{installer_version}/server/jar
            # Or use installer download: https://meta.fabricmc.net/v2/versions/loader/{game_version}/{loader_version}/1.0.1/server/jar
            
            # Get latest loader version
            loader_url = "https://meta.fabricmc.net/v2/versions/loader"
            r = requests.get(loader_url)
            loaders = r.json()
            if not loaders: return None
            latest_loader = loaders[0]['version']
            
            # Get latest installer version
            installer_url = "https://meta.fabricmc.net/v2/versions/installer"
            r2 = requests.get(installer_url)
            installers = r2.json()
            if not installers: return None
            latest_installer = installers[0]['version']
            
            # Correct URL format with installer version
            return f"https://meta.fabricmc.net/v2/versions/loader/{version}/{latest_loader}/{latest_installer}/server/jar"

        return None

    def get_versions(self, server_type):
        """Fetch available versions list for the given type."""
        try:
            if server_type.lower() == "paper":
                r = requests.get("https://api.papermc.io/v2/projects/paper")
                if r.status_code == 200:
                    return r.json().get("versions", [])[::-1] # Reverse to get latest first

            elif server_type.lower() == "purpur":
                r = requests.get("https://api.purpurmc.org/v2/purpur")
                if r.status_code == 200:
                    return r.json().get("versions", [])[::-1]

            elif server_type.lower() == "vanilla":
                r = requests.get("https://piston-meta.mojang.com/mc/game/version_manifest.json")
                if r.status_code == 200:
                    versions = []
                    for v in r.json().get("versions", []):
                        if v["type"] == "release":
                            versions.append(v["id"])
                    return versions # Already latest first

            elif server_type.lower() == "fabric":
                r = requests.get("https://meta.fabricmc.net/v2/versions/game")
                if r.status_code == 200:
                    versions = []
                    for v in r.json():
                        if v.get("stable", False):
                            versions.append(v["version"])
                    return versions

        except Exception as e:
            print(f"Error fetching versions: {e}")
        
        return []
