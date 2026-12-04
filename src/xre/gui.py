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
    """Login and sign-up screen displayed in the main Tk window."""

    def __init__(self, root, auth, on_success):
        self.root = root
        self.auth = auth
        self.on_success = on_success

        self.root.title("XRE - Account")
        self.root.geometry("420x340")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self._clear_window()

        frame = ttk.Frame(self.root, padding=24)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text="XRE ACCOUNT",
            font=("Segoe UI", 19, "bold"),
        ).pack(pady=(0, 20))

        ttk.Label(frame, text="Email").pack(anchor="w")
        self.email_entry = ttk.Entry(frame)
        self.email_entry.pack(fill="x", pady=(5, 14))

        ttk.Label(frame, text="Password").pack(anchor="w")
        self.password_entry = ttk.Entry(frame, show="*")
        self.password_entry.pack(fill="x", pady=(5, 18))
        self.password_entry.bind("<Return>", lambda event: self.login())

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x")

        ttk.Button(
            buttons,
            text="Login",
            command=self.login,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ttk.Button(
            buttons,
            text="Sign Up",
            command=self.sign_up,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.status = ttk.Label(
            frame,
            text="Log in or create an account.",
            foreground="gray",
            wraplength=350,
        )
        self.status.pack(pady=(18, 0))

        self.email_entry.focus_set()

    def _clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def _credentials(self):
        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            messagebox.showwarning(
                "Missing information",
                "Enter your email and password.",
                parent=self.root,
            )
            return None

        if len(password) < 6:
            messagebox.showwarning(
                "Password",
                "Password must contain at least 6 characters.",
                parent=self.root,
            )
            return None

        return email, password

    def login(self):
        values = self._credentials()
        if values is None:
            return

        self.status.configure(text="Signing in...")

        try:
            self.auth.login(*values)

            if not self.auth.is_authenticated():
                raise RuntimeError("Login did not create an active session.")

            self.on_success()

        except Exception as exc:
            self.status.configure(text="Login failed.")
            messagebox.showerror(
                "Login failed",
                str(exc),
                parent=self.root,
            )

    def sign_up(self):
        values = self._credentials()
        if values is None:
            return

        self.status.configure(text="Creating account...")

        try:
            response = self.auth.sign_up(*values)
            user = getattr(response, "user", None)
            session = getattr(response, "session", None)

            if session is not None and self.auth.is_authenticated():
                self.on_success()

            elif user is not None:
                self.status.configure(
                    text="Account created. Confirm your email if required, then log in."
                )
                messagebox.showinfo(
                    "Account created",
                    "Your account was created.  ",
                             
                    parent=self.root,
                )

            else:
                self.status.configure(
                    text="Sign-up request accepted. Try logging in."
                )
                messagebox.showinfo(
                    "Account",
                    "Supabase accepted the sign-up request. Try logging in.",
                    parent=self.root,
                )

        except Exception as exc:
            self.status.configure(text="Sign-up failed.")
            messagebox.showerror(
                "Sign up failed",
                str(exc),
                parent=self.root,
            )


class XREWindow:
    """Main repository downloader screen."""

    def __init__(self, root, auth):
        self.root = root
        self.auth = auth

        self.root.title("XRE - GitHub Repository Downloader")
        self.root.geometry("700x540")
        self.root.minsize(580, 460)
        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        self.messages = queue.Queue()
        self.download_running = False

        downloads_folder = Path.home() / "Downloads"
        if not downloads_folder.is_dir():
            downloads_folder = Path.home()

        self.location = tk.StringVar(value=str(downloads_folder))

        self._build_interface()
        self.root.after(100, self.process_messages)

    def _build_interface(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="XRE",
            font=("Segoe UI", 24, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            main,
            text="Download GitHub repositories and save them to your account.",
        ).pack(anchor="w", pady=(0, 20))

        ttk.Label(main, text="GitHub Repository URL").pack(anchor="w")
        self.url_entry = ttk.Entry(main)
        self.url_entry.pack(fill="x", pady=(5, 14))

        ttk.Label(main, text="Download folder").pack(anchor="w")

        folder_row = ttk.Frame(main)
        folder_row.pack(fill="x", pady=(5, 14))

        self.folder_entry = ttk.Entry(
            folder_row,
            textvariable=self.location,
        )
        self.folder_entry.pack(side="left", fill="x", expand=True)

        ttk.Button(
            folder_row,
            text="Browse",
            command=self.choose_folder,
        ).pack(side="left", padx=(8, 0))

        self.download_button = ttk.Button(
            main,
            text="Download Repository",
            command=self.start_download,
        )
        self.download_button.pack(anchor="w")

        self.progress = ttk.Progressbar(
            main,
            mode="indeterminate",
        )
        self.progress.pack(fill="x", pady=(14, 8))

        self.status = ttk.Label(main, text="Ready.")
        self.status.pack(anchor="w")

        ttk.Label(main, text="Activity Log").pack(
            anchor="w",
            pady=(18, 5),
        )

        self.log = tk.Text(
            main,
            height=12,
            state="disabled",
            wrap="word",
        )
        self.log.pack(fill="both", expand=True)

        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(12, 0))

        ttk.Button(
            bottom,
            text="Logout",
            command=self.logout,
        ).pack(side="right")

    def choose_folder(self):
        folder = filedialog.askdirectory(
            initialdir=self.location.get(),
            parent=self.root,
        )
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
            messagebox.showwarning(
                "Missing URL",
                "Enter a GitHub repository URL.",
                parent=self.root,
            )
            return

        if not location or not Path(location).is_dir():
            messagebox.showwarning(
                "Folder",
                "Choose an existing download folder.",
                parent=self.root,
            )
            return

        try:
            valid, owner, repo = check_github_link(url)
        except Exception as exc:
            messagebox.showerror(
                "URL validation error",
                str(exc),
                parent=self.root,
            )
            return

        if not valid:
            messagebox.showerror(
                "Invalid URL",
                "Enter a valid GitHub repository URL.",
                parent=self.root,
            )
            return

        git_path = shutil.which("git")
        if not git_path:
            messagebox.showerror(
                "Git not found",
                "Install Git for Windows and make sure Git is added to PATH.",
                parent=self.root,
            )
            return

        self.download_running = True
        self.download_button.configure(state="disabled")
        self.progress.start(10)
        self.status.configure(text="Downloading...")
        self.write_log(f"Starting: {owner}/{repo}")

        worker = threading.Thread(
            target=self._download_worker,
            args=(url, owner, repo, git_path, location),
            daemon=True,
        )
        worker.start()

    def _download_worker(self, url, owner, repo, git_path, location):
        try:
            info = get_repository_info(owner, repo)
            if not info:
                raise RuntimeError(
                    "Could not retrieve repository information from GitHub."
                )

            result = download_repository(
                url,
                git_path,
                location=location,
                logger=lambda message: self.messages.put(("log", message)),
                progress_callback=lambda *args: self.messages.put(
                    ("progress", args)
                ),
            )

            if not result:
                raise RuntimeError("Repository download failed.")

            self.messages.put(("saved", (info, url, result)))

        except Exception as exc:
            self.messages.put(("error", str(exc)))

    def process_messages(self):
        if not self.root.winfo_exists():
            return

        try:
            while True:
                kind, payload = self.messages.get_nowait()

                if kind == "log":
                    self.write_log(payload)

                elif kind == "progress":
                    # Progress details are currently not displayed.
                    pass

                elif kind == "saved":
                    info, url, destination = payload
                    name = info.get("name") or url.rstrip("/").split("/")[-1]
                    stars = info.get("stars", 0)
                    forks = info.get("forks", 0)

                    try:
                        save_repository(
                            self.auth.client,
                            name,
                            url,
                            stars,
                            forks,
                        )

                        self.write_log(f"Saved to Supabase: {name}")
                        self.status.configure(
                            text=f"Download complete: {destination}"
                        )

                        messagebox.showinfo(
                            "Success",
                            "Repository downloaded and saved to Supabase.\n\n"
                            f"{destination}",
                            parent=self.root,
                        )

                    except Exception as exc:
                        self.status.configure(
                            text="Downloaded, but database save failed."
                        )
                        self.write_log(f"Supabase save error: {exc}")

                        messagebox.showwarning(
                            "Database save failed",
                            "The repository was downloaded, but could not "
                            f"be saved to Supabase:\n{exc}",
                            parent=self.root,
                        )

                    self._finish_download()

                elif kind == "error":
                    self.write_log(f"ERROR: {payload}")
                    self.status.configure(text="Operation failed.")

                    messagebox.showerror(
                        "XRE error",
                        payload,
                        parent=self.root,
                    )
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
        if self.download_running:
            messagebox.showwarning(
                "Download in progress",
                "Wait for the current download to finish before logging out.",
                parent=self.root,
            )
            return

        try:
            self.auth.logout()
        except Exception as exc:
            messagebox.showerror(
                "Logout error",
                str(exc),
                parent=self.root,
            )
            return

        show_login_screen(self.root, self.auth)


def show_login_screen(root, auth):
    """Replace the current screen with the login screen."""

    def on_login_success():
        XREWindow(root, auth)

    LoginWindow(root, auth, on_login_success)


def launch_app():
    root = tk.Tk()
    root.title("XRE")
    root.geometry("420x340")

    try:
        auth = XREAuth()
    except Exception as exc:
        messagebox.showerror(
            "Supabase configuration",
            str(exc),
            parent=root,
        )
        root.destroy()
        return

    show_login_screen(root, auth)
    root.mainloop()


if __name__ == "__main__":
    launch_app()
