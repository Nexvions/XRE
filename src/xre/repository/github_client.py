
import requests
import os


def get_repository_info(owner, repo, logger=print):
    token = os.getenv("GITHUB_TOKEN")

    headers = {
        "Accept": "application/vnd.github+json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    api_url = f"https://api.github.com/repos/{owner}/{repo}"

    try:
        response = requests.get(api_url, headers=headers, timeout=15)

        if response.status_code == 200:
            data = response.json()

            repository_info = {
                "name": data["name"],
                "stars": data["stargazers_count"],
                "forks": data["forks_count"]
            }

            return repository_info

        else:
            logger(f"GitHub API error: HTTP {response.status_code}")
            return None

    except requests.exceptions.RequestException as error:
        logger(f"Connection error: {error}")
        return None


def get_repository_contents(owner, repo):
    token = os.getenv("GITHUB_TOKEN")

    headers = {
        "Accept": "application/vnd.github+json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    all_files = []

    def collect_files(path=""):
        api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{path}"

        try:
            response = requests.get(api_url, headers=headers, timeout=15)

            if response.status_code != 200:
                print("GitHub API Error:", response.status_code)
                print(response.text)
                return False

            contents = response.json()

            for item in contents:
                if item["type"] == "dir":
                    if not collect_files(item["path"]):
                        return False

                elif item["type"] == "file":
                    all_files.append({
                        "name": item["name"],
                        "type": item["type"],
                        "size": item["size"],
                        "path": item["path"],
                        "download_url": item["download_url"]
                    })

            return True

        except requests.exceptions.RequestException as error:
            print("Connection Error:", error)
            return False

    if collect_files():
        return all_files

    return None
