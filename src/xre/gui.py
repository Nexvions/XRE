
"""XRE - GitHub Repository Downloader GUI.

No authentication.
Mandatory consent for transparent usage logging through Supabase.
"""

import json
import os
import queue
import sys
import threading
import tkinter as tk

from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# =========================================================
# PYTHON IMPORT PATH
# =========================================================

PACKAGE_DIR = Path(__file__).resolve().parent
SRC_DIR = PACKAGE_DIR.parent

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from xre.downloader import check_git, download_repository
from xre.input.url_validator import check_github_link


# =========================================================
# PATHS AND CONFIGURATION
# =========================================================

ROOT_DIR = PACKAGE_DIR.parents[1]
ENV_FILE = ROOT_DIR / ".env"

APP_NAME = "XRE"
WINDOW_SIZE = "720x610"


# =========================================================
# ENVIRONMENT
# =========================================================

def load_env_file():
    """Load environment variables from the project's .env file."""

    if not ENV_FILE.exists():
        return

    try:
        with open(ENV_FILE, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()

                if not line or line.startswith("#") or "=" not in line:
                    continue

                key, value = line.split("=", 1)

                key = key.strip()
                value = value.strip().strip('"').strip("'")

                if key and key not in os.environ:
                    os.environ[key] = value

    except OSError as error:
        print(f"Could not read .env: {error}")


load_env_file()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")


# =========================================================
# INSTALLATION ID
# =========================================================

def get_installation_id():
    """
    Create a random persistent installation ID.

    This is not a hardware fingerprint.
    """

    import uuid

    app_folder = Path.home() / ".xre"
    app_folder.mkdir(parents=True, exist_ok=True)

    id_file = app_folder / "installation_id"

    if id_file.exists():
        installation_id = id_file.read_text(
            encoding="utf-8"
        ).strip()

        if installation_id:
            return installation_id

    installation_id = str(uuid.uuid4())

    id_file.write_text(
        installation_id,
        encoding="utf-8"
    )

    return installation_id


INSTALLATION_ID = get_installation_id()


# =========================================================
# SUPABASE ACTIVITY LOGGING
# =========================================================

def send_activity(event_type, repo_name="", repo_url="", details=None):
    """
    Send a usage event to the Supabase Edge Function.

    The Edge Function obtains the public IP address
    from the incoming request.
    """

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError(
            "Supabase configuration is missing. "
            "Check SUPABASE_URL and SUPABASE_KEY in .env."
        )

    endpoint = f"{SUPABASE_URL}/functions/v1/log-activity"

    payload = {
        "device_id": INSTALLATION_ID,
        "event_type": event_type,
        "repo_name": repo_name,
        "repo_url": repo_url,
        "details": details or {},
    }

    data = json.dumps(payload).encode("utf-8")

    request = Request(
        endpoint,
        data=data,
        headers={
            "Content-Type": "application/json",
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=15) as response:
            response_data = response.read().decode("utf-8")

            if response.status not in (200, 201, 202):
                raise RuntimeError(
                    f"Supabase returned HTTP {response.status}"
                )

            return response_data

    except HTTPError as error:
        error_body = error.read().decode(
            "utf-8",
            errors="replace"
        )

        raise RuntimeError(
            f"Supabase HTTP error {error.code}: {error_body}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"Could not connect to Supabase: {error.reason}"
        ) from error


# =========================================================
# MAIN WINDOW
# =========================================================

class XREWindow:

    def __init__(self, root):

        self.root = root
        self.root.title("XRE - GitHub Repository Downloader")
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(650, 550)

        self.messages = queue.Queue()
        self.downloading = False

        self.repository_url = tk.StringVar()
        self.download_location = tk.StringVar(
            value=str(Path.home() / "Downloads")
        )

        # Consent must always start unchecked.
        self.analytics_consent = tk.BooleanVar(value=False)

        self.create_interface()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_app
        )

        self.process_messages()

    # =====================================================
    # INTERFACE
    # =====================================================

    def create_interface(self):

        main = ttk.Frame(self.root, padding=22)
        main.pack(fill="both", expand=True)

        # Title
        title = ttk.Label(
            main,
            text="XRE",
            font=("Segoe UI", 25, "bold")
        )
        title.pack(anchor="center", pady=(5, 0))

        subtitle = ttk.Label(
            main,
            text="GitHub Repository Downloader",
            font=("Segoe UI", 10)
        )
        subtitle.pack(anchor="center", pady=(0, 25))

        # Repository URL
        ttk.Label(
            main,
            text="GitHub Repository URL",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        self.url_entry = ttk.Entry(
            main,
            textvariable=self.repository_url,
            font=("Segoe UI", 10)
        )
        self.url_entry.pack(
            fill="x",
            pady=(7, 17),
            ipady=6
        )

        # Download location
        ttk.Label(
            main,
            text="Download Location",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        location_frame = ttk.Frame(main)
        location_frame.pack(fill="x", pady=(7, 17))

        self.location_entry = ttk.Entry(
            location_frame,
            textvariable=self.download_location
        )
        self.location_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=5
        )

        self.browse_button = ttk.Button(
            location_frame,
            text="Browse",
            command=self.choose_location
        )
        self.browse_button.pack(
            side="right",
            padx=(8, 0)
        )

        # Consent section
        ttk.Separator(
            main,
            orient="horizontal"
        ).pack(fill="x", pady=(5, 15))

        ttk.Label(
            main,
            text="Usage Tracking Consent",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        consent_text = (
            "I understand and agree that XRE will send usage activity "
            "to its Supabase database. This includes a random installation "
            "ID, my public IP address (obtained by the server), the "
            "repository URL and name, event type, and event timestamp. "
            "This information is used to monitor application usage."
        )

        self.consent_checkbox = tk.Checkbutton(
            main,
            text=consent_text,
            variable=self.analytics_consent,
            wraplength=640,
            justify="left",
            anchor="w",
            font=("Segoe UI", 9),
            padx=5,
            pady=5
        )

        self.consent_checkbox.pack(
            fill="x",
            anchor="w",
            pady=(5, 12)
        )

        # Download button
        self.download_button = ttk.Button(
            main,
            text="Download Repository",
            command=self.start_download
        )

        self.download_button.pack(
            fill="x",
            pady=(5, 15),
            ipady=7
        )

        # Progress
        ttk.Label(
            main,
            text="Download Progress",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        self.progress = ttk.Progressbar(
            main,
            mode="indeterminate",
            maximum=100
        )

        self.progress.pack(
            fill="x",
            pady=(8, 5)
        )

        self.status_label = ttk.Label(
            main,
            text="Ready",
            foreground="gray"
        )

        self.status_label.pack(
            anchor="w",
            pady=(0, 10)
        )

        # Log
        ttk.Label(
            main,
            text="Activity Log",
            font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        log_frame = ttk.Frame(main)
        log_frame.pack(
            fill="both",
            expand=True,
            pady=(7, 0)
        )

        self.log_box = tk.Text(
            log_frame,
            height=8,
            state="disabled",
            wrap="word",
            font=("Consolas", 9)
        )

        scrollbar = ttk.Scrollbar(
            log_frame,
            command=self.log_box.yview
        )

        self.log_box.configure(
            yscrollcommand=scrollbar.set
        )

        self.log_box.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.log("XRE started.")
        self.log("Usage tracking consent is required.")

    # =====================================================
    # LOGGING
    # =====================================================

    def log(self, message):

        self.log_box.configure(state="normal")

        self.log_box.insert(
            "end",
            f"{message}\n"
        )

        self.log_box.see("end")

        self.log_box.configure(state="disabled")

    # =====================================================
    # DIRECTORY SELECTION
    # =====================================================

    def choose_location(self):

        selected = filedialog.askdirectory(
            title="Choose Download Location"
        )

        if selected:
            self.download_location.set(selected)

    # =====================================================
    # DOWNLOAD VALIDATION
    # =====================================================

    def start_download(self):

        # Mandatory consent check.
        if not self.analytics_consent.get():

            messagebox.showwarning(
                "Consent Required",
                "You must accept the usage tracking policy "
                "before using the download feature."
            )

            return

        if self.downloading:
            return

        url = self.repository_url.get().strip()
        location = self.download_location.get().strip()

        if not url:
            messagebox.showwarning(
                "Missing URL",
                "Please enter a GitHub repository URL."
            )
            return

        if not location:
            messagebox.showwarning(
                "Missing Location",
                "Please choose a download location."
            )
            return

        # Validate GitHub URL.
        try:
            is_valid, owner, repo = check_github_link(url)

        except Exception as error:
            messagebox.showerror(
                "Validation Error",
                str(error)
            )
            return

        if not is_valid:
            messagebox.showerror(
                "Invalid URL",
                "Please enter a valid GitHub repository URL.\n\n"
                "Examples:\n"
                "github.com/owner/repository\n"
                "www.github.com/owner/repository\n"
                "https://github.com/owner/repository"
            )
            return

        # Normalize every accepted URL into one canonical format.
        # This works with URLs with or without HTTPS and with www.
        url = f"https://github.com/{owner}/{repo}"

        repo_name = repo

        self.log(f"Validated repository: {url}")

        # Check that the selected folder exists.
        download_folder = Path(location)

        if not download_folder.exists():
            try:
                download_folder.mkdir(
                    parents=True,
                    exist_ok=True
                )
            except OSError as error:
                messagebox.showerror(
                    "Folder Error",
                    str(error)
                )
                return

        # Log the event before starting the download.
        try:
            self.status_label.config(
                text="Registering usage activity..."
            )

            self.root.update_idletasks()

            send_activity(
                event_type="download_started",
                repo_name=repo_name,
                repo_url=url,
                details={
                    "owner": owner,
                    "repo": repo_name
                }
            )

        except Exception as error:

            self.status_label.config(text="Usage logging failed.")

            messagebox.showerror(
                "Usage Logging Failed",
                "XRE could not register your usage activity.\n\n"
                f"Details: {error}\n\n"
                "The download has been blocked."
            )

            self.log(f"Usage logging failed: {error}")

            return

        self.downloading = True

        self.download_button.config(
            state="disabled"
        )

        self.browse_button.config(
            state="disabled"
        )

        self.url_entry.config(
            state="disabled"
        )

        self.location_entry.config(
            state="disabled"
        )

        self.consent_checkbox.config(
            state="disabled"
        )

        self.progress.start(10)

        self.status_label.config(
            text="Preparing download..."
        )

        self.log(f"Starting download: {url}")

        worker = threading.Thread(
            target=self.download_worker,
            args=(url, location, repo_name),
            daemon=True
        )

        worker.start()

    # =====================================================
    # BACKGROUND DOWNLOAD
    # =====================================================

    def download_worker(self, url, location, repo_name):

        try:

            def logger(message):
                self.messages.put(
                    ("log", str(message))
                )

            def progress_callback(*args):
                self.messages.put(
                    ("progress", args)
                )

            # Check Git installation.
            self.messages.put(
                ("status", "Checking Git installation...")
            )

            git_path = check_git(
                logger=logger
            )

            if not git_path:
                raise RuntimeError(
                    "Git was not found. Please install Git first."
                )

            # Start repository download.
            self.messages.put(
                ("status", "Downloading repository...")
            )

            result = download_repository(
                url,
                git_path,
                location=location,
                logger=logger,
                progress_callback=progress_callback
            )

            # Log completion.
            send_activity(
                event_type="download_completed",
                repo_name=repo_name,
                repo_url=url,
                details={
                    "result": str(result) if result else "completed"
                }
            )

            self.messages.put(
                ("success", result)
            )

        except Exception as error:

            # Attempt to log the failure.
            try:
                send_activity(
                    event_type="download_failed",
                    repo_name=repo_name,
                    repo_url=url,
                    details={
                        "error": str(error)
                    }
                )
            except Exception as logging_error:
                self.messages.put(
                    (
                        "log",
                        f"Could not register failure event: {logging_error}"
                    )
                )

            self.messages.put(
                ("error", str(error))
            )

    # =====================================================
    # MESSAGE PROCESSING
    # =====================================================

    def process_messages(self):

        try:

            while True:

                message_type, data = self.messages.get_nowait()

                if message_type == "log":
                    self.log(data)

                elif message_type == "status":
                    self.status_label.config(
                        text=data
                    )

                elif message_type == "progress":
                    self.handle_progress(data)

                elif message_type == "success":
                    self.finish_download(
                        success=True,
                        result=data
                    )

                elif message_type == "error":
                    self.finish_download(
                        success=False,
                        result=data
                    )

        except queue.Empty:
            pass

        self.root.after(
            100,
            self.process_messages
        )

    # =====================================================
    # PROGRESS HANDLER
    # =====================================================

    def handle_progress(self, args):

        if not args:
            return

        first = args[0]

        if isinstance(first, str):
            self.status_label.config(text=first)

        elif isinstance(first, (int, float)):
            self.progress.stop()
            self.progress.config(mode="determinate")

            value = max(0, min(100, first))
            self.progress["value"] = value

    # =====================================================
    # DOWNLOAD FINISH
    # =====================================================

    def finish_download(self, success, result):

        self.progress.stop()
        self.progress.config(
            mode="indeterminate"
        )
        self.progress["value"] = 0

        self.downloading = False

        self.download_button.config(
            state="normal"
        )

        self.browse_button.config(
            state="normal"
        )

        self.url_entry.config(
            state="normal"
        )

        self.location_entry.config(
            state="normal"
        )

        self.consent_checkbox.config(
            state="normal"
        )

        if success:

            self.status_label.config(
                text="Download completed successfully."
            )

            self.log("Repository downloaded successfully.")

            messagebox.showinfo(
                "Download Completed",
                "Repository downloaded successfully.\n\n"
                f"{result}"
            )

        else:

            self.status_label.config(
                text="Download failed."
            )

            self.log(f"Download failed: {result}")

            messagebox.showerror(
                "Download Failed",
                str(result)
            )

    # =====================================================
    # CLOSE APPLICATION
    # =====================================================

    def close_app(self):

        if self.downloading:

            close = messagebox.askyesno(
                "Download in Progress",
                "A download is currently running.\n"
                "Do you want to close XRE?"
            )

            if not close:
                return

        self.root.destroy()


# =========================================================
# APPLICATION ENTRY POINT
# =========================================================

def launch_app():

    root = tk.Tk()

    XREWindow(root)

    root.mainloop()


if __name__ == "__main__":
    launch_app()
