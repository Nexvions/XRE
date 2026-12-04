
"""Tkinter interface for the XRE GitHub repository downloader."""

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from auth import XREAuth
from supabase_client import save_repository

from downloader import check_git, download_repository
from input.url_validator import check_github_link
from repository.github_client import get_repository_info


class LoginWindow:
    def __init__(self, root, auth, on_success):
        self.root = root
        self.auth = auth
        self.on_success = on_success

        self.window = tk.Toplevel(root)
        self.window.title("XRE - Login")
        self.window.geometry("380x300")
        self.window.resizable(False, False)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.grab_set()

        panel = ttk.Frame(self.window, padding=20)
        panel.pack(fill="both", expand=True)

        ttk.Label(
            panel,
            text="Welcome to XRE",
            font=("Arial", 18, "bold")
        ).pack(pady=10)

        ttk.Label(panel, text="Email").pack(anchor="w")

        self.email_var = tk.StringVar()
        ttk.Entry(
            panel,
            textvariable=self.email_var
        ).pack(fill="x", pady=5)

        ttk.Label(panel, text="Password").pack(anchor="w")

        self.password_var = tk.StringVar()
        ttk.Entry(
            panel,
            textvariable=self.password_var,
            show="*"
        ).pack(fill="x", pady=5)

        self.login_button = ttk.Button(
            panel,
            text="Login",
            command=self.login
        )
        self.login_button.pack(fill="x", pady=(15, 5))

        self.signup_button = ttk.Button(
            panel,
            text="Create Account",
            command=self.sign_up
        )
        self.signup_button.pack(fill="x")

    def login(self):
        email = self.email_var.get().strip()
        password = self.password_var.get()

        if not email or not password:
            messagebox.showwarning(
                "Missing information",
                "Enter your email and password.",
                parent=self.window
            )
            return

        self.login_button.configure(state="disabled")
        self.signup_button.configure(state="disabled")

        try:
            response = self.auth.login(email, password)

            if response and response.user:
                self.window.destroy()
                self.on_success()
            else:
                messagebox.showerror(
                    "Login failed",
                    "Check your email, password and email confirmation.",
                    parent=self.window
                )

        except Exception as error:
            messagebox.showerror(
                "Login error",
                str(error),
                parent=self.window
            )

        finally:
            if self.window.winfo_exists():
                self.login_button.configure(state="normal")
                self.signup_button.configure(state="normal")

    def sign_up(self):
        email = self.email_var.get().strip()
        password = self.password_var.get()

        if not email or not password:
            messagebox.showwarning(
                "Missing information",
                "Enter your email and password.",
                parent=self.window
            )
            return

        if len(password) < 6:
            messagebox.showwarning(
                "Weak password",
                "Password must contain at least 6 characters.",
                parent=self.window
            )
            return

        try:
            response = self.auth.sign_up(email, password)

            if response:
                if response.session:
                    messagebox.showinfo(
                        "Account created",
                        "Your account was created successfully.",
                        parent=self.window
                    )
                    self.window.destroy()
                    self.on_success()
                else:
                    messagebox.showinfo(
                        "Email confirmation",
                        "Account created. Check your email to confirm your account, then log in.",
                        parent=self.window
                    )
            else:
                messagebox.showerror(
                    "Sign up failed",
                    "Could not create your account.",
                    parent=self.window
                )

        except Exception as error:
            messagebox.showerror(
                "Sign up error",
                str(error),
                parent=self.window
            )

    def close(self):
        self.root.destroy()


