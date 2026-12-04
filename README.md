# XRE GitHub Downloader

XRE checks a GitHub repository URL, displays basic repository information, checks that Git is available, and clones the repository into a folder you choose.

## Requirements

- Python 3.8 or newer
- Git installed and available on `PATH`
- The `requests` Python package
- Tkinter for the graphical interface (included with most Windows and macOS Python installers; some Linux distributions package it separately)

Install the Python dependency from the `XRE` folder:

```bash
python -m pip install -r requirements.txt
```

## Start the graphical interface

From the `XRE` folder, run:

```bash
python src/xre/gui.py
```

Enter an HTTPS GitHub repository URL, choose a download folder, and select **Download**. XRE shows repository details and Git output in the log. The progress bar uses Git's reported clone phase percentages when available; it stays in a busy state when Git has not reported a percentage. The percentages describe the current Git phase, so they can restart when Git moves to another phase.

## Start the console interface

The original interactive console workflow remains available:

```bash
python src/xre/main.py
```

It asks for the repository URL, confirms whether to download, and then asks for the destination folder.

## Run the tests

From the `XRE` folder, run:

```bash
python -m unittest discover -s tests -v
```

## GitHub API token (optional)

Public repositories can be checked without a token. To use a token for GitHub API requests, set `GITHUB_TOKEN` in your environment before starting XRE. Keep tokens outside the project folder and do not commit them.
