
"""GitHub repository URL validation."""

from urllib.parse import urlparse


def check_github_link(url):
    """
    Validate GitHub repository URLs.

    Supported:
    - https://github.com/owner/repo
    - https://www.github.com/owner/repo
    - github.com/owner/repo
    - www.github.com/owner/repo

    Returns:
        (is_valid, owner, repo)
    """

    if not isinstance(url, str):
        return False, None, None

    url = url.strip()

    if not url:
        return False, None, None

    # Add HTTPS when the user omits the scheme.
    if "://" not in url:
        url = "https://" + url

    try:
        parsed = urlparse(url)

        # Only allow GitHub domains.
        hostname = (parsed.hostname or "").lower()

        if hostname not in ("github.com", "www.github.com"):
            return False, None, None

        # Reject credentials and non-standard ports.
        if parsed.username or parsed.password:
            return False, None, None

        if parsed.port not in (None, 443):
            return False, None, None

        # Only accept HTTPS.
        if parsed.scheme.lower() != "https":
            return False, None, None

        # Extract repository path.
        parts = [
            part for part in parsed.path.strip("/").split("/")
            if part
        ]

        if len(parts) != 2:
            return False, None, None

        owner, repo = parts

        # Remove optional .git extension.
        if repo.lower().endswith(".git"):
            repo = repo[:-4]

        if not owner or not repo:
            return False, None, None

        # Reject invalid URL components.
        if any(char in owner + repo for char in "?#"):
            return False, None, None

        # Return the original expected format.
        return True, owner, repo

    except (ValueError, AttributeError):
        return False, None, None