class XREWindow:

    def __init__(self, root, auth):
        self.root = root
        self.auth = auth

        self.events = queue.Queue()
        self.is_busy = False

        self.root.title("XRE GitHub Downloader")
        self.root.minsize(620, 460)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self._close_window
        )

        panel = ttk.Frame(root, padding=16)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.columnconfigure(1, weight=1)

        ttk.Label(
            panel,
            text="GitHub repository URL"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=(0, 8)
        )

        self.url_var = tk.StringVar()

        self.url_entry = ttk.Entry(
            panel,
            textvariable=self.url_var
        )
        self.url_entry.grid(
            row=0,
            column=1,
            columnspan=2,
            sticky="ew",
            pady=(0, 8)
        )

        ttk.Label(
            panel,
            text="Download folder"
        ).grid(
            row=1,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=(0, 8)
        )

        self.destination_var = tk.StringVar(
            value=str(Path.home() / "Downloads")
        )

        self.destination_entry = ttk.Entry(
            panel,
            textvariable=self.destination_var
        )
        self.destination_entry.grid(
            row=1,
            column=1,
            sticky="ew",
            pady=(0, 8)
        )

        self.browse_button = ttk.Button(
            panel,
            text="Browse...",
            command=self._browse_for_folder
        )
        self.browse_button.grid(
            row=1,
            column=2,
            padx=(8, 0),
            pady=(0, 8)
        )

        self.download_button = ttk.Button(
            panel,
            text="Download",
            command=self._start_download
        )
        self.download_button.grid(
            row=2,
            column=1,
            sticky="w",
            pady=(4, 12)
        )

        self.logout_button = ttk.Button(
            panel,
            text="Logout",
            command=self._logout
        )
        self.logout_button.grid(
            row=2,
            column=2,
            sticky="e",
            pady=(4, 12)
        )

        self.progress = ttk.Progressbar(
            panel,
            mode="indeterminate",
            maximum=100,
            length=300
        )
        self.progress.grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="ew"
        )

        self.status_var = tk.StringVar(value="Ready.")

        ttk.Label(
            panel,
            textvariable=self.status_var
        ).grid(
            row=4,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(4, 12)
        )

        log_panel = ttk.Frame(
            root,
            padding=(16, 0, 16, 16)
        )
        log_panel.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        log_panel.columnconfigure(0, weight=1)
        log_panel.rowconfigure(1, weight=1)

        ttk.Label(
            log_panel,
            text="Status and log"
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 6)
        )

        self.log_text = tk.Text(
            log_panel,
            height=12,
            wrap="word",
            state="disabled"
        )
        self.log_text.grid(
            row=1,
            column=0,
            sticky="nsew"
        )

        scrollbar = ttk.Scrollbar(
            log_panel,
            orient="vertical",
            command=self.log_text.yview
        )
        scrollbar.grid(
            row=1,
            column=1,
            sticky="ns"
        )

        self.log_text.configure(
            yscrollcommand=scrollbar.set
        )

        self._append_log(
            "XRE is ready. Enter a GitHub repository URL to begin."
        )

        self.root.after(
            100,
            self._process_events
        )

    def _browse_for_folder(self):
        selected = filedialog.askdirectory(
            title="Choose a download folder",
            initialdir=(
                self.destination_var.get()
                or str(Path.home())
            )
        )

        if selected:
            self.destination_var.set(selected)

    def _start_download(self):

        if self.is_busy:
            return

        url = self.url_var.get().strip()

        is_valid, owner, repo = check_github_link(url)

        if not is_valid:
            self._append_log("Invalid GitHub URL.")
            self.status_var.set("Invalid repository URL.")

            messagebox.showerror(
                "Invalid URL",
                "Please enter a valid GitHub repository URL.",
                parent=self.root
            )
            return

        location = self.destination_var.get().strip()

        if not location:
            messagebox.showwarning(
                "Missing folder",
                "Choose a download folder.",
                parent=self.root
            )
            return

        self.is_busy = True

        self.download_button.configure(state="disabled")
        self.logout_button.configure(state="disabled")
        self.url_entry.configure(state="disabled")
        self.destination_entry.configure(state="disabled")
        self.browse_button.configure(state="disabled")

        self.progress.configure(mode="indeterminate")
        self.progress.start(12)

        self.status_var.set("Checking repository and Git...")
        self._append_log(
            f"Valid GitHub repository: {owner}/{repo}"
        )

        worker = threading.Thread(
            target=self._download_worker,
            args=(url, owner, repo, location),
            name="xre-download",
            daemon=True
        )

        worker.start()

    def _download_worker(
        self,
        url,
        owner,
        repo,
        location
    ):

        try:
            repository_info = get_repository_info(
                owner,
                repo,
                logger=self._queue_log
            )

            if not repository_info:
                self._queue_log(
                    "Repository information could not be loaded."
                )

                self.events.put((
                    "finished",
                    False,
                    "Could not retrieve repository information."
                ))
                return

            self._queue_log("Repository information:")
            self._queue_log(
                f"Name: {repository_info['name']}"
            )
            self._queue_log(
                f"Stars: {repository_info['stars']}"
            )
            self._queue_log(
                f"Forks: {repository_info['forks']}"
            )

            git_path = check_git(
                logger=self._queue_log
            )

            if git_path is None:
                self.events.put((
                    "finished",
                    False,
                    "Git is not available."
                ))
                return

            self.events.put((
                "status",
                "Cloning repository..."
            ))

            destination = download_repository(
                url,
                git_path,
                location=location,
                logger=self._queue_log,
                progress_callback=self._queue_progress
            )

            if destination is None:
                self.events.put((
                    "finished",
                    False,
                    "Download failed. See the log for details."
                ))
                return

            self._queue_log(
                "Repository downloaded successfully."
            )

            self._queue_log(
                "Saving repository to Supabase..."
            )

            saved = save_repository(
                self.auth.client,
                repository_info["name"],
                url,
                repository_info["stars"],
                repository_info["forks"]
            )

            if saved:
                self._queue_log(
                    "Repository saved successfully!"
                )
            else:
                self._queue_log(
                    "Warning: Download succeeded, but saving to Supabase failed."
                )

            self.events.put((
                "finished",
                True,
                str(destination)
            ))

        except Exception as error:
            self._queue_log(
                f"Unexpected error: {error}"
            )

            self.events.put((
                "finished",
                False,
                "An unexpected error occurred."
            ))

    def _queue_log(self, message):
        self.events.put((
            "log",
            str(message)
        ))

    def _queue_progress(self, phase, percent):
        self.events.put((
            "progress",
            phase,
            percent
        ))

    def _process_events(self):

        try:
            while True:

                event = self.events.get_nowait()
                event_type = event[0]

                if event_type == "log":
                    self._append_log(event[1])

                elif event_type == "status":
                    self.status_var.set(event[1])

                elif event_type == "progress":
                    self.progress.stop()

                    self.progress.configure(
                        mode="determinate",
                        maximum=100
                    )

                    self.progress["value"] = event[2]

                    self.status_var.set(
                        f"Git: {event[1]} — {event[2]}%"
                    )

                elif event_type == "finished":

                    self.progress.stop()

                    self.progress.configure(
                        mode="determinate"
                    )

                    self.progress["value"] = 0

                    self.download_button.configure(
                        state="normal"
                    )

                    self.logout_button.configure(
                        state="normal"
                    )

                    self.url_entry.configure(
                        state="normal"
                    )

                    self.destination_entry.configure(
                        state="normal"
                    )

                    self.browse_button.configure(
                        state="normal"
                    )

                    self.is_busy = False

                    if event[1]:

                        self.status_var.set(
                            f"Download complete: {event[2]}"
                        )

                        self._append_log(
                            f"Download completed: {event[2]}"
                        )

                    else:

                        self.status_var.set(event[2])
                        self._append_log(event[2])

                    self._ask_for_another_download(
                        event[1]
                    )

        except queue.Empty:
            pass

        if self.root.winfo_exists():
            self.root.after(
                100,
                self._process_events
            )

    def _ask_for_another_download(self, success):

        if success:
            answer = messagebox.askyesno(
                "Download Finished",
                "Repository downloaded successfully!\n\n"
                "Do you want to download another repository?",
                parent=self.root
            )

        else:
            answer = messagebox.askyesno(
                "Download Finished",
                "The download did not complete successfully.\n\n"
                "Do you want to try another repository?",
                parent=self.root
            )

        if answer:

            self.url_var.set("")

            self.status_var.set(
                "Ready. Enter a new GitHub repository URL."
            )

            self.url_entry.focus_set()

            self._append_log(
                "Ready for a new repository."
            )

        else:

            self.status_var.set("Ready.")

            self._append_log(
                "Waiting for the next action."
            )

    def _append_log(self, message):

        self.log_text.configure(
            state="normal"
        )

        self.log_text.insert(
            "end",
            message + "\n"
        )

        self.log_text.see("end")

        self.log_text.configure(
            state="disabled"
        )

    def _logout(self):

        if self.is_busy:
            messagebox.showwarning(
                "Download in progress",
                "Wait for the current download to finish.",
                parent=self.root
            )
            return

        try:
            self.auth.logout()

            for widget in self.root.winfo_children():
                widget.destroy()

            self.root.withdraw()

            LoginWindow(
                self.root,
                self.auth,
                self._open_xre
            )

        except Exception as error:
            messagebox.showerror(
                "Logout error",
                str(error),
                parent=self.root
            )

    def _open_xre(self):
        self.root.deiconify()
        XREWindow(self.root, self.auth)

    def _close_window(self):

        if self.is_busy:
            messagebox.showinfo(
                "Download in progress",
                "Wait for the current repository download to finish before closing XRE.",
                parent=self.root
            )
            return

        self.root.destroy()


def main():

    root = tk.Tk()
    root.withdraw()

    try:
        auth = XREAuth()

    except Exception as error:

        messagebox.showerror(
            "Supabase Error",
            str(error),
            parent=root
        )

        root.destroy()
        return

    def open_xre():
        root.deiconify()
        XREWindow(root, auth)

    LoginWindow(
        root,
        auth,
        open_xre
    )

    root.mainloop()


if __name__ == "__main__":
    main()
