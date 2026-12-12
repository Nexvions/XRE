
"""
XRE Server Monitor
==================
Supabase monitoring with Telegram alerts and remote commands.

Telegram commands:
    /start  - Start bot interaction
    /help   - Show available commands
    /status - Show latest monitored status
    /check  - Run an immediate Supabase health check

Security:
    Commands are accepted only from the configured Telegram Chat ID.
"""

import json
import logging
import threading
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# ============================================================
# 1. CONFIGURATION
# ============================================================

SUPABASE_URL = "https://kzkxtssfcjvdenqhjknh.supabase.co"
SUPABASE_KEY = "sb_publishable_5huTKV8R-_ey2Ftqqmo8Ug_RcyD8cK4"

TELEGRAM_BOT_TOKEN = "9254091053:AAF50B1Lp7J7boBzlYV6A4sH1DRhON8w7G8"
TELEGRAM_CHAT_ID = "8639577145"

CHECK_INTERVAL = 60
REQUEST_TIMEOUT = 15
FAILURES_BEFORE_DOWN = 2
TELEGRAM_POLL_TIMEOUT = 20


# ============================================================
# 2. LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | XRE MONITOR | %(levelname)s | %(message)s"
)

logger = logging.getLogger("XRE_Server_Monitor")


# ============================================================
# 3. SUPABASE HEALTH CHECK
# ============================================================

