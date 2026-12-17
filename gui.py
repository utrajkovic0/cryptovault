import tkinter as tk
from tkinter import messagebox
from vault import save_vault, load_vault
from crypto import check_hibp, check_strength, generate_password
import os
import pystray
from pystray import MenuItem as item
from PIL import Image, ImageDraw
import threading
from win10toast import ToastNotifier

class CryptoVault:
    def __init__(self):
        self.window = tk.Tk()
        self.window.title("CryptoVault")
        self.window.geometry("400x300")
        self.window.configure(bg="#1a1d27")
        
        self.master_password = None
        self.entries = []
        
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        self.login_screen()
        self.window.mainloop()
        self.tray_icon = None
        self.lock_job = None

    def clear_screen(self):
        for widget in self.window.winfo_children():
            widget.destroy()
    
    def login_screen(self):
        self.clear_screen()
        self.window.geometry("420x480")
        self.window.resizable(False, False)
        
        # Glavni kontejner
        main = tk.Frame(self.window, bg="#0f1117")
        main.place(relx=0.5, rely=0.5, anchor="center")
        
        # Logo i naslov
        tk.Label(main, text="🔐",
                 font=("Segoe UI Emoji", 48),
                 bg="#0f1117", fg="#4f8ef7").pack(pady=(0, 5))
        
        tk.Label(main, text="CryptoVault",
                 font=("Courier New", 26, "bold"),
                 bg="#0f1117", fg="#ffffff").pack()
        
        tk.Label(main, text="AES-256-CBC  ·  PBKDF2  ·  HIBP",
                 font=("Courier New", 8),
                 bg="#0f1117", fg="#4b5563").pack(pady=(4, 30))
        
        # Kartica za unos
        card = tk.Frame(main, bg="#1a1d27", padx=30, pady=25)
        card.pack(padx=20)
        
        tk.Label(card, text="MASTER LOZINKA",
                 font=("Courier New", 8, "bold"),
                 bg="#1a1d27", fg="#6b7280").pack(anchor="w")
        
        self.pw_entry = tk.Entry(card, show="●",
                                  font=("Courier New", 12),
                                  bg="#2a2d3e", fg="#ffffff",
                                  insertbackground="#4f8ef7",
                                  relief="flat", width=26,
                                  highlightthickness=1,
                                  highlightbackground="#2a2d3e",
                                  highlightcolor="#4f8ef7")
        self.pw_entry.pack(ipady=8, pady=(6, 0), fill="x")
        self.pw_entry.bind("<Return>", lambda e: self.do_login())
        self.pw_entry.bind("<FocusIn>", lambda e: self.pw_entry.config(highlightbackground="#4f8ef7"))
        self.pw_entry.bind("<FocusOut>", lambda e: self.pw_entry.config(highlightbackground="#2a2d3e"))
        
        self.status_label = tk.Label(card, text="",
                                      font=("Courier New", 8),
                                      bg="#1a1d27", fg="#f75f5f")
        self.status_label.pack(pady=(6, 16))
        
        # Dugmad
        tk.Button(card, text="  Otvori trezor  ",
                  font=("Courier New", 10, "bold"),
                  bg="#4f8ef7", fg="white",
                  relief="flat", padx=10, pady=8,
                  activebackground="#3b7de8",
                  activeforeground="white",
                  cursor="hand2",
                  command=self.do_login).pack(fill="x", pady=(0, 8))
        
        tk.Button(card, text="  Novi trezor  ",
                  font=("Courier New", 10),
                  bg="#1e2235", fg="#a0aec0",
                  relief="flat", padx=10, pady=8,
                  activebackground="#2a2d3e",
                  activeforeground="white",
                  cursor="hand2",
                  command=self.do_new_vault).pack(fill="x")
        
        self.window.configure(bg="#0f1117")
        self.pw_entry.focus()

    def do_login(self):
        pw = self.pw_entry.get()
        if not pw:
            self.status_label.config(text="Unesite master lozinku.")
            return
        
        if not os.path.exists("vault.json"):
            self.status_label.config(text="Trezor ne postoji. Kreirajte novi.")
            return
        
        try:
            self.entries = load_vault(pw)
            self.master_password = pw
            self.main_screen()
        except ValueError:
            self.status_label.config(text="Pogresna master lozinka!")
    
    def do_new_vault(self):
        pw = self.pw_entry.get()
        if len(pw) < 8:
            self.status_label.config(text="Lozinka mora imati najmanje 8 karaktera.")
            return
        
        self.entries = []
        self.master_password = pw
        save_vault(self.entries, pw)
        self.main_screen()

    def main_screen(self):
        self.clear_screen()
        self.window.geometry("800x500")
        self.window.resizable(False, False)
        self.window.configure(bg="#0f1117")
        
        # ── LEVI PANEL ──
        left = tk.Frame(self.window, bg="#1a1d27", width=260)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        
        # Naslov u levom panelu
        header = tk.Frame(left, bg="#1a1d27")
        header.pack(fill="x", padx=16, pady=(20, 0))
        
        tk.Label(header, text="🔐 CryptoVault",
                 font=("Courier New", 13, "bold"),
                 bg="#1a1d27", fg="#ffffff").pack(side="left")
        
        tk.Frame(left, bg="#2a2d3e", height=1).pack(fill="x", padx=16, pady=12)
        
        # Pretraga
        tk.Label(left, text="PRETRAGA",
                 font=("Courier New", 8, "bold"),
                 bg="#1a1d27", fg="#6b7280").pack(anchor="w", padx=16)
        
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.refresh_list())
        
        search_entry = tk.Entry(left, textvariable=self.search_var,
                                font=("Courier New", 10),
                                bg="#2a2d3e", fg="#ffffff",
                                insertbackground="#4f8ef7",
                                relief="flat",
                                highlightthickness=1,
                                highlightbackground="#2a2d3e",
                                highlightcolor="#4f8ef7")
        search_entry.pack(fill="x", padx=16, ipady=6, pady=(4, 12))
        search_entry.bind("<FocusIn>", lambda e: search_entry.config(highlightbackground="#4f8ef7"))
        search_entry.bind("<FocusOut>", lambda e: search_entry.config(highlightbackground="#2a2d3e"))
        
        tk.Frame(left, bg="#2a2d3e", height=1).pack(fill="x", padx=16, pady=(0, 8))
        
        # Lista
        tk.Label(left, text="LOZINKE",
                 font=("Courier New", 8, "bold"),
                 bg="#1a1d27", fg="#6b7280").pack(anchor="w", padx=16)
        
        list_frame = tk.Frame(left, bg="#1a1d27")
        list_frame.pack(fill="both", expand=True, padx=8, pady=(4, 0))
        
        scrollbar = tk.Scrollbar(list_frame, bg="#1a1d27",
                                  troughcolor="#1a1d27",
                                  activebackground="#4f8ef7",
                                  relief="flat", width=6)
        scrollbar.pack(side="right", fill="y")
        
        self.listbox = tk.Listbox(list_frame,
                                   font=("Courier New", 10),
                                   bg="#1a1d27", fg="#e8eaf0",
                                   selectbackground="#4f8ef7",
                                   selectforeground="#ffffff",
                                   relief="flat",
                                   activestyle="none",
                                   highlightthickness=0,
                                   borderwidth=0,
                                   yscrollcommand=scrollbar.set)
        self.listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)
        self.listbox.bind("<Double-Button-1>", self.on_select)
        
        tk.Frame(left, bg="#2a2d3e", height=1).pack(fill="x", padx=16, pady=8)
        
        # Dugmad u levom panelu
        btn_frame = tk.Frame(left, bg="#1a1d27")
        btn_frame.pack(fill="x", padx=12, pady=(0, 16))
        
        tk.Button(btn_frame, text="+ Nova lozinka",
                  font=("Courier New", 9, "bold"),
                  bg="#3dd68c", fg="#000000",
                  relief="flat", pady=7,
                  activebackground="#2bc47a",
                  activeforeground="#000000",
                  cursor="hand2",
                  command=self.add_entry).pack(fill="x", pady=(0, 6))
        
        tk.Button(btn_frame, text="Zakljucaj",
                  font=("Courier New", 9),
                  bg="#1e2235", fg="#a0aec0",
                  relief="flat", pady=7,
                  activebackground="#2a2d3e",
                  activeforeground="white",
                  cursor="hand2",
                  command=self.lock).pack(fill="x")
        
        # ── DESNI PANEL ──
        right = tk.Frame(self.window, bg="#0f1117")
        right.pack(side="right", fill="both", expand=True)
        
        self.detail_frame = tk.Frame(right, bg="#0f1117")
        self.detail_frame.pack(fill="both", expand=True, padx=24, pady=24)
        
        self.show_empty_detail()
        self.refresh_list()
        self.create_tray_icon()
        self.lock_job = self.window.after(300_000, self.lock)
    
    def refresh_list(self):
        self.listbox.delete(0, "end")
        query = self.search_var.get().lower()
        
        for entry in self.entries:
            if query in entry["site"].lower() or query in entry["username"].lower():
                self.listbox.insert("end", f"  {entry['site']}  —  {entry['username']}")
    
    def lock(self):
        if self.lock_job:
            self.window.after_cancel(self.lock_job)
            self.lock_job = None
        if self.tray_icon:
            self.tray_icon.stop()
            self.tray_icon = None
        self.master_password = None
        self.entries = []
        self.window.deiconify()
        self.login_screen()

    def create_tray_icon(self):
        # Pravi jednostavnu ikonicu - plavi krug sa katancem
        image = Image.new("RGB", (64, 64), color="#0f1117")
        draw = ImageDraw.Draw(image)
        draw.ellipse([8, 8, 56, 56], fill="#4f8ef7")
        draw.rectangle([24, 30, 40, 45], fill="white")
        draw.ellipse([26, 20, 38, 34], outline="white", width=3)
        
        def on_open(icon, item):
            self.window.after(0, self.window.deiconify)
        
        def on_quit(icon, item):
            icon.stop()
            self.window.after(0, self.window.destroy)
        
        def build_menu():
            items = [item("Otvori CryptoVault", on_open)]
            
            if self.entries:
                items.append(pystray.Menu.SEPARATOR)
                for entry in self.entries[:10]:  # max 10 u meniju
                    def make_copy(e=entry):
                        def copy_entry(icon, item):
                            self.window.after(0, lambda: self._copy_from_tray(e))
                        return copy_entry
                    items.append(item(f"🔑 {entry['site']}", make_copy()))
            
            items.append(pystray.Menu.SEPARATOR)
            items.append(item("Zatvori", on_quit))
            return pystray.Menu(*items)
        
        self.tray_icon = pystray.Icon(
            "CryptoVault",
            image,
            "CryptoVault",
            menu=build_menu()
        )
        
        threading.Thread(target=self.tray_icon.run, daemon=True).start()
    
    def _copy_from_tray(self, entry):
        self.window.clipboard_clear()
        self.window.clipboard_append(entry["password"])
        
        toaster = ToastNotifier()
        toaster.show_toast(
            "CryptoVault",
            f"Lozinka za '{entry['site']}' je kopirana!",
            duration=3,
            threaded=True
        )
    
    def on_close(self):
        self.window.withdraw()
        
    def show_empty_detail(self):
        for widget in self.detail_frame.winfo_children():
            widget.destroy()
        
        tk.Label(self.detail_frame,
                 text="🔐",
                 font=("Segoe UI Emoji", 40),
                 bg="#0f1117", fg="#2a2d3e").place(relx=0.5, rely=0.4, anchor="center")
        
        tk.Label(self.detail_frame,
                 text="Dupli klik na lozinku\nza prikaz detalja",
                 font=("Courier New", 10),
                 bg="#0f1117", fg="#4b5563",
                 justify="center").place(relx=0.5, rely=0.55, anchor="center")
        
    def add_entry(self):
        dialog = tk.Toplevel(self.window)
        dialog.title("Nova lozinka")
        dialog.geometry("450x420")
        dialog.configure(bg="#1a1d27")
        dialog.resizable(False, False)
        
        fields = {}
        for label_text, key, is_password in [
            ("SAJT / APLIKACIJA", "site", False),
            ("KORISNICKO IME", "username", False),
            ("LOZINKA", "password", True),
            ("BELESKA", "notes", False)
        ]:
            tk.Label(dialog, text=label_text,
                     font=("Courier New", 8),
                     bg="#1a1d27", fg="#6b7280").pack(padx=20, pady=(10, 2), anchor="w")
            
            row = tk.Frame(dialog, bg="#1a1d27")
            row.pack(fill="x", padx=20)
            
            entry = tk.Entry(row,
                             font=("Courier New", 11),
                             bg="#2a2d3e", fg="#e8eaf0",
                             insertbackground="#4f8ef7",
                             relief="flat", width=28)
            entry.pack(side="left", ipady=6, fill="x", expand=True)
            fields[key] = entry
            
            if is_password:
                def generate(e=entry):
                    tk.Label(dialog, text="Generisem i provjeravam...",
                             font=("Courier New", 8),
                             bg="#1a1d27", fg="#f7c948").pack()
                    dialog.update()
                    
                    pwd = generate_password()
                    e.delete(0, "end")
                    e.insert(0, pwd)
                    
                    strength = check_strength(pwd)
                    colors = {"SLABA": "#f75f5f", "SREDNJA": "#f7c948", "JAKA": "#3dd68c"}
                    strength_label.config(text=f"Jacina: {strength}  |  HIBP: 0 pojavljivanja",
                                         fg=colors[strength])
                    
                    self.window.clipboard_clear()
                    self.window.clipboard_append(pwd)
                
                tk.Button(row, text="Generate",
                          font=("Courier New", 8),
                          bg="#7c5cfc", fg="white",
                          relief="flat", padx=8, pady=6,
                          command=generate).pack(side="left", padx=(5, 0))
                
                strength_label = tk.Label(dialog, text="",
                                          font=("Courier New", 8),
                                          bg="#1a1d27", fg="#6b7280")
                strength_label.pack(anchor="w", padx=20)
        
        def save():
            site = fields["site"].get().strip()
            if not site:
                messagebox.showwarning("Greska", "Sajt ne sme biti prazan.", parent=dialog)
                return
            
            new_entry = {
                "site": site,
                "username": fields["username"].get(),
                "password": fields["password"].get(),
                "notes": fields["notes"].get()
            }
            
            self.entries.append(new_entry)
            save_vault(self.entries, self.master_password)
            self.refresh_list()
            dialog.destroy()
        
        btn_frame = tk.Frame(dialog, bg="#1a1d27")
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="Sacuvaj",
                  font=("Courier New", 10),
                  bg="#3dd68c", fg="white",
                  relief="flat", padx=20, pady=6,
                  command=save).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Odustani",
                  font=("Courier New", 10),
                  bg="#f75f5f", fg="white",
                  relief="flat", padx=20, pady=6,
                  command=dialog.destroy).pack(side="left", padx=5)
    
    def on_select(self, event):
        selection = self.listbox.curselection()
        if not selection:
            return
        
        index = selection[0]
        query = self.search_var.get().lower()
        
        filtered = [e for e in self.entries
                     if query in e["site"].lower() or query in e["username"].lower()]
        
        entry = filtered[index]
        self.show_detail(entry)
    
    def show_detail(self, entry):
        for widget in self.detail_frame.winfo_children():
            widget.destroy()
        
        # Naslov
        tk.Label(self.detail_frame,
                 text=entry["site"],
                 font=("Courier New", 18, "bold"),
                 bg="#0f1117", fg="#ffffff",
                 anchor="w").pack(fill="x", pady=(0, 4))
        
        tk.Label(self.detail_frame,
                 text=entry.get("username", ""),
                 font=("Courier New", 10),
                 bg="#0f1117", fg="#6b7280",
                 anchor="w").pack(fill="x", pady=(0, 20))
        
        tk.Frame(self.detail_frame, bg="#2a2d3e", height=1).pack(fill="x", pady=(0, 16))
        
        # Polja
        for label_text, value, is_password in [
            ("SAJT", entry["site"], False),
            ("KORISNICKO IME", entry["username"], False),
            ("LOZINKA", entry["password"], True),
            ("BELESKA", entry.get("notes", ""), False)
        ]:
            tk.Label(self.detail_frame,
                     text=label_text,
                     font=("Courier New", 8, "bold"),
                     bg="#0f1117", fg="#6b7280",
                     anchor="w").pack(fill="x", pady=(8, 2))
            
            row = tk.Frame(self.detail_frame, bg="#0f1117")
            row.pack(fill="x")
            
            show = "●" if is_password else ""
            val_entry = tk.Entry(row,
                                  font=("Courier New", 10),
                                  bg="#1a1d27", fg="#e8eaf0",
                                  relief="flat", show=show,
                                  highlightthickness=1,
                                  highlightbackground="#2a2d3e",
                                  highlightcolor="#2a2d3e")
            val_entry.pack(side="left", fill="x", expand=True, ipady=6)
            val_entry.insert(0, value)
            val_entry.config(state="readonly", readonlybackground="#1a1d27")
            
            if is_password:
                def toggle(e=val_entry, s=["●"]):
                    s[0] = "" if s[0] == "●" else "●"
                    e.config(show=s[0])
                
                tk.Button(row, text="👁",
                          font=("Segoe UI Emoji", 10),
                          bg="#1a1d27", fg="#6b7280",
                          relief="flat", padx=6,
                          activebackground="#2a2d3e",
                          cursor="hand2",
                          command=toggle).pack(side="left", padx=(2, 0), ipady=6)
        
        tk.Frame(self.detail_frame, bg="#2a2d3e", height=1).pack(fill="x", pady=16)
        
        # Jacina lozinke
        strength = check_strength(entry["password"])
        colors = {"SLABA": "#f75f5f", "SREDNJA": "#f7c948", "JAKA": "#3dd68c"}
        
        tk.Label(self.detail_frame,
                 text=f"Jacina lozinke:  {strength}",
                 font=("Courier New", 9, "bold"),
                 bg="#0f1117",
                 fg=colors[strength]).pack(anchor="w")
        
        # Dugmad
        def copy_password():
            self.window.clipboard_clear()
            self.window.clipboard_append(entry["password"])
            messagebox.showinfo("Kopirano", "Lozinka je kopirana u clipboard!")
        
        def check():
            count = check_hibp(entry["password"])
            if count > 0:
                messagebox.showwarning("Upozorenje",
                    f"Ova lozinka je pronadjena {count} puta\nu bazama kompromitovanih lozinki!")
            else:
                messagebox.showinfo("Bezbedno",
                    "Ova lozinka nije pronadjena\nu bazama kompromitovanih lozinki.")
        
        def delete():
            if messagebox.askyesno("Brisanje", f"Obrisati lozinku za '{entry['site']}'?"):
                self.entries.remove(entry)
                save_vault(self.entries, self.master_password)
                self.refresh_list()
                self.show_empty_detail()
        
        btn_frame = tk.Frame(self.detail_frame, bg="#0f1117")
        btn_frame.pack(fill="x", pady=(12, 0))
        
        tk.Button(btn_frame, text="Kopiraj lozinku",
                  font=("Courier New", 9),
                  bg="#3dd68c", fg="#000000",
                  relief="flat", padx=10, pady=6,
                  activebackground="#2bc47a",
                  cursor="hand2",
                  command=copy_password).pack(side="left", padx=(0, 6))
        
        tk.Button(btn_frame, text="HIBP Provera",
                  font=("Courier New", 9),
                  bg="#4f8ef7", fg="#ffffff",
                  relief="flat", padx=10, pady=6,
                  activebackground="#3b7de8",
                  cursor="hand2",
                  command=check).pack(side="left", padx=(0, 6))
        
        tk.Button(btn_frame, text="Obrisi",
                  font=("Courier New", 9),
                  bg="#1e2235", fg="#f75f5f",
                  relief="flat", padx=10, pady=6,
                  activebackground="#2a2d3e",
                  cursor="hand2",
                  command=delete).pack(side="left")
        
if __name__ == "__main__":
    app = CryptoVault()