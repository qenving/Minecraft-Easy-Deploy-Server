import requests
import json
import os

class ModrinthAPI:
    BASE_URL = "https://api.modrinth.com/v2"

    def __init__(self):
        self.headers = {
            "User-Agent": "MineManager/1.0 (contact@example.com)" # Required by Modrinth API etiquette
        }

    def search_project(self, query, loader, mc_version, limit=20):
        """
        Search for projects (mods/plugins).
        Facets are used to filter by loader and version.
        """
        # Build facets
        # [["categories:fabric"], ["versions:1.20.1"], ["project_type:mod"]]
        facets = []
        
        # Loader Facet
        # Modrinth maps loaders: "fabric", "forge", "quilt", "paper", "spigot", "bukkit"
        # Since plugins are often cross-compatible, if loader is paper/spigot, we might want to search "bukkit", "spigot", "paper"
        if loader.lower() in ["paper", "purpur", "spigot"]:
            # Search for anything compatible with bukkit/spigot/paper
            # OR logic: ["categories:paper", "categories:spigot", "categories:bukkit"]
            # But Modrinth search uses AND between groups, OR inside group.
            loader_group = ["categories:paper", "categories:spigot", "categories:bukkit"]
            facets.append(loader_group)
            
            # Project type: usually "plugin" is not a distinct type on Modrinth, they are "mod" 
            # with specific client_side/server_side envs, but mostly categorized by loader.
            # Actually Modrinth added "project_type:mod" and "project_type:modpack", no "plugin".
            # Everything is a "mod".
        elif loader.lower() == "fabric":
            facets.append(["categories:fabric"])
        
        # Version Facet
        if mc_version:
            facets.append([f"versions:{mc_version}"])

        # Type Facet (Exclude modpacks)
        facets.append(["project_type:mod"])

        params = {
            "query": query,
            "limit": limit,
            "facets": json.dumps(facets)
        }

        try:
            r = requests.get(f"{self.BASE_URL}/search", headers=self.headers, params=params)
            if r.status_code == 200:
                return r.json()
            else:
                return {"hits": []}
        except:
            return {"hits": []}

    def get_latest_version(self, project_slug, loader, mc_version):
        """
        Get the specific version file for a project.
        """
        loaders = [loader.lower()]
        if loader.lower() in ["paper", "purpur"]:
            loaders = ["paper", "spigot", "bukkit"]

        params = {
            "loaders": json.dumps(loaders),
            "game_versions": json.dumps([mc_version])
        }

        try:
            r = requests.get(f"{self.BASE_URL}/project/{project_slug}/version", headers=self.headers, params=params)
            if r.status_code == 200:
                versions = r.json()
                if versions:
                    # Return the first (latest) valid file
                    return versions[0]
            return None
        except:
            return None
    
    def download_file(self, url, save_path):
        try:
            with requests.get(url, stream=True) as r:
                r.raise_for_status()
                with open(save_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            return True, None
        except Exception as e:
            return False, str(e)