def check_supabase():
    """Check Supabase Auth health using the Publishable Key."""

    api_key = SUPABASE_KEY.strip()
    base_url = SUPABASE_URL.strip().rstrip("/")

    if not base_url or not api_key:
        return False, "Supabase URL or Publishable Key is missing."

    if not api_key.startswith("sb_publishable_"):
        return False, "Invalid Publishable Key format."

    url = f"{base_url}/auth/v1/health"

    request = Request(
        url,
        headers={
            "apikey": api_key,
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return True, (
                f"Supabase Auth health check successful: "
                f"HTTP {response.status}."
            )

    except HTTPError as error:
        try:
            body = error.read().decode("utf-8", errors="replace")
        except Exception:
            body = "No response details."

        return False, (
            f"Supabase health check failed: HTTP {error.code}. "
            f"Details: {body[:500]}"
        )

    except (URLError, TimeoutError, OSError) as error:
        return False, f"Connection failed: {error}"

    except Exception as error:
        logger.exception("Unexpected health-check error")
        return False, f"Unexpected error: {error}"


# ============================================================
# 4. TELEGRAM MESSAGE SENDER
# ============================================================

def send_telegram(message, chat_id=None):
    """Send a Telegram message."""

    token = TELEGRAM_BOT_TOKEN.strip()
    target_chat = str(
        chat_id if chat_id is not None else TELEGRAM_CHAT_ID
    ).strip()

    if not token or not target_chat:
        logger.warning("Telegram is not configured.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    payload = {
        "chat_id": target_chat,
        "text": message,
    }

    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

        if result.get("ok") is True:
            logger.info("Telegram message sent.")
            return True

        logger.error(
            "Telegram rejected message: %s",
            result.get("description", "Unknown error")
        )
        return False

    except Exception:
        logger.exception("Telegram message failed.")
        return False


# ============================================================
# 5. ALERT MANAGER
# ============================================================

def send_alert(status, details):

    if status == "DOWN":
        message = (
            "🚨 XRE SERVER ALERT\n\n"
            "Status: DOWN ❌\n\n"
            "Supabase is not responding correctly.\n\n"
            f"Details: {details}"
        )

    elif status == "ONLINE":
        message = (
            "✅ XRE SERVER RECOVERED\n\n"
            "Status: ONLINE\n\n"
            "Supabase is responding again.\n\n"
            f"Details: {details}"
        )

    else:
        logger.error("Unknown status: %s", status)
        return False

    return send_telegram(message)


# ============================================================
# 6. MONITOR CLASS
# ============================================================

class SupabaseMonitor:

    def __init__(self, on_status=None, interval=CHECK_INTERVAL):

        self.on_status = on_status
        self.interval = max(5, int(interval))

        self.running = False
        self.thread = None
        self.telegram_thread = None

        self.current_status = "UNKNOWN"
        self.failure_count = 0

        self.last_details = "No health check performed yet."
        self.last_check = "Never"

        self._stop_event = threading.Event()
        self._telegram_stop_event = threading.Event()
        self._lock = threading.Lock()

        self._telegram_offset = 0

    # --------------------------------------------------------
    # GUI CALLBACK
    # --------------------------------------------------------

    def _notify_gui(self, status, details):

        if self.on_status is None:
            return

        try:
            self.on_status(status, details)
        except Exception:
            logger.exception("GUI callback failed.")

    # --------------------------------------------------------
    # START
    # --------------------------------------------------------

    def start(self):

        with self._lock:

            if self.running:
                logger.warning("Monitor is already running.")
                return

            self.running = True
            self._stop_event.clear()
            self._telegram_stop_event.clear()

            self.thread = threading.Thread(
                target=self._monitor_loop,
                daemon=True,
                name="XRE-Supabase-Monitor",
            )

            self.thread.start()

            if TELEGRAM_BOT_TOKEN.strip() and TELEGRAM_CHAT_ID.strip():

                self.telegram_thread = threading.Thread(
                    target=self._telegram_loop,
                    daemon=True,
                    name="XRE-Telegram-Commands",
                )

                self.telegram_thread.start()

                logger.info("Telegram command listener started.")

            else:
                logger.warning(
                    "Telegram command listener disabled: "
                    "missing bot token or chat ID."
                )

        logger.info("Supabase monitor started.")

    # --------------------------------------------------------
    # STOP
    # --------------------------------------------------------

    def stop(self):

        with self._lock:

            self.running = False
            self._stop_event.set()
            self._telegram_stop_event.set()

            monitor_thread = self.thread
            telegram_thread = self.telegram_thread

        if monitor_thread and monitor_thread.is_alive():
            monitor_thread.join(timeout=REQUEST_TIMEOUT + 2)

        if telegram_thread and telegram_thread.is_alive():
            telegram_thread.join(
                timeout=TELEGRAM_POLL_TIMEOUT + 5
            )

        logger.info("Supabase monitor stopped.")

    # --------------------------------------------------------
    # MONITOR LOOP
    # --------------------------------------------------------

    def _monitor_loop(self):

        while not self._stop_event.is_set():

            is_online, details = check_supabase()

            with self._lock:
                self.last_details = details
                self.last_check = datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

            if is_online:

                self.failure_count = 0

                if self.current_status != "ONLINE":

                    previous_status = self.current_status
                    self.current_status = "ONLINE"

                    logger.info("Supabase status: ONLINE")

                    self._notify_gui("ONLINE", details)

                    if previous_status == "DOWN":
                        send_alert("ONLINE", details)

                else:
                    self._notify_gui("ONLINE", details)

            else:

                self.failure_count += 1

                logger.warning(
                    "Supabase check failed (%s/%s): %s",
                    self.failure_count,
                    FAILURES_BEFORE_DOWN,
                    details,
                )

                if self.failure_count >= FAILURES_BEFORE_DOWN:

                    if self.current_status != "DOWN":

                        self.current_status = "DOWN"

                        logger.error("Supabase status: DOWN")

                        self._notify_gui("DOWN", details)

                        send_alert("DOWN", details)

                    else:
                        self._notify_gui("DOWN", details)

            self._stop_event.wait(self.interval)

    # ========================================================
    # 7. TELEGRAM COMMANDS
    # ========================================================

    def _get_status_message(self):

        with self._lock:
            status = self.current_status
            details = self.last_details
            last_check = self.last_check

        if status == "ONLINE":
            icon = "🟢"
        elif status == "DOWN":
            icon = "🔴"
        else:
            icon = "⚪"

        return (
            "🖥 XRE SERVER STATUS\n\n"
            f"Status: {icon} {status}\n\n"
            f"Last Check: {last_check}\n\n"
            f"Details: {details}"
        )

    def _handle_command(self, command, chat_id):

        command = command.split("@")[0].lower()

        if command == "/start":

            send_telegram(
                "🤖 Welcome to XRE Monitor Bot!\n\n"
                "Your Telegram control panel is ready.\n\n"
                "Send /help to see available commands.",
                chat_id,
            )

        elif command == "/help":

            send_telegram(
                "🤖 XRE MONITOR COMMANDS\n\n"
                "/start - Start the bot\n"
                "/help - Show commands\n"
                "/status - Show current status\n"
                "/check - Run an immediate health check",
                chat_id,
            )

        elif command == "/status":

            send_telegram(
                self._get_status_message(),
                chat_id,
            )

        elif command == "/check":

            send_telegram(
                "🔄 Running an immediate Supabase health check...",
                chat_id,
            )

            is_online, details = check_supabase()

            status = "ONLINE 🟢" if is_online else "DOWN 🔴"

            message = (
                "🔍 XRE INSTANT HEALTH CHECK\n\n"
                f"Result: {status}\n\n"
                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                f"Details: {details}\n\n"
                "Note: This is an instant check. "
                "The monitor's normal failure threshold remains unchanged."
            )

            send_telegram(message, chat_id)

        else:

            send_telegram(
                "❓ Unknown command.\n\n"
                "Send /help to see available commands.",
                chat_id,
            )

    # --------------------------------------------------------
    # TELEGRAM POLLING
    # --------------------------------------------------------

    def _telegram_loop(self):

        token = TELEGRAM_BOT_TOKEN.strip()
        authorized_chat = str(TELEGRAM_CHAT_ID).strip()

        while not self._telegram_stop_event.is_set():

            params = urlencode({
                "offset": self._telegram_offset,
                "timeout": TELEGRAM_POLL_TIMEOUT,
                "allowed_updates": json.dumps(["message"]),
            })

            url = (
                f"https://api.telegram.org/bot{token}/getUpdates?"
                f"{params}"
            )

            request = Request(
                url,
                headers={"Accept": "application/json"},
                method="GET",
            )

            try:

                with urlopen(
                    request,
                    timeout=TELEGRAM_POLL_TIMEOUT + 5
                ) as response:

                    result = json.loads(
                        response.read().decode("utf-8")
                    )

                if not result.get("ok"):
                    logger.error(
                        "Telegram polling error: %s",
                        result.get("description", "Unknown error")
                    )
                    self._telegram_stop_event.wait(5)
                    continue

                for update in result.get("result", []):

                    self._telegram_offset = update["update_id"] + 1

                    message = update.get("message", {})
                    chat = message.get("chat", {})

                    received_chat_id = str(chat.get("id", ""))

                    # Only accept commands from the configured chat.
                    if received_chat_id != authorized_chat:
                        logger.warning(
                            "Ignored Telegram message from unauthorized chat."
                        )
                        continue

                    text = message.get("text", "").strip()

                    if not text.startswith("/"):
                        continue

                    command = text.split()[0]

                    logger.info(
                        "Telegram command received: %s",
                        command.split("@")[0]
                    )

                    self._handle_command(
                        command,
                        received_chat_id,
                    )

            except HTTPError as error:

                if error.code == 409:
                    logger.error(
                        "Telegram polling conflict. "
                        "A webhook may already be configured."
                    )
                else:
                    logger.error(
                        "Telegram polling HTTP error: %s",
                        error.code
                    )

                self._telegram_stop_event.wait(5)

            except (URLError, TimeoutError, OSError):
                logger.exception("Telegram connection error.")
                self._telegram_stop_event.wait(5)

            except Exception:
                logger.exception("Unexpected Telegram polling error.")
                self._telegram_stop_event.wait(5)


# ============================================================
# 8. STANDALONE TEST
# ============================================================

if __name__ == "__main__":

    def display_status(status, details):
        print(f"\n[XRE] Status: {status}")
        print(f"[XRE] Details: {details}")

    monitor = SupabaseMonitor(
        on_status=display_status,
        interval=CHECK_INTERVAL,
    )

    try:

        monitor.start()

        print("XRE Server Monitor is running.")
        print("Telegram alerts and commands are enabled.")
        print("Available commands: /start /help /status /check")
        print("Press CTRL+C to stop.")

        while not monitor._stop_event.wait(1):
            pass

    except KeyboardInterrupt:
        print("\nStopping XRE Server Monitor...")

    finally:
        monitor.stop()
