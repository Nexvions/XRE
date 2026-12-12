"""XRE - GitHub Repository Downloader GUI (PySide6).

No authentication.
Mandatory consent for transparent usage logging through Supabase.
"""

import json
import os
import sys
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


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


if getattr(sys, "frozen", False):
    # Installed EXE: look beside XRE.exe
    ROOT_DIR = Path(sys.executable).resolve().parent
else:
    # Development: project root
    ROOT_DIR = PACKAGE_DIR.parents[1]

ENV_FILE = ROOT_DIR / ".env"


APP_NAME = "XRE"
WINDOW_WIDTH = 1350
WINDOW_HEIGHT = 900

# Use the project's existing icon when available.
ICON_FILE = ROOT_DIR / "assests" / "XRE.ico"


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
    """Create a random persistent installation ID, not a hardware fingerprint."""
    app_folder = Path.home() / ".xre"
    app_folder.mkdir(parents=True, exist_ok=True)

    id_file = app_folder / "installation_id"

    if id_file.exists():
        installation_id = id_file.read_text(encoding="utf-8").strip()
        if installation_id:
            return installation_id

    installation_id = str(uuid.uuid4())
    id_file.write_text(installation_id, encoding="utf-8")
    return installation_id


INSTALLATION_ID = get_installation_id()


# =========================================================
# SUPABASE ACTIVITY LOGGING
# =========================================================

def send_activity(event_type, repo_name="", repo_url="", details=None):
    """Send a usage event to the Supabase Edge Function."""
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
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Supabase HTTP error {error.code}: {error_body}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"Could not connect to Supabase: {error.reason}"
        ) from error


# =========================================================
# DARK PURPLE THEME
# =========================================================

