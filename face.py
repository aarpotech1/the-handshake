"""THE HANDSHAKE — the face: the window of the Vault.

Big readable type. The master ON/OFF switch. Sounds for every action.
Honest labels. Never a dead button.

Run:  python3 face.py [vault file path]
"""

from __future__ import annotations

import math
import sys
import tkinter as tk
from tkinter import messagebox, ttk

import health
import vault
import verifier

BG = "#f2efe7"
PANEL = "#ffffff"
INK = "#16212b"
MUTED = "#57646f"
ACCENT = "#1d4e6b"
LINE = "#d7d0bf"
SWITCH_OFF = "#e5dfcf"
SWITCH_ON = "#bee2c6"
CRIMSON = "#8a2727"


def _family() -> str:
    if sys.platform.startswith("win"):
        return "Segoe UI"
    if sys.platform == "darwin":
        return "Helvetica"
    return "DejaVu Sans"


class HandshakeFace:
    """The window: the ON/OFF switch, the vault, and its entries."""

    def __init__(self, root: tk.Tk, vault_path: str | None = None):
        self.root = root
        self.vault = vault.Vault(vault_path)
        self.verifier = verifier.Verifier(self.vault)
        self.health = health.Health(self.vault)
        self.selected_index: int | None = None
        self.form_vars: dict[str, tk.StringVar] = {}
        self.gate_vars: list[tk.StringVar] = []
        self._gate_entries: list = []
        self.gate_kind: str | None = None

        root.title("THE HANDSHAKE — The Vault")
        root.geometry("1040x720")
        root.minsize(900, 640)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        style = ttk.Style()
        try:
            style.configure("TCombobox", font=self.font(16))
        except tk.TclError:
            pass

        self.status_var = tk.StringVar(
            value="The vault is sealed. Enter your master password to turn the switch ON."
        )

        self._build_header()
        self._build_status_bar()
        self.alert_var = tk.StringVar(value="")
        self.alert_label = tk.Label(
            root,
            textvariable=self.alert_var,
            font=self.font(14, "bold"),
            bg="#fbe9c9",
            fg="#6b4a10",
            anchor="w",
            justify="left",
            padx=16,
            pady=8,
            wraplength=1000,
        )
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True, padx=18, pady=(4, 8))
        self._build_locked()
        self._build_open()
        self.gate_frame = tk.Frame(
            self.body, bg=PANEL, highlightbackground=LINE, highlightthickness=2
        )
        self._show_locked()

    # -- helpers ---------------------------------------------------------

    def font(self, size: int, weight: str = "normal") -> tuple:
        return (_family(), size, weight)

    def sound(self, kind: str = "ok") -> None:
        """A sound cue for every action: one bell for done, two for trouble."""
        try:
            self.root.bell()
            if kind == "error":
                self.root.after(140, self._bell)
        except tk.TclError:
            pass

    def _bell(self) -> None:
        try:
            self.root.bell()
        except tk.TclError:
            pass

    def _say(self, text: str) -> None:
        self.status_var.set(text)

    def _update_alert(self) -> None:
        """The stale-key banner at the top of the face, or none when all is well."""
        if not self.vault.is_open:
            self.alert_label.pack_forget()
            self.alert_var.set("")
            return
        text = self.health.stale_banner()
        if not text:
            self.alert_label.pack_forget()
            self.alert_var.set("")
            return
        self.alert_var.set(text)
        self.alert_label.config(
            bg="#fbe9c9", fg="#6b4a10"
        ) if not text.startswith("STALE KEYS") else self.alert_label.config(
            bg="#f7dcdc", fg=CRIMSON
        )
        self.alert_label.pack(fill="x", before=self.body)

    # -- header and status bar ------------------------------------------

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=INK)
        header.pack(fill="x")
        title_block = tk.Frame(header, bg=INK)
        title_block.pack(side="left", padx=20, pady=12)
        tk.Label(
            title_block, text="THE HANDSHAKE", font=self.font(26, "bold"), bg=INK, fg="#f5f1e6"
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text="The Vault — every door, every key, on your device",
            font=self.font(13),
            bg=INK,
            fg="#b9c3cc",
        ).pack(anchor="w")
        self.switch_btn = tk.Button(
            header,
            text="OFF — vault sealed",
            font=self.font(16, "bold"),
            bg=SWITCH_OFF,
            fg=INK,
            activebackground="#d8d1bf",
            relief="flat",
            bd=0,
            padx=20,
            pady=12,
            cursor="hand2",
            command=self.toggle_switch,
        )
        self.switch_btn.pack(side="right", padx=20, pady=12)

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg="#e9e4d5", highlightbackground=LINE, highlightthickness=1)
        bar.pack(side="bottom", fill="x")
        tk.Label(
            bar,
            textvariable=self.status_var,
            font=self.font(14),
            bg="#e9e4d5",
            fg=INK,
            anchor="w",
            padx=14,
            pady=9,
        ).pack(fill="x")

    # -- the sealed face -------------------------------------------------

    def _build_locked(self) -> None:
        self.locked_frame = tk.Frame(
            self.body, bg=PANEL, highlightbackground=LINE, highlightthickness=2
        )
        self.locked_title = tk.Label(
            self.locked_frame, text="", font=self.font(24, "bold"), bg=PANEL, fg=INK
        )
        self.locked_title.pack(anchor="w", padx=28, pady=(28, 8))
        self.locked_text = tk.Label(
            self.locked_frame,
            text="",
            font=self.font(16),
            bg=PANEL,
            fg=MUTED,
            justify="left",
            wraplength=820,
        )
        self.locked_text.pack(anchor="w", padx=28, pady=(0, 20))

        form = tk.Frame(self.locked_frame, bg=PANEL)
        form.pack(fill="x", padx=28, pady=(0, 8))

        tk.Label(form, text="Master password", font=self.font(17, "bold"), bg=PANEL, fg=INK).pack(
            anchor="w"
        )
        self.master_var = tk.StringVar()
        self.master_entry = tk.Entry(
            form,
            textvariable=self.master_var,
            show="\u2022",
            font=self.font(20),
            width=36,
            bg="#ffffff",
            fg=INK,
            relief="solid",
            bd=2,
        )
        self.master_entry.pack(anchor="w", pady=(4, 14))
        self.master_entry.bind("<Return>", lambda event: self._locked_action())

        self.confirm_row = tk.Frame(form, bg=PANEL)
        tk.Label(
            self.confirm_row,
            text="Type it once more to be sure",
            font=self.font(17, "bold"),
            bg=PANEL,
            fg=INK,
        ).pack(anchor="w")
        self.confirm_var = tk.StringVar()
        self.confirm_entry = tk.Entry(
            self.confirm_row,
            textvariable=self.confirm_var,
            show="\u2022",
            font=self.font(20),
            width=36,
            bg="#ffffff",
            fg=INK,
            relief="solid",
            bd=2,
        )
        self.confirm_entry.pack(anchor="w", pady=(4, 14))
        self.confirm_entry.bind("<Return>", lambda event: self._locked_action())

        self.locked_btn = tk.Button(
            form,
            text="Open the Vault",
            font=self.font(19, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=24,
            pady=12,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=self._locked_action,
        )
        self.locked_btn.pack(anchor="w", pady=(4, 28))

    def _show_locked(self) -> None:
        self.open_frame.pack_forget()
        self.gate_frame.pack_forget()
        self._update_alert()
        self.locked_frame.pack(fill="both", expand=True)
        if self.vault.exists:
            self.locked_title.config(text="The vault is sealed")
            self.locked_text.config(
                text=(
                    "The switch is OFF: nothing is read and nothing is written while it is OFF. "
                    "Turn it ON with your master password. A wrong password leaves the file shut — "
                    "no back door, no partial load."
                )
            )
            self.confirm_row.pack_forget()
            self.locked_btn.config(text="Open the Vault")
        else:
            self.locked_title.config(text="First run — make your vault")
            self.locked_text.config(
                text=(
                    "Choose one master password. It is never stored anywhere — it is the only key to "
                    "the vault. If it is lost, the file does not open, so write it down and keep it "
                    "in your house."
                )
            )
            self.confirm_row.pack(fill="x", before=self.locked_btn)
            self.locked_btn.config(text="Create the Vault")
        self.master_var.set("")
        self.confirm_var.set("")
        self.switch_btn.config(text="OFF — vault sealed", bg=SWITCH_OFF)
        self.root.after(60, self._focus_master)

    def _focus_master(self) -> None:
        try:
            self.master_entry.focus_set()
        except tk.TclError:
            pass

    def _locked_action(self) -> None:
        password = self.master_var.get()
        if self.vault.exists:
            if not password:
                self._say("Enter your master password to open the vault.")
                self.sound("error")
                return
            try:
                challenge = self.verifier.begin(password)
            except vault.WrongMasterPassword:
                self.master_var.set("")
                self.sound("error")
                self._say("Wrong master password — the vault did not open.")
                messagebox.showerror(
                    "THE HANDSHAKE",
                    "Wrong master password — the vault did not open.\n\nNo partial load. Try again.",
                )
                return
            except vault.VaultError as exc:
                self.sound("error")
                self._say(str(exc))
                messagebox.showerror("THE HANDSHAKE", str(exc))
                return
            self.master_var.set("")
            if challenge is not None:
                self.sound("tap")
                self._say("The master password was right. The second gate stands before the vault.")
                self._show_gate(challenge)
                return
            self.sound("ok")
            self._say("Vault open. Everything here lives on this device.")
            self._show_open()
        else:
            confirm = self.confirm_var.get()
            if not password:
                self._say("Choose a master password first.")
                self.sound("error")
                return
            if password != confirm:
                self.confirm_var.set("")
                self.sound("error")
                self._say("The two master passwords do not match.")
                self.confirm_entry.focus_set()
                return
            try:
                self.vault.create(password)
            except vault.VaultError as exc:
                self.sound("error")
                self._say(str(exc))
                messagebox.showerror("THE HANDSHAKE", str(exc))
                return
            self.master_var.set("")
            self.confirm_var.set("")
            self.sound("ok")
            self._say("Vault created. It is encrypted on this device — nothing phones home.")
            self._show_open()
            self._open_gate_dialog(first_run=True)

    def toggle_switch(self) -> None:
        if self.vault.is_open:
            self.vault.seal()
            self.verifier.cancel()
            self.selected_index = None
            self._clear_form()
            self._say("Vault sealed. OFF means nothing is read and nothing is written.")
            self.sound("ok")
            self._show_locked()
        else:
            if self.verifier.awaiting_gate:
                self.sound("tap")
                self._say("The second gate is still waiting. Start over with the master password.")
                self._gate_start_over()
                return
            self.sound("tap")
            self._focus_master()
            self._say("The vault is sealed. Enter your master password to turn the switch ON.")

    # -- the open face ---------------------------------------------------

    def _build_open(self) -> None:
        self.open_frame = tk.Frame(self.body, bg=BG)

        left = tk.Frame(self.open_frame, bg=BG)
        left.pack(side="left", fill="both", padx=(0, 12))
        tk.Label(left, text="Accounts", font=self.font(17, "bold"), bg=BG, fg=INK).pack(
            anchor="w", pady=(0, 4)
        )
        list_frame = tk.Frame(left, bg=PANEL, highlightbackground=LINE, highlightthickness=2)
        list_frame.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(
            list_frame,
            font=self.font(16),
            bg=PANEL,
            fg=INK,
            selectbackground=ACCENT,
            selectforeground="#ffffff",
            activestyle="none",
            width=30,
            height=18,
            exportselection=False,
            relief="flat",
        )
        scroll = tk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        self.listbox.config(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        list_buttons = tk.Frame(left, bg=BG)
        list_buttons.pack(fill="x", pady=(8, 0))
        tk.Button(
            list_buttons,
            text="New Entry",
            font=self.font(16, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=12,
            pady=8,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self.new_entry,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        tk.Button(
            list_buttons,
            text="Delete Entry",
            font=self.font(16, "bold"),
            bg="#f6e3e3",
            fg=CRIMSON,
            activebackground="#e9cdcd",
            padx=12,
            pady=8,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self.delete_entry,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        tk.Button(
            left,
            text="Second Gate…",
            font=self.font(15, "bold"),
            bg="#ece7d9",
            fg=INK,
            activebackground="#ddd7c5",
            padx=12,
            pady=7,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self._open_gate_dialog,
        ).pack(fill="x", pady=(6, 0))

        tk.Button(
            left,
            text="Code Road…",
            font=self.font(15, "bold"),
            bg="#dfe9f0",
            fg="#143a51",
            activebackground="#cfdde8",
            padx=12,
            pady=7,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self._open_road_dialog,
        ).pack(fill="x", pady=(6, 0))

        tk.Button(
            left,
            text="Account Map",
            font=self.font(15, "bold"),
            bg="#e3efe4",
            fg="#1e5a2c",
            activebackground="#d3e5d5",
            padx=12,
            pady=7,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self._open_map,
        ).pack(fill="x", pady=(6, 0))

        tk.Button(
            left,
            text="Setup Assistant…",
            font=self.font(15, "bold"),
            bg="#ece7d9",
            fg=INK,
            activebackground="#ddd7c5",
            padx=12,
            pady=7,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=lambda: self._open_assistant(),
        ).pack(fill="x", pady=(6, 0))

        self.form = tk.Frame(
            self.open_frame, bg=PANEL, highlightbackground=LINE, highlightthickness=2
        )
        self.form.pack(side="left", fill="both", expand=True)
        self.form.grid_columnconfigure(1, weight=1)
        self.form.grid_rowconfigure(9, weight=1)

        row = 0
        self._make_entry_row(self.form, row, "Site", "site")
        row += 1
        self._make_entry_row(self.form, row, "Username", "username")
        row += 1

        tk.Label(
            self.form, text="Password", font=self.font(15, "bold"), bg=PANEL, fg=INK, anchor="w"
        ).grid(row=row, column=0, sticky="nw", padx=(14, 8), pady=(10, 2))
        password_holder = tk.Frame(self.form, bg=PANEL)
        password_holder.grid(row=row, column=1, sticky="ew", padx=(0, 14), pady=(10, 2))
        self.form_vars["password"] = tk.StringVar()
        self.password_entry = tk.Entry(
            password_holder,
            textvariable=self.form_vars["password"],
            show="\u2022",
            font=self.font(16),
            bg="#ffffff",
            fg=INK,
        )
        self.password_entry.pack(side="left", fill="x", expand=True)
        tk.Button(
            password_holder,
            text="Copy Password",
            font=self.font(14, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=10,
            pady=5,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self.copy_password,
        ).pack(side="left", padx=(8, 0))
        self.show_password_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            password_holder,
            text="Show",
            variable=self.show_password_var,
            font=self.font(14),
            bg=PANEL,
            fg=INK,
            activebackground=PANEL,
            selectcolor=PANEL,
            command=self._toggle_password_view,
        ).pack(side="left", padx=(8, 0))
        row += 1

        self._make_entry_row(self.form, row, "Email the account hangs on", "email")
        row += 1

        tk.Label(
            self.form, text="How it signs in", font=self.font(15, "bold"), bg=PANEL, fg=INK, anchor="w"
        ).grid(row=row, column=0, sticky="w", padx=(14, 8), pady=(10, 2))
        self.sign_in_var = tk.StringVar(value=vault.SIGN_IN_OPTIONS[0])
        self.sign_in_box = ttk.Combobox(
            self.form,
            textvariable=self.sign_in_var,
            values=vault.SIGN_IN_OPTIONS,
            state="readonly",
            font=self.font(16),
        )
        self.sign_in_box.grid(row=row, column=1, sticky="w", padx=(0, 14), pady=(10, 2))
        row += 1

        self._make_entry_row(self.form, row, "Linked accounts", "linked_accounts")
        row += 1
        self._make_entry_row(self.form, row, "Code road (where a code goes)", "code_road")
        row += 1
        self._make_entry_row(self.form, row, "Daily code limit (blank = none)", "code_limit")
        row += 1
        self._make_entry_row(self.form, row, "Last verified (YYYY-MM-DD)", "last_verified")
        row += 1

        tk.Label(
            self.form, text="Notes", font=self.font(15, "bold"), bg=PANEL, fg=INK, anchor="w"
        ).grid(row=row, column=0, sticky="nw", padx=(14, 8), pady=(10, 2))
        self.notes_text = tk.Text(
            self.form,
            font=self.font(16),
            bg="#ffffff",
            fg=INK,
            height=5,
            wrap="word",
            relief="solid",
            bd=1,
            highlightthickness=0,
        )
        self.notes_text.grid(row=row, column=1, sticky="nsew", padx=(0, 14), pady=(10, 2))
        row += 1

        self.form_buttons = tk.Frame(self.form, bg=PANEL)
        self.form_buttons.grid(row=row, column=1, sticky="e", padx=(0, 14), pady=(8, 14))
        tk.Button(
            self.form_buttons,
            text="Mark Rejected",
            font=self.font(15, "bold"),
            bg="#f6e3e3",
            fg=CRIMSON,
            activebackground="#e9cdcd",
            padx=14,
            pady=10,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self.mark_rejected,
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            self.form_buttons,
            text="Verified Today",
            font=self.font(15, "bold"),
            bg="#dfe9f0",
            fg="#143a51",
            activebackground="#cfdde8",
            padx=14,
            pady=10,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self.mark_verified_today,
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            self.form_buttons,
            text="Save Entry",
            font=self.font(18, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=22,
            pady=10,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=self.save_entry,
        ).pack(side="left")

    def _make_entry_row(self, parent: tk.Frame, row: int, text: str, key: str) -> None:
        tk.Label(
            parent, text=text, font=self.font(15, "bold"), bg=PANEL, fg=INK, anchor="w"
        ).grid(row=row, column=0, sticky="w", padx=(14, 8), pady=(10, 2))
        var = tk.StringVar()
        entry = tk.Entry(parent, textvariable=var, font=self.font(16), bg="#ffffff", fg=INK)
        entry.grid(row=row, column=1, sticky="ew", padx=(0, 14), pady=(10, 2))
        self.form_vars[key] = var

    # -- showing the open vault -----------------------------------------

    def _show_open(self) -> None:
        self.locked_frame.pack_forget()
        self.gate_frame.pack_forget()
        self.open_frame.pack(fill="both", expand=True)
        self.switch_btn.config(text="ON — vault open", bg=SWITCH_ON)
        self._refresh_entries()
        self.new_entry()
        self._update_alert()

    def _refresh_entries(self) -> None:
        self.listbox.delete(0, "end")
        for entry in self.vault.entries:
            site = entry["site"] or "(no site)"
            username = entry["username"] or "(no username)"
            prefix = ""
            if health.Health.is_rejected(entry):
                prefix = "[rejected] "
            elif health.Health.needs_test_opening(entry):
                prefix = "[test opening] "
            self.listbox.insert("end", f"{prefix}{site} — {username}")
        self._update_alert()

    def _toggle_password_view(self) -> None:
        if self.show_password_var.get():
            self.password_entry.config(show="")
        else:
            self.password_entry.config(show="\u2022")
        self.sound("tap")

    def _clear_form(self) -> None:
        for var in self.form_vars.values():
            var.set("")
        self.sign_in_var.set(vault.SIGN_IN_OPTIONS[0])
        self.notes_text.delete("1.0", "end")
        self.show_password_var.set(False)
        self.password_entry.config(show="\u2022")
        self.listbox.selection_clear(0, "end")

    def _load_form(self, entry: dict) -> None:
        for key, var in self.form_vars.items():
            var.set(entry.get(key, ""))
        self.sign_in_var.set(entry.get("sign_in", vault.SIGN_IN_OPTIONS[0]))
        self.notes_text.delete("1.0", "end")
        self.notes_text.insert("1.0", entry.get("notes", ""))
        self.show_password_var.set(False)
        self.password_entry.config(show="\u2022")

    def _collect_form(self) -> dict:
        data = {key: var.get() for key, var in self.form_vars.items()}
        data["sign_in"] = self.sign_in_var.get()
        data["notes"] = self.notes_text.get("1.0", "end-1c")
        return data

    # -- entry actions ---------------------------------------------------

    def new_entry(self) -> None:
        if not self.vault.is_open:
            return
        self.selected_index = None
        self._clear_form()
        self.form_vars["last_verified"].set(vault.today())
        self.sign_in_var.set(vault.SIGN_IN_OPTIONS[0])
        self.sound("tap")
        self._say("New entry — fill it in and press Save Entry.")

    def _on_select(self, event=None) -> None:
        selection = self.listbox.curselection()
        if not selection:
            return
        self.selected_index = selection[0]
        entry = self.vault.entries[self.selected_index]
        self._load_form(entry)
        self.sound("tap")
        self._say(f"Showing {entry['site'] or 'this account'} — edit and Save Entry.")

    def save_entry(self) -> None:
        if not self.vault.is_open:
            return
        data = self._collect_form()
        if not data["site"].strip() and not data["username"].strip():
            self.sound("error")
            self._say("Add at least a site or a username before saving.")
            messagebox.showinfo("THE HANDSHAKE", "Add at least a site or a username before saving.")
            return
        try:
            if self.selected_index is None:
                self.selected_index = self.vault.add_entry(data)
                self._say(f"Added {data['site'] or data['username']} — saved encrypted on this device.")
            else:
                self.vault.update_entry(self.selected_index, data)
                self._say(f"Saved changes to {data['site'] or data['username']}.")
        except (vault.VaultError, IndexError) as exc:
            self.sound("error")
            self._say(str(exc))
            messagebox.showerror("THE HANDSHAKE", str(exc))
            return
        self._refresh_entries()
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(self.selected_index)
        self.listbox.see(self.selected_index)
        self.sound("ok")

    def delete_entry(self) -> None:
        if not self.vault.is_open:
            return
        if self.selected_index is None or self.selected_index >= len(self.vault.entries):
            self.sound("tap")
            self._say("Select an account in the list first, then press Delete Entry.")
            messagebox.showinfo(
                "THE HANDSHAKE", "Select an account in the list first, then press Delete Entry."
            )
            return
        site = self.vault.entries[self.selected_index]["site"] or "this account"
        if not messagebox.askyesno(
            "THE HANDSHAKE", f"Delete {site} from the vault? This cannot be undone."
        ):
            self.sound("tap")
            return
        try:
            self.vault.delete_entry(self.selected_index)
        except (vault.VaultError, IndexError) as exc:
            self.sound("error")
            self._say(str(exc))
            messagebox.showerror("THE HANDSHAKE", str(exc))
            return
        self.new_entry()
        self._refresh_entries()
        self.sound("ok")
        self._say(f"Deleted {site}. The vault was rewritten encrypted.")

    def copy_password(self) -> None:
        password = self.form_vars["password"].get()
        if not password:
            self.sound("tap")
            self._say("No password in the form to copy.")
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(password)
            self.root.update()
        except tk.TclError:
            self.sound("error")
            self._say("The clipboard could not be reached.")
            return
        self.sound("ok")
        self._say("Password copied to the clipboard. Clear the clipboard when you are done.")

    # -- the Verifier's second gate --------------------------------------

    def _focus_first_gate(self) -> None:
        try:
            if self._gate_entries:
                self._gate_entries[0].focus_set()
        except tk.TclError:
            pass

    def _show_gate(self, challenge: dict) -> None:
        self.locked_frame.pack_forget()
        self.open_frame.pack_forget()
        self._update_alert()
        for child in self.gate_frame.winfo_children():
            child.destroy()
        self.gate_vars = []
        self._gate_entries = []
        self.gate_kind = challenge.get("type")
        self.switch_btn.config(text="OFF — vault sealed", bg=SWITCH_OFF)

        tk.Label(
            self.gate_frame, text="The second gate", font=self.font(24, "bold"), bg=PANEL, fg=INK
        ).pack(anchor="w", padx=28, pady=(28, 8))
        if self.gate_kind == "security":
            intro = (
                "The master password was right. Answer your security questions to open the "
                "vault — every answer must match."
            )
        elif self.gate_kind == "codes":
            intro = (
                "The master password was right. Enter one unused code from your one-time code "
                "list to open the vault. Each code works once."
            )
        else:
            intro = (
                "The master password was right. Enter the local confirm code from your second "
                "device to open the vault."
            )
        tk.Label(
            self.gate_frame,
            text=intro,
            font=self.font(16),
            bg=PANEL,
            fg=MUTED,
            justify="left",
            wraplength=820,
        ).pack(anchor="w", padx=28, pady=(0, 16))

        form = tk.Frame(self.gate_frame, bg=PANEL)
        form.pack(fill="x", padx=28)

        if self.gate_kind == "security":
            for question in challenge.get("questions", []):
                tk.Label(
                    form,
                    text=question,
                    font=self.font(17, "bold"),
                    bg=PANEL,
                    fg=INK,
                    justify="left",
                    wraplength=780,
                ).pack(anchor="w", pady=(0, 2))
                var = tk.StringVar()
                entry = tk.Entry(
                    form,
                    textvariable=var,
                    font=self.font(18),
                    width=40,
                    bg="#ffffff",
                    fg=INK,
                    relief="solid",
                    bd=2,
                )
                entry.pack(anchor="w", pady=(0, 12))
                entry.bind("<Return>", lambda event: self._gate_action())
                self.gate_vars.append(var)
                self._gate_entries.append(entry)
        else:
            prompt = "One-time code" if self.gate_kind == "codes" else "Local confirm code"
            tk.Label(form, text=prompt, font=self.font(17, "bold"), bg=PANEL, fg=INK).pack(
                anchor="w"
            )
            var = tk.StringVar()
            entry = tk.Entry(
                form,
                textvariable=var,
                show="\u2022",
                font=self.font(20),
                width=36,
                bg="#ffffff",
                fg=INK,
                relief="solid",
                bd=2,
            )
            entry.pack(anchor="w", pady=(4, 12))
            entry.bind("<Return>", lambda event: self._gate_action())
            self.gate_vars.append(var)
            self._gate_entries.append(entry)

        buttons = tk.Frame(self.gate_frame, bg=PANEL)
        buttons.pack(anchor="w", padx=28, pady=(8, 28))
        tk.Button(
            buttons,
            text="Answer the Gate",
            font=self.font(19, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=24,
            pady=12,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=self._gate_action,
        ).pack(side="left")
        tk.Button(
            buttons,
            text="Start Over",
            font=self.font(16, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=18,
            pady=12,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=self._gate_start_over,
        ).pack(side="left", padx=(12, 0))

        self.gate_frame.pack(fill="both", expand=True)
        self.root.after(60, self._focus_first_gate)

    def _gate_action(self) -> None:
        if not self.verifier.awaiting_gate or not self.gate_vars:
            self._show_locked()
            return
        if self.gate_kind == "security":
            answer = [var.get() for var in self.gate_vars]
        else:
            answer = self.gate_vars[0].get()
        try:
            opened = self.verifier.verify(answer)
        except verifier.VerifierError as exc:
            self.sound("error")
            self._say(str(exc))
            return
        if not opened:
            for var in self.gate_vars:
                var.set("")
            self.sound("error")
            self._say("The gate did not open — the answer was refused.")
            messagebox.showwarning(
                "THE HANDSHAKE",
                "The gate did not open — the answer was refused.\n\nThe vault stays sealed. Try again.",
            )
            self._focus_first_gate()
            return
        self.gate_vars = []
        self.gate_kind = None
        self.sound("ok")
        self._say("Vault open — the second gate answered.")
        self._show_open()

    def _gate_start_over(self) -> None:
        self.verifier.cancel()
        self.gate_vars = []
        self.gate_kind = None
        self.sound("tap")
        self._say("The vault stays sealed. Start again with the master password.")
        self._show_locked()

    # -- the second gate dialog (inside the open vault only) -------------

    def _open_gate_dialog(self, first_run: bool = False) -> None:
        if not self.vault.is_open:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("THE HANDSHAKE — Second Gate")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.geometry("760x680")
        try:
            dialog.grab_set()
        except tk.TclError:
            pass

        current = self.verifier.gate_type()
        tk.Label(
            dialog, text="The second gate", font=self.font(24, "bold"), bg=PANEL, fg=INK
        ).pack(anchor="w", padx=22, pady=(18, 4))
        tk.Label(
            dialog,
            text=(
                "After the master password, the Verifier can ask one more proof before the "
                "vault opens. The gate lives inside the encrypted vault and can only be changed "
                "here, from inside the open vault. Right now: "
                f"{self.verifier.description()}."
            ),
            font=self.font(14),
            bg=PANEL,
            fg=MUTED,
            justify="left",
            wraplength=700,
        ).pack(anchor="w", padx=22, pady=(0, 10))

        choice = tk.StringVar(value=current or "none")
        options = [
            ("none", "No second gate — the master password alone"),
            ("security", "Security questions"),
            ("codes", "One-time code list"),
            ("local", "Local confirm code for a second device"),
        ]
        area = tk.Frame(dialog, bg=PANEL)
        state: dict = {"pairs": [], "codes_text": None, "local_var": None}

        def refresh() -> None:
            for child in area.winfo_children():
                child.destroy()
            state["pairs"] = []
            state["codes_text"] = None
            state["local_var"] = None
            kind = choice.get()
            if kind == "none":
                tk.Label(
                    area,
                    text="The master password alone will open the vault.",
                    font=self.font(15),
                    bg=PANEL,
                    fg=MUTED,
                ).pack(anchor="w")
            elif kind == "security":
                tk.Label(
                    area,
                    text=(
                        "Questions are shown before the vault opens. Answers are stored hashed — "
                        "enter them again to set the gate."
                    ),
                    font=self.font(13),
                    bg=PANEL,
                    fg=MUTED,
                    justify="left",
                    wraplength=690,
                ).pack(anchor="w", pady=(0, 6))
                pairs_holder = tk.Frame(area, bg=PANEL)
                pairs_holder.pack(fill="x")

                def add_pair(question_text: str = "") -> None:
                    row = tk.Frame(pairs_holder, bg=PANEL)
                    row.pack(fill="x", pady=(0, 8))
                    question_var = tk.StringVar(value=question_text)
                    answer_var = tk.StringVar()
                    tk.Label(
                        row, text="Question", font=self.font(13, "bold"), bg=PANEL, fg=INK
                    ).pack(anchor="w")
                    tk.Entry(
                        row,
                        textvariable=question_var,
                        font=self.font(15),
                        width=60,
                        bg="#ffffff",
                        fg=INK,
                    ).pack(fill="x")
                    tk.Label(
                        row, text="Answer", font=self.font(13, "bold"), bg=PANEL, fg=INK
                    ).pack(anchor="w")
                    tk.Entry(
                        row,
                        textvariable=answer_var,
                        font=self.font(15),
                        width=60,
                        bg="#ffffff",
                        fg=INK,
                    ).pack(fill="x")
                    state["pairs"].append((question_var, answer_var))

                existing = (
                    self.verifier.gate().get("questions", []) if current == "security" else []
                )
                if existing:
                    for question in existing:
                        add_pair(question)
                else:
                    add_pair()
                tk.Button(
                    area,
                    text="+ Another question",
                    font=self.font(14, "bold"),
                    bg="#e9e4d5",
                    fg=INK,
                    activebackground="#dad4c2",
                    padx=10,
                    pady=5,
                    relief="raised",
                    bd=2,
                    cursor="hand2",
                    command=add_pair,
                ).pack(anchor="w", pady=(4, 0))
            elif kind == "codes":
                tk.Label(
                    area,
                    text=(
                        "One code per line. Each code works once. Codes are stored hashed — "
                        "enter the whole list again to set the gate."
                    ),
                    font=self.font(13),
                    bg=PANEL,
                    fg=MUTED,
                    justify="left",
                    wraplength=690,
                ).pack(anchor="w", pady=(0, 6))
                text_box = tk.Text(area, font=self.font(15), height=8, bg="#ffffff", fg=INK, wrap="word")
                text_box.pack(fill="both", expand=True)
                state["codes_text"] = text_box
            else:
                tk.Label(
                    area,
                    text=(
                        "A code you keep on your second device and type here before the vault "
                        "opens. Stored hashed."
                    ),
                    font=self.font(13),
                    bg=PANEL,
                    fg=MUTED,
                    justify="left",
                    wraplength=690,
                ).pack(anchor="w", pady=(0, 6))
                var = tk.StringVar()
                tk.Entry(
                    area,
                    textvariable=var,
                    show="\u2022",
                    font=self.font(18),
                    width=36,
                    bg="#ffffff",
                    fg=INK,
                    relief="solid",
                    bd=2,
                ).pack(anchor="w")
                state["local_var"] = var

        for value, text in options:
            tk.Radiobutton(
                dialog,
                text=text,
                value=value,
                variable=choice,
                font=self.font(16),
                bg=PANEL,
                fg=INK,
                activebackground=PANEL,
                selectcolor=PANEL,
                anchor="w",
                command=refresh,
            ).pack(fill="x", padx=22, pady=2)

        def save() -> None:
            kind = choice.get()
            try:
                if kind == "none":
                    self.verifier.remove_gate()
                elif kind == "security":
                    self.verifier.set_security_questions(
                        [(question.get(), answer.get()) for question, answer in state["pairs"]]
                    )
                elif kind == "codes":
                    lines = (
                        state["codes_text"].get("1.0", "end-1c").splitlines()
                        if state["codes_text"] is not None
                        else []
                    )
                    self.verifier.set_one_time_codes(lines)
                else:
                    self.verifier.set_local_code(
                        state["local_var"].get() if state["local_var"] is not None else ""
                    )
            except verifier.VerifierError as exc:
                self.sound("error")
                messagebox.showerror("THE HANDSHAKE", str(exc), parent=dialog)
                return
            self.sound("ok")
            self._say(f"Second gate: {self.verifier.description()}.")
            dialog.destroy()
            if first_run and self.verifier.has_gate():
                messagebox.showinfo(
                    "THE HANDSHAKE",
                    "Your second gate is set. Keep its answers or codes safe: they are stored "
                    "hashed, and only the open vault can change them.",
                    parent=self.root,
                )

        buttons = tk.Frame(dialog, bg=PANEL)
        buttons.pack(side="bottom", anchor="e", padx=22, pady=(4, 18))
        tk.Button(
            buttons,
            text="Save the Gate",
            font=self.font(17, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=18,
            pady=9,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=save,
        ).pack(side="left")
        tk.Button(
            buttons,
            text="Cancel",
            font=self.font(15, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=14,
            pady=9,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=dialog.destroy,
        ).pack(side="left", padx=(10, 0))

        area.pack(fill="both", expand=True, padx=22, pady=10)
        refresh()

    # -- the code road dialog (outward verification) ---------------------

    def _open_road_dialog(self) -> None:
        if not self.vault.is_open:
            return
        if self.selected_index is None or self.selected_index >= len(self.vault.entries):
            self.sound("tap")
            self._say("Select an account in the list first, then open Code Road.")
            messagebox.showinfo(
                "THE HANDSHAKE", "Select an account in the list first, then open Code Road."
            )
            return
        index = self.selected_index
        dialog = tk.Toplevel(self.root)
        dialog.title("THE HANDSHAKE — Code Road")
        dialog.configure(bg=PANEL)
        dialog.transient(self.root)
        dialog.geometry("720x560")
        try:
            dialog.grab_set()
        except tk.TclError:
            pass

        entry = self.vault.entries[index]
        heading = entry["site"] or entry["username"] or "this account"
        tk.Label(
            dialog,
            text="The road before a code is asked",
            font=self.font(22, "bold"),
            bg=PANEL,
            fg=INK,
        ).pack(anchor="w", padx=22, pady=(18, 4))
        tk.Label(dialog, text=heading, font=self.font(17, "bold"), bg=PANEL, fg=ACCENT).pack(
            anchor="w", padx=22, pady=(0, 12)
        )

        road_var = tk.StringVar()
        warning_var = tk.StringVar()
        state_var = tk.StringVar()

        tk.Label(
            dialog, text="Where the code goes", font=self.font(15, "bold"), bg=PANEL, fg=INK
        ).pack(anchor="w", padx=22)
        tk.Label(
            dialog,
            textvariable=road_var,
            font=self.font(16),
            bg=PANEL,
            fg=INK,
            justify="left",
            wraplength=660,
        ).pack(anchor="w", padx=22, pady=(2, 12))
        tk.Label(
            dialog, text="Today's code requests", font=self.font(15, "bold"), bg=PANEL, fg=INK
        ).pack(anchor="w", padx=22)
        tk.Label(
            dialog,
            textvariable=state_var,
            font=self.font(16),
            bg=PANEL,
            fg=INK,
            justify="left",
            wraplength=660,
        ).pack(anchor="w", padx=22, pady=(2, 12))
        tk.Label(
            dialog,
            text="If you request a code now",
            font=self.font(15, "bold"),
            bg=PANEL,
            fg=INK,
        ).pack(anchor="w", padx=22)
        warning_label = tk.Label(
            dialog,
            textvariable=warning_var,
            font=self.font(16),
            bg=PANEL,
            fg=INK,
            justify="left",
            wraplength=660,
        )
        warning_label.pack(anchor="w", padx=22, pady=(2, 12))

        def current_entry() -> dict:
            entries = self.vault.entries
            if index < len(entries):
                return entries[index]
            return entry

        def refresh() -> None:
            current = current_entry()
            preview = self.verifier.preview_code_request(current)
            state = self.verifier.code_state(current)
            road_var.set(preview["road"])
            limit_text = (
                "no daily limit set"
                if state["limit"] is None
                else f"daily limit {state['limit']}"
            )
            state_var.set(f"{state['count']} request(s) logged today — {limit_text}.")
            warning_var.set(preview["warning"])
            warning_label.config(fg=CRIMSON if preview["tripped"] else INK)

        def log_request() -> None:
            current = current_entry()
            preview = self.verifier.preview_code_request(current)
            if preview["tripped"]:
                if not messagebox.askyesno(
                    "THE HANDSHAKE",
                    preview["warning"] + "\n\nLog this request anyway?",
                    parent=dialog,
                ):
                    self.sound("tap")
                    return
            try:
                self.verifier.record_code_request(current)
            except (verifier.VerifierError, vault.VaultError) as exc:
                self.sound("error")
                messagebox.showerror("THE HANDSHAKE", str(exc), parent=dialog)
                return
            self.sound("ok")
            self._say(f"Code request logged for {heading}.")
            refresh()

        buttons = tk.Frame(dialog, bg=PANEL)
        buttons.pack(side="bottom", anchor="e", padx=22, pady=(4, 18))
        tk.Button(
            buttons,
            text="Log a Code Request",
            font=self.font(16, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=16,
            pady=9,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=log_request,
        ).pack(side="left")
        tk.Button(
            buttons,
            text="Close",
            font=self.font(15, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=14,
            pady=9,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=dialog.destroy,
        ).pack(side="left", padx=(10, 0))

        refresh()

    # -- the Health Check: stale-key alarm and Account Map ---------------

    def _select_entry(self, index: int) -> None:
        if not self.vault.is_open or not 0 <= index < len(self.vault.entries):
            return
        self.selected_index = index
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self._load_form(self.vault.entries[index])

    def mark_rejected(self) -> None:
        if not self.vault.is_open:
            return
        if self.selected_index is None or self.selected_index >= len(self.vault.entries):
            self.sound("tap")
            self._say("Select an account in the list first, then Mark Rejected.")
            messagebox.showinfo(
                "THE HANDSHAKE", "Select an account in the list first, then Mark Rejected."
            )
            return
        entry = self.vault.entries[self.selected_index]
        name = entry["site"] or entry["username"] or "this account"
        try:
            self.health.mark_rejected(self.selected_index)
        except (health.HealthError, vault.VaultError, IndexError) as exc:
            self.sound("error")
            self._say(str(exc))
            return
        index = self.selected_index
        self._refresh_entries()
        self._select_entry(index)
        self.sound("ok")
        self._say(
            f"Marked {name} rejected. It stays flagged until its password is replaced."
        )

    def mark_verified_today(self) -> None:
        if not self.vault.is_open:
            return
        if self.selected_index is None or self.selected_index >= len(self.vault.entries):
            self.sound("tap")
            self._say("Select an account in the list first, then Verified Today.")
            messagebox.showinfo(
                "THE HANDSHAKE", "Select an account in the list first, then Verified Today."
            )
            return
        entry = self.vault.entries[self.selected_index]
        name = entry["site"] or entry["username"] or "this account"
        try:
            self.health.mark_verified_today(self.selected_index)
        except (health.HealthError, vault.VaultError, IndexError) as exc:
            self.sound("error")
            self._say(str(exc))
            return
        index = self.selected_index
        self._refresh_entries()
        self._select_entry(index)
        self.sound("ok")
        self._say(f"Marked {name} verified today. The key is trusted again.")

    def _open_map(self) -> None:
        if not self.vault.is_open:
            return
        data = self.health.account_map()
        window = tk.Toplevel(self.root)
        window.title("THE HANDSHAKE — Account Map")
        window.configure(bg=BG)
        window.transient(self.root)
        try:
            window.state("zoomed")
        except tk.TclError:
            window.geometry("1100x760")

        tk.Label(
            window, text="Account Map", font=self.font(24, "bold"), bg=BG, fg=INK
        ).pack(anchor="w", padx=18, pady=(14, 0))
        tk.Label(
            window,
            text=(
                "Every account on its spoke from your main email, with the exact username "
                "shown. Tap any account to open it in the vault."
            ),
            font=self.font(14),
            bg=BG,
            fg=MUTED,
        ).pack(anchor="w", padx=18, pady=(0, 4))
        if data["missing"]:
            tk.Label(
                window,
                text="Partial map: " + "; ".join(data["missing"]) + ".",
                font=self.font(14, "bold"),
                bg="#fbe9c9",
                fg="#6b4a10",
                anchor="w",
                justify="left",
                wraplength=1000,
                padx=12,
                pady=6,
            ).pack(fill="x", padx=18, pady=(0, 4))

        canvas = tk.Canvas(window, bg=PANEL, highlightthickness=0)
        canvas.pack(fill="both", expand=True, padx=18, pady=4)

        def draw(event=None) -> None:
            canvas.delete("all")
            width = max(canvas.winfo_width(), 640)
            height = max(canvas.winfo_height(), 440)
            cx, cy = width / 2, height / 2
            nodes = data["nodes"]
            if not nodes:
                canvas.create_text(
                    cx,
                    cy,
                    text=(
                        "No accounts entered yet — the map is empty.\n"
                        "Add accounts in the vault and each one appears here on its spoke."
                    ),
                    font=self.font(18, "bold"),
                    fill=MUTED,
                    justify="center",
                    width=560,
                )
                return
            radius_x = max(width / 2 - 150, 180)
            radius_y = max(height / 2 - 120, 140)
            center_text = data["center"] or "no main email recorded"
            canvas.create_oval(
                cx - 130,
                cy - 44,
                cx + 130,
                cy + 44,
                fill="#dfe9f0",
                outline=ACCENT,
                width=3,
            )
            canvas.create_text(
                cx,
                cy,
                text=center_text,
                font=self.font(14, "bold"),
                fill=INK,
                width=230,
                justify="center",
            )
            count = len(nodes)
            for position, node in enumerate(nodes):
                angle = -math.pi / 2 + (2 * math.pi * position / count)
                x = cx + radius_x * math.cos(angle)
                y = cy + radius_y * math.sin(angle)
                x = min(max(x, 100), width - 100)
                y = min(max(y, 70), height - 70)
                tag = f"node{node['index']}"
                canvas.create_line(cx, cy, x, y, fill="#c2d2dd", width=2, tags=(tag,))
                canvas.create_oval(
                    x - 90,
                    y - 46,
                    x + 90,
                    y + 46,
                    fill="#ffffff",
                    outline=ACCENT,
                    width=2,
                    tags=(tag, "clickable"),
                )
                lines = [node["site"] or "(no site)", node["username"] or "(no username)"]
                if node["email"]:
                    lines.append(node["email"])
                if node["linked"]:
                    lines.append("via " + node["linked"])
                canvas.create_text(
                    x,
                    y,
                    text="\n".join(lines),
                    font=self.font(11, "bold"),
                    fill=INK,
                    justify="center",
                    width=165,
                    tags=(tag, "clickable"),
                )
            canvas.tag_bind("clickable", "<Button-1>", on_click)

        def on_click(event=None) -> None:
            tags = canvas.gettags("current")
            for tag in tags:
                if tag.startswith("node"):
                    try:
                        index = int(tag[4:])
                    except ValueError:
                        return
                    window.destroy()
                    self._select_entry(index)
                    self.sound("tap")
                    self._say("Opened the account from the Account Map.")
                    return

        bottom = tk.Frame(window, bg=BG)
        bottom.pack(fill="x", padx=18, pady=(4, 12))
        tk.Button(
            bottom,
            text="Close the Map",
            font=self.font(15, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=16,
            pady=8,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=window.destroy,
        ).pack(side="right")
        canvas.bind("<Configure>", draw)
        window.after(120, draw)

    # -- the Setup Assistant ---------------------------------------------

    ASSISTANT_STEPS = (
        ("site", "Site", "Which site or service is this account for? (for example github.com)"),
        (
            "username",
            "Username",
            "What username signs in here? Write it exactly as the site shows it.",
        ),
        (
            "password",
            "Password",
            "The password for this account. It is stored encrypted in your vault.",
        ),
        (
            "email",
            "Email the account hangs on",
            "Which email address does this account belong to? Codes and resets go here.",
        ),
        ("sign_in", "How it signs in", "Choose how this site proves it is you."),
        (
            "linked_accounts",
            "Linked accounts",
            "Does this account hang on another one? (for example: itch.io signs in through GitHub aarpoman1)",
        ),
        (
            "code_road",
            "Code road",
            "Where does a code from this site go? (which email, which phone, which linked account)",
        ),
        (
            "code_limit",
            "Daily code limit",
            "How many codes can this site send per day? Leave blank if you don't know.",
        ),
    )

    def _open_assistant(self) -> None:
        if not self.vault.is_open:
            return
        window = tk.Toplevel(self.root)
        window.title("THE HANDSHAKE — Setup Assistant")
        window.configure(bg=PANEL)
        window.transient(self.root)
        window.geometry("760x560")
        try:
            window.grab_set()
        except tk.TclError:
            pass

        state = {"step": 0, "account": 1, "values": {key: tk.StringVar() for key, _, _ in self.ASSISTANT_STEPS}}
        state["values"]["sign_in"].set(vault.SIGN_IN_OPTIONS[0])

        tk.Label(
            window, text="Setup Assistant", font=self.font(24, "bold"), bg=PANEL, fg=INK
        ).pack(anchor="w", padx=24, pady=(20, 2))
        progress_var = tk.StringVar()
        tk.Label(
            window, textvariable=progress_var, font=self.font(14, "bold"), bg=PANEL, fg=ACCENT
        ).pack(anchor="w", padx=24)
        prompt_var = tk.StringVar()
        tk.Label(
            window,
            textvariable=prompt_var,
            font=self.font(17),
            bg=PANEL,
            fg=INK,
            justify="left",
            wraplength=700,
        ).pack(anchor="w", padx=24, pady=(14, 8))

        field_holder = tk.Frame(window, bg=PANEL)
        field_holder.pack(anchor="w", padx=24, fill="x")

        hint_var = tk.StringVar(
            value="Enter your accounts one at a time. Skip any site you don't want to add now."
        )
        buttons = tk.Frame(window, bg=PANEL)
        buttons.pack(side="bottom", fill="x", padx=24, pady=(8, 18))

        def current_field():
            key = self.ASSISTANT_STEPS[state["step"]][0]
            return key, state["values"][key]

        def show_step() -> None:
            for child in field_holder.winfo_children():
                child.destroy()
            key, title, prompt = self.ASSISTANT_STEPS[state["step"]]
            progress_var.set(
                f"Account {state['account']} · step {state['step'] + 1} of {len(self.ASSISTANT_STEPS)} — {title}"
            )
            prompt_var.set(prompt)
            if key == "sign_in":
                box = ttk.Combobox(
                    field_holder,
                    textvariable=state["values"][key],
                    values=vault.SIGN_IN_OPTIONS,
                    state="readonly",
                    font=self.font(18),
                    width=28,
                )
                box.pack(anchor="w")
                box.focus_set()
            else:
                entry = tk.Entry(
                    field_holder,
                    textvariable=state["values"][key],
                    font=self.font(19),
                    width=42,
                    bg="#ffffff",
                    fg=INK,
                    relief="solid",
                    bd=2,
                    show="\u2022" if key == "password" else "",
                )
                entry.pack(anchor="w")
                entry.focus_set()
                entry.bind("<Return>", lambda event: next_step())
            hint_var.set(
                "Enter your accounts one at a time. Skip any site you don't want to add now, "
                "or press Finish when the vault is ready."
            )

        def save_current() -> bool:
            values = {key: var.get() for key, var in state["values"].items()}
            if not values["site"].strip() and not values["username"].strip():
                messagebox.showinfo(
                    "THE HANDSHAKE",
                    "Add at least a site or a username for this account, or press Skip Account.",
                    parent=window,
                )
                return False
            entry = vault.blank_entry()
            entry.update(values)
            try:
                self.vault.add_entry(entry)
            except (vault.VaultError, ValueError) as exc:
                self.sound("error")
                messagebox.showerror("THE HANDSHAKE", str(exc), parent=window)
                return False
            for var in state["values"].values():
                var.set("")
            state["values"]["sign_in"].set(vault.SIGN_IN_OPTIONS[0])
            state["step"] = 0
            state["account"] += 1
            self._refresh_entries()
            self.sound("ok")
            return True

        def next_step() -> None:
            if state["step"] >= len(self.ASSISTANT_STEPS) - 1:
                if save_current():
                    show_step()
                return
            state["step"] += 1
            self.sound("tap")
            show_step()

        def back_step() -> None:
            if state["step"] == 0:
                self.sound("tap")
                self._say("Already at the first step of this account.")
                return
            state["step"] -= 1
            self.sound("tap")
            show_step()

        def skip_account() -> None:
            for var in state["values"].values():
                var.set("")
            state["values"]["sign_in"].set(vault.SIGN_IN_OPTIONS[0])
            state["step"] = 0
            state["account"] += 1
            self.sound("tap")
            show_step()

        def finish() -> None:
            has_data = any(
                var.get().strip()
                for key, var in state["values"].items()
                if key != "sign_in"
            )
            if has_data and not save_current():
                return
            window.destroy()
            self._refresh_entries()
            self.sound("ok")
            self._say("Setup finished. Here is your Account Map.")
            self._open_map()

        tk.Label(
            buttons,
            textvariable=hint_var,
            font=self.font(12),
            bg=PANEL,
            fg=MUTED,
            justify="left",
            wraplength=700,
        ).pack(anchor="w", pady=(0, 8))
        row = tk.Frame(buttons, bg=PANEL)
        row.pack(fill="x")
        tk.Button(
            row,
            text="Back",
            font=self.font(15, "bold"),
            bg="#e9e4d5",
            fg=INK,
            activebackground="#dad4c2",
            padx=14,
            pady=9,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=back_step,
        ).pack(side="left")
        tk.Button(
            row,
            text="Skip Account",
            font=self.font(15, "bold"),
            bg="#f6e3e3",
            fg=CRIMSON,
            activebackground="#e9cdcd",
            padx=14,
            pady=9,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=skip_account,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            row,
            text="Finish and Show Map",
            font=self.font(15, "bold"),
            bg="#dfe9f0",
            fg="#143a51",
            activebackground="#cfdde8",
            padx=14,
            pady=9,
            relief="raised",
            bd=2,
            cursor="hand2",
            command=finish,
        ).pack(side="right")
        tk.Button(
            row,
            text="Next",
            font=self.font(16, "bold"),
            bg=ACCENT,
            fg="#ffffff",
            activebackground="#143a51",
            activeforeground="#ffffff",
            padx=18,
            pady=9,
            relief="raised",
            bd=3,
            cursor="hand2",
            command=next_step,
        ).pack(side="right", padx=(0, 8))

        show_step()

    # -- closing ---------------------------------------------------------

    def _on_close(self) -> None:
        if self.vault.is_open:
            self.vault.seal()
        self.root.destroy()


def main() -> None:
    vault_path = sys.argv[1] if len(sys.argv) > 1 else None
    root = tk.Tk()
    HandshakeFace(root, vault_path)
    root.mainloop()


if __name__ == "__main__":
    main()
