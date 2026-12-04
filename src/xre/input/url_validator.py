from urllib.parse import urlparse


def check_github_link(url):
    """Return (is_valid, owner, repo) for a GitHub repository URL."""
    try:
        parsed_url = urlparse(url.strip())
        hostname = parsed_url.hostname
    except (AttributeError, ValueError):
        return False, None, None

    if parsed_url.scheme.lower() != "https" or hostname not in (
        "github.com",
        "www.github.com",
    ):
        return False, None, None

    parts = parsed_url.path.strip("/").split("/")
    if len(parts) != 2:
        return False, None, None

    owner, repo = parts
    if repo.lower().endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo or parsed_url.username or parsed_url.password:
        return False, None, None

    return True, owner, repo