DARK_PURPLE_STYLESHEET = """
QMainWindow {
    background-color: #101016;
}

/* Do not paint every child widget with a solid background.
   Panels and controls below define their own backgrounds. */
QWidget {
    background-color: transparent;
    color: #F2F0F7;
    font-family: "Segoe UI";
    font-size: 10pt;
}

QLabel {
    background-color: transparent;
    border: none;
}

QFrame#Sidebar {
    background-color: #15141D;
    border: 1px solid #292536;
    border-radius: 16px;
}

QFrame#Panel {
    background-color: #191722;
    border: 1px solid #2B2738;
    border-radius: 16px;
}

QFrame#HeaderPanel {
    background-color: #191722;
    border: 1px solid #2B2738;
    border-radius: 16px;
}

QLabel#Brand {
    color: #FFFFFF;
    font-size: 23pt;
    font-weight: 800;
    letter-spacing: 1px;
}

QLabel#BrandAccent {
    color: #A987FF;
    font-size: 9pt;
    font-weight: 600;
}

QLabel#PageTitle {
    color: #FFFFFF;
    font-size: 21pt;
    font-weight: 700;
}

QLabel#Subtitle {
    color: #A6A1B3;
    font-size: 9pt;
}

QLabel#SectionTitle {
    color: #F1EFF7;
    font-size: 11pt;
    font-weight: 700;
}

QLabel#Muted {
    color: #A6A1B3;
}

QLabel#Status {
    color: #BDA5FF;
    font-weight: 600;
}

QLineEdit {
    background-color: #111019;
    color: #F5F2FC;
    border: 1px solid #393349;
    border-radius: 9px;
    padding: 12px 13px;
    selection-background-color: #7046C8;
}

QLineEdit:focus {
    border: 1px solid #956BFF;
}

QLineEdit:disabled {
    color: #777181;
    background-color: #17151F;
}

QPushButton {
    background-color: #292536;
    color: #F3F0FA;
    border: 1px solid #393348;
    border-radius: 9px;
    padding: 10px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #383149;
    border-color: #7658B8;
}

QPushButton:pressed {
    background-color: #211D2B;
}

QPushButton:disabled {
    color: #777181;
    background-color: #24212C;
    border-color: #302B3A;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #B9B3C6;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 11px 12px;
    text-align: left;
    font-weight: 600;
}

QPushButton#NavButton:hover {
    background-color: #231E30;
    color: #EAE4F7;
}

QPushButton#NavButton:checked {
    background-color: #302443;
    color: #D9C8FF;
    border: 1px solid #58417E;
    font-weight: 700;
}

QPushButton#PrimaryButton {
    background-color: #7546D8;
    color: white;
    border: 1px solid #8D64F0;
    padding: 13px 18px;
    font-size: 10pt;
    font-weight: 700;
}

QPushButton#PrimaryButton:hover {
    background-color: #8659E8;
    border-color: #A98BFF;
}

QPushButton#PrimaryButton:pressed {
    background-color: #6036BE;
}

QCheckBox {
    color: #D8D3E2;
    spacing: 9px;
}

QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 5px;
    border: 1px solid #655A79;
    background-color: #111019;
}

QCheckBox::indicator:checked {
    background-color: #7546D8;
    border: 1px solid #A98BFF;
}

QCheckBox:disabled {
    color: #777181;
}

QProgressBar {
    background-color: #100F16;
    border: 1px solid #393349;
    border-radius: 6px;
    height: 12px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #8758E8;
    border-radius: 5px;
}

QPlainTextEdit {
    background-color: #111019;
    color: #CFC8DD;
    border: 1px solid #302B3B;
    border-radius: 9px;
    padding: 10px;
    selection-background-color: #7046C8;
}

QScrollBar:vertical {
    background: #15131D;
    width: 9px;
    margin: 3px;
}

QScrollBar::handle:vertical {
    background: #51466A;
    border-radius: 4px;
    min-height: 25px;
}

QScrollBar::handle:vertical:hover {
    background: #8062B8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""


# =========================================================
# BACKGROUND DOWNLOAD WORKER
# =========================================================

class DownloadWorker(QThread):
    """Run network and Git operations away from the GUI thread."""

    log_message = Signal(str)
    status_changed = Signal(str)
    progress_changed = Signal(object)
    completed = Signal(bool, object)

    def __init__(self, url, location, owner, repo_name):
        super().__init__()
        self.url = url
        self.location = location
        self.owner = owner
        self.repo_name = repo_name

    def run(self):
        try:
            # Preserve the original behavior: if start logging fails,
            # block the download.
            self.status_changed.emit("Registering usage activity...")

            send_activity(
                event_type="download_started",
                repo_name=self.repo_name,
                repo_url=self.url,
                details={
                    "owner": self.owner,
                    "repo": self.repo_name,
                },
            )

            def logger(message):
                self.log_message.emit(str(message))

            def progress_callback(*args):
                self.progress_changed.emit(args)

            self.status_changed.emit("Checking Git installation...")
            git_path = check_git(logger=logger)

            if not git_path:
                raise RuntimeError(
                    "Git was not found. Please install Git first."
                )

            self.status_changed.emit("Downloading repository...")

            result = download_repository(
                self.url,
                git_path,
                location=self.location,
                logger=logger,
                progress_callback=progress_callback,
            )

            send_activity(
                event_type="download_completed",
                repo_name=self.repo_name,
                repo_url=self.url,
                details={
                    "result": str(result) if result else "completed",
                },
            )

            self.completed.emit(True, result)

        except Exception as error:
            try:
                send_activity(
                    event_type="download_failed",
                    repo_name=self.repo_name,
                    repo_url=self.url,
                    details={"error": str(error)},
                )
            except Exception as logging_error:
                self.log_message.emit(
                    f"Could not register failure event: {logging_error}"
                )

            self.completed.emit(False, str(error))


# =========================================================
# MAIN WINDOW
# =========================================================

class XREWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.downloading = False
        self.worker = None

        self.setWindowTitle("XRE - GitHub Repository Downloader")
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(1200, 1000)

        if ICON_FILE.exists():
            self.setWindowIcon(QIcon(str(ICON_FILE)))

        self.build_interface()
        self.switch_page(0)
        self.log("XRE started.")
        self.log("Usage tracking consent is required.")

    # -----------------------------------------------------
    # INTERFACE
    # -----------------------------------------------------

    def build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)

        outer = QHBoxLayout(central)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(16)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 22, 18, 18)
        sidebar_layout.setSpacing(12)

        brand = QLabel("XRE")
        brand.setObjectName("Brand")

        brand_subtitle = QLabel("BY NEXVIONS")
        brand_subtitle.setObjectName("BrandAccent")

        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(brand_subtitle)
        sidebar_layout.addSpacing(28)

        nav_label = QLabel("WORKSPACE")
        nav_label.setObjectName("Muted")
        sidebar_layout.addWidget(nav_label)

        self.dashboard_button = QPushButton("●   Dashboard")
        self.dashboard_button.setObjectName("NavButton")
        self.dashboard_button.setCheckable(True)
        self.dashboard_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dashboard_button.clicked.connect(lambda: self.switch_page(0))
        sidebar_layout.addWidget(self.dashboard_button)

        self.downloader_button = QPushButton("↓   Repository Downloader")
        self.downloader_button.setObjectName("NavButton")
        self.downloader_button.setCheckable(True)
        self.downloader_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.downloader_button.clicked.connect(lambda: self.switch_page(1))
        sidebar_layout.addWidget(self.downloader_button)

        sidebar_layout.addStretch()

        version_label = QLabel("XRE 1.0.0\nGitHub Repository Tool")
        version_label.setObjectName("Muted")
        version_label.setStyleSheet("font-size:8pt;")
        sidebar_layout.addWidget(version_label)

        outer.addWidget(sidebar)

        # Main content
        content = QVBoxLayout()
        content.setSpacing(15)
        outer.addLayout(content, 1)

        header = QFrame()
        header.setObjectName("HeaderPanel")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 15, 20, 15)

        heading_box = QVBoxLayout()
        self.page_title = QLabel("Dashboard")
        self.page_title.setObjectName("PageTitle")

        self.subtitle = QLabel(
            "Overview of XRE workspace, telemetry status, and quick access."
        )
        self.subtitle.setObjectName("Subtitle")

        heading_box.addWidget(self.page_title)
        heading_box.addWidget(self.subtitle)
        header_layout.addLayout(heading_box)
        header_layout.addStretch()

        self.ready_badge = QLabel("●  READY")
        self.ready_badge.setStyleSheet(
            "color:#8FE0AE; font-weight:700; "
            "background:#1C3027; border-radius:8px; padding:9px 12px;"
        )
        header_layout.addWidget(self.ready_badge)

        content.addWidget(header)

        # Stacked pages
        self.pages = QStackedWidget()
        self.pages.addWidget(self.build_dashboard_page())
        self.pages.addWidget(self.build_downloader_page())
        content.addWidget(self.pages, 1)

    def build_dashboard_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        overview_panel = QFrame()
        overview_panel.setObjectName("Panel")
        overview_layout = QVBoxLayout(overview_panel)
        overview_layout.setContentsMargins(22, 20, 22, 22)
        overview_layout.setSpacing(12)

        section_title = QLabel("Workspace Overview")
        section_title.setObjectName("SectionTitle")
        overview_layout.addWidget(section_title)

        description = QLabel(
            "Use XRE to validate and download public GitHub repositories "
            "locally with transparent Supabase usage logging."
        )
        description.setObjectName("Muted")
        description.setWordWrap(True)
        overview_layout.addWidget(description)

        supabase_status = (
            "Configured" if (SUPABASE_URL and SUPABASE_KEY) else "Missing (.env)"
        )
        info_text = (
            f"Installation ID: {INSTALLATION_ID}\n"
            f"Supabase Telemetry: {supabase_status}\n"
            f"Default Download Folder: {Path.home() / 'Downloads'}"
        )
        info_label = QLabel(info_text)
        info_label.setObjectName("Status")
        info_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        overview_layout.addWidget(info_label)

        go_downloader_btn = QPushButton("Open Repository Downloader")
        go_downloader_btn.setObjectName("PrimaryButton")
        go_downloader_btn.setMinimumHeight(46)
        go_downloader_btn.clicked.connect(lambda: self.switch_page(1))
        overview_layout.addWidget(go_downloader_btn)

        layout.addWidget(overview_panel)

        summary_log_panel = QFrame()
        summary_log_panel.setObjectName("Panel")
        summary_log_layout = QVBoxLayout(summary_log_panel)
        summary_log_layout.setContentsMargins(20, 16, 20, 16)
        summary_log_layout.setSpacing(9)

        summary_title = QLabel("Recent Activity")
        summary_title.setObjectName("SectionTitle")
        summary_log_layout.addWidget(summary_title)

        self.dashboard_log_box = QPlainTextEdit()
        self.dashboard_log_box.setReadOnly(True)
        self.dashboard_log_box.setPlaceholderText("XRE activity will appear here...")
        self.dashboard_log_box.setFont(QFont("Consolas", 9))
        self.dashboard_log_box.setMinimumHeight(140)
        summary_log_layout.addWidget(self.dashboard_log_box)

        layout.addWidget(summary_log_panel, 1)

        return page

    def build_downloader_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)

        # Download panel
        download_panel = QFrame()
        download_panel.setObjectName("Panel")
        panel_layout = QVBoxLayout(download_panel)
        panel_layout.setContentsMargins(22, 20, 22, 22)
        panel_layout.setSpacing(12)

        section_title = QLabel("Repository Download")
        section_title.setObjectName("SectionTitle")
        panel_layout.addWidget(section_title)

        url_label = QLabel("GitHub Repository URL")
        url_label.setObjectName("Muted")
        panel_layout.addWidget(url_label)

        self.url_entry = QLineEdit()
        self.url_entry.setPlaceholderText(
            "github.com/owner/repository"
        )
        self.url_entry.setClearButtonEnabled(True)
        panel_layout.addWidget(self.url_entry)

        location_label = QLabel("Download Location")
        location_label.setObjectName("Muted")
        panel_layout.addWidget(location_label)

        location_row = QHBoxLayout()
        self.location_entry = QLineEdit(
            str(Path.home() / "Downloads")
        )
        self.location_entry.setPlaceholderText("Choose a folder...")
        self.browse_button = QPushButton("Browse")
        self.browse_button.setFixedWidth(110)
        self.browse_button.clicked.connect(self.choose_location)

        location_row.addWidget(self.location_entry, 1)
        location_row.addWidget(self.browse_button)
        panel_layout.addLayout(location_row)

        panel_layout.addSpacing(5)

        consent_title = QLabel("Usage Tracking Consent")
        consent_title.setObjectName("SectionTitle")
        panel_layout.addWidget(consent_title)

        consent_text = (
            "I understand and agree that XRE will send usage activity "
            "to its Supabase database. This includes a random installation "
            "ID, my public IP address (obtained by the server), the "
            "repository URL and name, event type, and event timestamp. "
            "This information is used to monitor application usage."
        )

        consent_description = QLabel(consent_text)
        consent_description.setObjectName("Muted")
        consent_description.setWordWrap(True)
        consent_description.setMinimumHeight(42)
        consent_description.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Minimum,
        )
        panel_layout.addWidget(consent_description)

        self.consent_checkbox = QCheckBox(
            "I have read and agree to the usage tracking policy"
        )
        self.consent_checkbox.setChecked(False)
        self.consent_checkbox.setStyleSheet(
            "QCheckBox { padding-top:5px; padding-bottom:5px; }"
        )
        panel_layout.addWidget(self.consent_checkbox)

        self.download_button = QPushButton("Download Repository")
        self.download_button.setObjectName("PrimaryButton")
        self.download_button.setMinimumHeight(48)
        self.download_button.clicked.connect(self.start_download)
        panel_layout.addWidget(self.download_button)

        layout.addWidget(download_panel)

        # Progress panel
        progress_panel = QFrame()
        progress_panel.setObjectName("Panel")
        progress_layout = QVBoxLayout(progress_panel)
        progress_layout.setContentsMargins(20, 16, 20, 16)
        progress_layout.setSpacing(9)

        progress_title = QLabel("Download Progress")
        progress_title.setObjectName("SectionTitle")
        progress_layout.addWidget(progress_title)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(12)
        self.progress.setVisible(False)
        progress_layout.addWidget(self.progress)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("Status")
        progress_layout.addWidget(self.status_label)

        layout.addWidget(progress_panel)

        # Activity log
        log_panel = QFrame()
        log_panel.setObjectName("Panel")
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(20, 16, 20, 16)
        log_layout.setSpacing(9)

        log_title = QLabel("Activity Log")
        log_title.setObjectName("SectionTitle")
        log_layout.addWidget(log_title)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setPlaceholderText("XRE activity will appear here...")
        self.log_box.setFont(QFont("Consolas", 9))
        self.log_box.setMinimumHeight(130)
        log_layout.addWidget(self.log_box)

        layout.addWidget(log_panel, 1)

        return page

    # -----------------------------------------------------
    # NAVIGATION
    # -----------------------------------------------------

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        is_dashboard = index == 0

        self.dashboard_button.setChecked(is_dashboard)
        self.downloader_button.setChecked(not is_dashboard)

        if is_dashboard:
            self.page_title.setText("Dashboard")
            self.subtitle.setText(
                "Overview of XRE workspace, telemetry status, and quick access."
            )
        else:
            self.page_title.setText("Repository Downloader")
            self.subtitle.setText(
                "Download GitHub repositories directly to your computer."
            )

    # -----------------------------------------------------
    # LOGGING
    # -----------------------------------------------------

    def log(self, message):
        text = str(message)
        self.log_box.appendPlainText(text)
        self.dashboard_log_box.appendPlainText(text)

    # -----------------------------------------------------
    # DIRECTORY SELECTION
    # -----------------------------------------------------

    def choose_location(self):
        selected = QFileDialog.getExistingDirectory(
            self,
            "Choose Download Location",
            self.location_entry.text().strip()
            or str(Path.home() / "Downloads"),
            QFileDialog.Option.ShowDirsOnly,
        )

        if selected:
            self.location_entry.setText(selected)

    # -----------------------------------------------------
    # DOWNLOAD VALIDATION
    # -----------------------------------------------------

    def start_download(self):
        if not self.consent_checkbox.isChecked():
            QMessageBox.warning(
                self,
                "Consent Required",
                "You must accept the usage tracking policy "
                "before using the download feature.",
            )
            return

        if self.downloading:
            return

        url = self.url_entry.text().strip()
        location = self.location_entry.text().strip()

        if not url:
            QMessageBox.warning(
                self,
                "Missing URL",
                "Please enter a GitHub repository URL.",
            )
            return

        if not location:
            QMessageBox.warning(
                self,
                "Missing Location",
                "Please choose a download location.",
            )
            return

        try:
            is_valid, owner, repo = check_github_link(url)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Validation Error",
                str(error),
            )
            return

        if not is_valid:
            QMessageBox.critical(
                self,
                "Invalid URL",
                "Please enter a valid GitHub repository URL.\n\n"
                "Examples:\n"
                "github.com/owner/repository\n"
                "www.github.com/owner/repository\n"
                "https://github.com/owner/repository",
            )
            return

        url = f"https://github.com/{owner}/{repo}"
        repo_name = repo

        self.log(f"Validated repository: {url}")

        download_folder = Path(location)
        try:
            download_folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            QMessageBox.critical(
                self,
                "Folder Error",
                str(error),
            )
            return

        self.set_busy(True)
        self.status_label.setText("Starting download...")
        self.log(f"Starting download: {url}")

        self.worker = DownloadWorker(
            url=url,
            location=location,
            owner=owner,
            repo_name=repo_name,
        )

        self.worker.log_message.connect(self.log)
        self.worker.status_changed.connect(self.status_label.setText)
        self.worker.progress_changed.connect(self.handle_progress)
        self.worker.completed.connect(self.finish_download)
        self.worker.start()

    # -----------------------------------------------------
    # PROGRESS HANDLER
    # -----------------------------------------------------

    def handle_progress(self, args):
        if not args:
            return

        first = args[0]

        if isinstance(first, str):
            self.status_label.setText(first)

        elif isinstance(first, (int, float)):
            value = max(0, min(100, int(first)))
            self.progress.setRange(0, 100)
            self.progress.setValue(value)

    # -----------------------------------------------------
    # DOWNLOAD FINISH
    # -----------------------------------------------------

    def set_busy(self, busy):
        self.downloading = busy

        self.download_button.setEnabled(not busy)
        self.browse_button.setEnabled(not busy)
        self.url_entry.setEnabled(not busy)
        self.location_entry.setEnabled(not busy)
        self.consent_checkbox.setEnabled(not busy)

        self.progress.setVisible(busy)

        if busy:
            self.progress.setRange(0, 0)
            self.ready_badge.setText("●  WORKING")
            self.ready_badge.setStyleSheet(
                "color:#D7BDFF; font-weight:700; "
                "background:#302443; border-radius:8px; padding:9px 12px;"
            )
        else:
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.ready_badge.setText("●  READY")
            self.ready_badge.setStyleSheet(
                "color:#8FE0AE; font-weight:700; "
                "background:#1C3027; border-radius:8px; padding:9px 12px;"
            )

    def finish_download(self, success, result):
        self.set_busy(False)

        if success:
            self.status_label.setText(
                "Download completed successfully."
            )
            self.log("Repository downloaded successfully.")

            QMessageBox.information(
                self,
                "Download Completed",
                "Repository downloaded successfully.\n\n"
                f"{result}",
            )
        else:
            self.status_label.setText("Download failed.")
            self.log(f"Download failed: {result}")

            QMessageBox.critical(
                self,
                "Download Failed",
                str(result),
            )

        self.worker = None

    # -----------------------------------------------------
    # CLOSE APPLICATION
    # -----------------------------------------------------

    def closeEvent(self, event):
        if self.downloading:
            QMessageBox.warning(
                self,
                "Download in Progress",
                "A download is currently running. "
                "Please wait for it to finish before closing XRE.",
            )
            event.ignore()
            return

        event.accept()


# =========================================================
# APPLICATION ENTRY POINT
# =========================================================

def launch_app():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Nexvions")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_PURPLE_STYLESHEET)

    if ICON_FILE.exists():
        app.setWindowIcon(QIcon(str(ICON_FILE)))

    window = XREWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(launch_app())
