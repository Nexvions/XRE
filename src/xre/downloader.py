import re
import shutil
import subprocess
from pathlib import Path

from xre.input.url_validator import check_github_link


def check_git(logger=print):
    git_path = shutil.which("git")

    if git_path is None:
        logger("Git is not installed or could not be found on PATH.")
        return None

    try:
        result = subprocess.run(
            [git_path, "--version"],
            capture_output=True,
            text=True,
        )
    except OSError as error:
        logger(f"Git check failed: {error}")
        return None

    if result.returncode == 0:
        logger("Git detected: " + result.stdout.strip())
        return git_path

    logger("Git check failed.")
    return None


def get_repository_name(url):
    is_valid, _owner, repo = check_github_link(url)
    return repo if is_valid else None


def parse_git_progress(line):
    """Extract Git's reported phase and percentage, when present."""
    match = re.match(r"^\s*([^:]+):\s*(\d{1,3})%", line)
    if not match:
        return None

    phase = match.group(1).strip()
    percent = min(100, int(match.group(2)))
    return phase, percent


def download_repository(
    url,
    git_path,
    location=None,
    logger=print,
    progress_callback=None,
):
    """Clone a repository and return its destination path on success.

    With no location, retain the interactive prompt used by the console entry
    point. Git's own progress is forwarded to the logger and optional callback.
    """
    if location is None:
        location = input("Enter download location: ")

    download_path = Path(location).expanduser()
    download_path.mkdir(parents=True, exist_ok=True)
    repo_name = get_repository_name(url)
    if repo_name is None:
        logger("Invalid GitHub repository URL.")
        return None

    destination = download_path / repo_name
    number = 1
    while destination.exists():
        number += 1
        destination = download_path / f"{repo_name}_{number}"

    command = [
        git_path,
        "clone",
        "--progress",
        "--",
        url,
        str(destination),
    ]

    logger(f"Cloning into: {destination}")
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        if process.stdout is not None:
            for raw_line in process.stdout:
                line = raw_line.rstrip("\r\n")
                if not line:
                    continue
                logger(line)
                progress = parse_git_progress(line)
                if progress and progress_callback is not None:
                    progress_callback(*progress)
        return_code = process.wait()
    except OSError as error:
        logger(f"Could not start Git clone: {error}")
        return None

    if return_code == 0:
        logger("Downloaded successfully!")
        return destination

    logger(f"Download failed (git exited with code {return_code}).")
    return None
