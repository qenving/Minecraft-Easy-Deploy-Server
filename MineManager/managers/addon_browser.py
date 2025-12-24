import customtkinter as ctk
import threading
from core.modrinth_api import ModrinthAPI
import os

class AddonBrowser(ctk.CTkToplevel):
    def __init__(self, master, profile, on_install_callback):
        super().__init__(master)
        self.profile = profile
        self.on_install_callback = on_install_callback
        self.api = ModrinthAPI()
        
        self.title(f"Online Browser - {profile['type']} {profile['version']}")
        self.geometry("600x500")
        self.transient(master)
        self.grab_set()
        
        # Loader mapping
        self.loader = profile['type']
        if self.loader == "Paper": self.loader_api = "paper"
        elif self.loader == "Fabric": self.loader_api = "fabric"
        else: self.loader_api = "vanilla"

        # UI
        self.top_frame = ctk.CTkFrame(self)
        self.top_frame.pack(fill="x", padx=10, pady=10)
        
        self.entry_search = ctk.CTkEntry(self.top_frame, placeholder_text="Search plugins/mods...", width=300)
        self.entry_search.pack(side="left", padx=(0, 10))
        self.entry_search.bind("<Return>", lambda e: self.search())
        
        self.btn_search = ctk.CTkButton(self.top_frame, text="Search", width=80, command=self.search)
        self.btn_search.pack(side="left")
        
        self.status_lbl = ctk.CTkLabel(self.top_frame, text=f"For {self.loader} {profile['version']}", text_color="gray")
        self.status_lbl.pack(side="right", padx=10)
        
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        
        # Auto-Search Recommendations
        self.after(500, self.search)

    def search(self):
        query = self.entry_search.get()
        # if not query: return # Allow empty for recommendations
        
        # clear
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
            
        title = "Searching..." if query else "Loading Recommendations..."
        lbl_loading = ctk.CTkLabel(self.scroll_frame, text=title, text_color="orange")
        lbl_loading.pack(pady=20)
        
        def run_search():
            res = self.api.search_project(query, self.loader_api, self.profile['version'])
            
            # UI Update
            self.after(0, lambda: self._show_results(res.get('hits', []), lbl_loading, is_rec=not query))
            
        threading.Thread(target=run_search, daemon=True).start()

    def _show_results(self, hits, loading_lbl, is_rec=False):
        loading_lbl.destroy()
        
        if is_rec:
            ctk.CTkLabel(self.scroll_frame, text="Recommended for You", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(fill="x", padx=10, pady=(10, 5))

        if not hits:
            ctk.CTkLabel(self.scroll_frame, text="No compatible results found.", text_color="gray").pack(pady=20)
            return

        for hit in hits:
            self._build_item(hit)

    def _build_item(self, hit):
        f = ctk.CTkFrame(self.scroll_frame)
        f.pack(fill="x", pady=5)
        
        # Icon placeholder? Just text
        info_f = ctk.CTkFrame(f, fg_color="transparent")
        info_f.pack(side="left", padx=10, pady=5, fill="both", expand=True)
        
        title = hit.get('title', 'Unknown')
        desc = hit.get('description', '')
        author = hit.get('author', 'Unknown')
        
        ctk.CTkLabel(info_f, text=title, font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(fill="x")
        ctk.CTkLabel(info_f, text=desc, text_color="gray", anchor="w", wraplength=400).pack(fill="x")
        ctk.CTkLabel(info_f, text=f"By {author}", text_color="gray", font=ctk.CTkFont(size=11), anchor="w").pack(fill="x")
        
        btn_install = ctk.CTkButton(f, text="Install", width=80, fg_color="green")
        btn_install.configure(command=lambda b=btn_install: self.install(hit, b))
        btn_install.pack(side="right", padx=10)

    def install(self, hit, btn):
        slug = hit['slug']
        title = hit['title']
        
        # Silent Mode - status on button
        btn.configure(state="disabled", text="...", fg_color="orange")
        
        def run_install():
            # 1. Get Version
            ver_data = self.api.get_latest_version(slug, self.loader_api, self.profile['version'])
            if not ver_data:
                self.after(0, lambda: btn.configure(text="No Ver", fg_color="red"))
                return
            
            # 2. Download
            files = ver_data.get('files', [])
            if not files:
                self.after(0, lambda: btn.configure(text="Empty", fg_color="red"))
                return
            
            primary = files[0]
            for fi in files:
                if fi.get('primary'): primary = fi; break
            
            url = primary['url']
            filename = primary['filename']
            
            # Destination
            folder_name = "mods" if self.loader == "Fabric" else "plugins"
            dest_dir = os.path.join(self.profile['path'], folder_name)
            os.makedirs(dest_dir, exist_ok=True)
            save_path = os.path.join(dest_dir, filename)
            
            self.after(0, lambda: btn.configure(text="DL..."))
            
            succ, err = self.api.download_file(url, save_path)
            
            if succ:
                self.after(0, lambda: btn.configure(text="Done", fg_color="gray"))
                self.after(1000, lambda: self.on_install_callback())
            else:
                self.after(0, lambda: btn.configure(text="Error", fg_color="red"))
                print(f"Install Error: {err}")

        threading.Thread(target=run_install, daemon=True).start()
