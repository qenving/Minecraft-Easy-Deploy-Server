import requests
import json
import os

class CloudflareDDNS:
    def __init__(self, config_path="ddns_config.json"):
        self.config_path = config_path
        self.config = self.load_config()

    def load_config(self):
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                return json.load(f)
        return {"api_token": "", "zone_id": "", "record_name": "", "enabled": False}

    def save_config(self, token, zone_id, record_name, enabled):
        self.config = {
            "api_token": token,
            "zone_id": zone_id,
            "record_name": record_name,
            "enabled": enabled
        }
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=4)

    def get_public_ip(self):
        try:
            return requests.get("https://api.ipify.org").text.strip()
        except:
            return None

    def update_record(self):
        if not self.config.get("enabled"):
            return False, "DDNS Disabled"

        token = self.config.get("api_token")
        zone = self.config.get("zone_id")
        name = self.config.get("record_name")
        
        if not token or not zone or not name:
            return False, "Missing Configuration"

        ip = self.get_public_ip()
        if not ip:
            return False, "Could not fetch Public IP"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # 1. Get Record ID
        try:
            url = f"https://api.cloudflare.com/client/v4/zones/{zone}/dns_records?type=A&name={name}"
            r = requests.get(url, headers=headers)
            data = r.json()
            
            if not data.get("success"):
                return False, f"Cloudflare API Error: {data.get('errors')}"

            records = data.get("result")
            if not records:
                return False, f"No A record found for {name}"

            record_id = records[0]["id"]
            current_content = records[0]["content"]

            if current_content == ip:
               return True, "IP Unchanged"

            # 2. Update Record
            update_url = f"https://api.cloudflare.com/client/v4/zones/{zone}/dns_records/{record_id}"
            payload = {
                "content": ip,
                "name": name,
                "type": "A",
                "proxied": False
            }
            
            r = requests.put(update_url, headers=headers, json=payload)
            res = r.json()
            
            if res.get("success"):
                return True, f"Updated {name} to {ip}"
            else:
                return False, f"Update Failed: {res.get('errors')}"

        except Exception as e:
            return False, str(e)

    def start_loop(self, interval=300):
        import time
        import threading
        
        def loop():
            while True:
                # Reload config to see changes made by UI
                self.config = self.load_config()
                if self.config.get("enabled"):
                    succ, msg = self.update_record()
                    if succ and msg != "IP Unchanged":
                        print(f"[DDNS] {msg}")
                time.sleep(interval)
        
        t = threading.Thread(target=loop, daemon=True)
        t.start()
