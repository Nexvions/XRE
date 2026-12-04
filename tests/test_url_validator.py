import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "xre"))

from input.url_validator import check_github_link


class GitHubUrlValidatorTests(unittest.TestCase):
    def test_accepts_repository_url_with_git_suffix(self):
        self.assertEqual(
            check_github_link("https://github.com/octocat/hello-world.git"),
            (True, "octocat", "hello-world"),
        )

    def test_accepts_trailing_slash(self):
        self.assertEqual(
            check_github_link("https://github.com/octocat/hello-world/"),
            (True, "octocat", "hello-world"),
        )

    def test_rejects_non_github_and_non_repository_urls(self):
        for url in (
            "http://github.com/octocat/hello-world",
            "https://example.com/octocat/hello-world",
            "https://github.com/octocat",
            "https://github.com/octocat/hello-world/tree/main",
            "not a URL",
        ):
            with self.subTest(url=url):
                self.assertEqual(check_github_link(url), (False, None, None))


if __name__ == "__main__":
    unittest.main()
