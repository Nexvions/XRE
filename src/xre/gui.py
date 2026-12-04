"""Tkinter interface for the XRE GitHub repository downloader."""

import queue
import shutil
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from xre.auth import XREAuth
from xre.supabase_client import save_repository
from xre.downloader import download_repository
from xre.input.url_validator import check_github_link
from xre.repository.github_client import get_repository_info


class LoginWindow:
    def __init__(self, root, auth, on_success):
        self.root = root
        self.auth = auth
        self.on_success = on_success
        self.window = tk.Toplevel(root)
        self.window.title("XRE - Account")
        self.window.geometry("390x310")
        self.window.resizable(False, False)
        self.window.protocol("WM_DELETE_WINDOW", self._close)

        frame = ttk.Frame(self.window, padding=22)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="XRE ACCOUNT", font=("Segoe UI", 17, "bold")).pack(pady=(0, 18))
        ttk.Label(frame, text="Email").pack(anchor="w")
        self.email_entry = ttk.Entry(frame, width=42)
        self.email_entry.pack(fill="x", pady=(4, 12))
        ttk.Label(frame, text="Password").pack(anchor="w")
        self.password_entry = ttk.Entry(frame, show="*", width=42)
        self.password_entry.pack(fill="x", pady=(4, 16))

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Login", command=self.login).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ttk.Button(buttons, text="Sign Up", command=self.sign_up).pack(side="left", expand=True, fill="x", padx=(5, 0))
        self.status = ttk.Label(frame, text="Log in or create an account.", foreground="gray")
        self.status.pack(pady=14)

        self.window.transient(root)
        self.window.grab_set()

    def _credentials(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()
        if not email or not password:
            messagebox.showwarning("Missing information", "Enter your email and password.", parent=self.window)
            return None
        if len(password) < 6:
            messagebox.showwarning("Password", "Password must contain at least 6 characters.", parent=self.window)
            return None
        return email, password

    def login(self):
        values = self._credentials()
        if not values:
            return
        try:
            self.auth.login(*values)
            if not self.auth.is_authenticated():
                raise RuntimeError("Login did not create an active session.")
            self.window.destroy()
            self.on_success()
        except Exception as exc:
            messagebox.showerror("Login failed", str(exc), parent=self.window)

    def sign_up(self):
        values = self._credentials()
        if not values:
            return
        try:
            response = self.auth.sign_up(*values)
            user = getattr(response, "user", None)
            session = getattr(response, "session", None)
            if session is not None and self.auth.is_authenticated():
                self.window.destroy()
                self.on_success()
            elif user is not None:
                messagebox.showinfo(
                    "Account created",
                    "Account created. If Email Confirmation is enabled in Supabase, confirm your email, then log in.",
                    parent=self.window,
                )
            else:
                messagebox.showinfo("Account", "Supabase accepted the sign-up request. Try logging in.", parent=self.window)
        except Exception as exc:
            messagebox.showerror("Sign up failed", str(exc), parent=self.window)

    def _close(self):
        self.root.destroy()


class XREWindow:
    def __init__(self, root, auth):
        self.root = root
        self.auth = auth
        self.root.title("XRE - GitHub Repository Downloader")
        self.root.geometry("650x500")
        self.root.minsize(560, 430)

        self.messages = queue.Queue()
        self.download_running = False
        self.location = tk.StringVar(value=str(Path.home() / "Downloads"))

        main = ttk.Frame(root, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="XRE", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        ttk.Label(main, text="Download GitHub repositories and save them to your account.").pack(anchor="w", pady=(0, 18))

        ttk.Label(main, text="GitHub Repository URL").pack(anchor="w")
        self.url_entry = ttk.Entry(main)
        self.url_entry.pack(fill="x", pady=(5, 12))

        ttk.Label(main, text="Download folder").pack(anchor="w")
        folder_row = ttk.Frame(main)
        folder_row.pack(fill="x", pady=(5, 14))
        self.folder_entry = ttk.Entry(folder_row, textvariable=self.location)
        self.folder_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(folder_row, text="Browse", command=self.choose_folder).pack(side="left", padx=(8, 0))

        self.download_button = ttk.Button(main, text="Download Repository", command=self.start_download)
        self.download_button.pack(anchor="w")

        self.progress = ttk.Progressbar(main, mode="indeterminate")
        self.progress.pack(fill="x", pady=(14, 8))
        self.status = ttk.Label(main, text="Ready.")
        self.status.pack(anchor="w")

        ttk.Label(main, text="Activity Log").pack(anchor="w", pady=(16, 5))
        self.log = tk.Text(main, height=10, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(12, 0))
        ttk.Button(bottom, text="Logout", command=self.logout).pack(side="right")

        self.root.after(100, self.process_messages)

    def choose_folder(self):
        folder = filedialog.askdirectory(initialdir=self.location.get())
        if folder:
            self.location.set(folder)

    def write_log(self, message):
        self.log.configure(state="normal")
        self.log.insert("end", str(message) + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start_download(self):
        if self.download_running:
            return
        url = self.url_entry.get().strip()
        location = self.location.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Enter a GitHub repository URL.")
            return
        if not location or not Path(location).is_dir():
            messagebox.showwarning("Folder", "Choose an existing download folder.")
            return

        valid, owner, repo = check_github_link(url)
        if not valid:
            messagebox.showerror("Invalid URL", "Enter a valid GitHub repository URL.")
            return

        git_path = shutil.which("git")
        if not git_path:
            messagebox.showerror("Git not found", "Install Git for Windows and make sure Git is added to PATH.")
            return

        self.download_running = True
        self.download_button.configure(state="disabled")
        self.progress.start(10)
        self.status.configure(text="Downloading...")
        self.write_log(f"Starting: {owner}/{repo}")

        thread = threading.Thread(
            target=self._download_worker,
            args=(url, owner, repo, git_path, location),
            daemon=True,
        )
        thread.start()

    def _download_worker(self, url, owner, repo, git_path, location):
        try:
            info = get_repository_info(owner, repo)
            if not info:
                raise RuntimeError("Could not retrieve repository information from GitHub.")

            result = download_repository(
                url,
                git_path,
                location=location,
                logger=lambda message: self.messages.put(("log", message)),
                progress_callback=lambda *args: self.messages.put(("progress", args)),
            )
            if not result:
                raise RuntimeError("Repository download failed.")

            self.messages.put(("saved", (info, url, result)))
        except Exception as exc:
            self.messages.put(("error", str(exc)))

    def process_messages(self):
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    self.write_log(payload)
                elif kind == "progress":
                    # The downloader may report progress in different formats.
                    pass
                elif kind == "saved":
                    info, url, destination = payload
                    name = info.get("name") or url.rstrip("/").split("/")[-1]
                    stars = info.get("stars", 0)
                    forks = info.get("forks", 0)
                    try:
                        save_repository(self.auth.client, name, url, stars, forks)
                        self.write_log(f"Saved to Supabase: {name}")
                        self.status.configure(text=f"Download complete: {destination}")
                        messagebox.showinfo("Success", f"Repository downloaded and saved to Supabase.\n\n{destination}")
                    except Exception as exc:
                        self.status.configure(text="Downloaded, but database save failed.")
                        self.write_log(f"Supabase save error: {exc}")
                        messagebox.showwarning(
                            "Database save failed",
                            f"The repository was downloaded, but could not be saved to Supabase:\n{exc}",
                        )
                    self._finish_download()
                elif kind == "error":
                    self.write_log(f"ERROR: {payload}")
                    self.status.configure(text="Operation failed.")
                    messagebox.showerror("XRE error", payload)
                    self._finish_download()
        except queue.Empty:
            pass
        if self.root.winfo_exists():
            self.root.after(100, self.process_messages)

    def _finish_download(self):
        self.download_running = False
        self.progress.stop()
        self.download_button.configure(state="normal")

    def logout(self):
        try:
            self.auth.logout()
        except Exception as exc:
            messagebox.showerror("Logout error", str(exc))
            return
        self.root.destroy()
        launch_app()


def launch_app():
    root = tk.Tk()
    root.withdraw()
    try:
        auth = XREAuth()
    except Exception as exc:
        messagebox.showerror("Supabase configuration", str(exc))
        root.destroy()
        return

    def open_main_window():
        root.deiconify()
        XREWindow(root, auth)

    LoginWindow(root, auth, open_main_window)
    root.mainloop()


if __name__ == "__main__":
    launch_app()
