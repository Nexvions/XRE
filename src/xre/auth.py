"""Email/password authentication for XRE using Supabase."""

from xre.supabase_client import get_supabase_client


class XREAuth:
    def __init__(self):
        self.client = get_supabase_client()

    def sign_up(self, email: str, password: str):
        return self.client.auth.sign_up({
            "email": email.strip(),
            "password": password,
        })

    def login(self, email: str, password: str):
        return self.client.auth.sign_in_with_password({
            "email": email.strip(),
            "password": password,
        })

    def logout(self):
        return self.client.auth.sign_out()

    def get_current_user(self):
        response = self.client.auth.get_user()
        return response.user

    def is_authenticated(self) -> bool:
        try:
            return self.get_current_user() is not None
        except Exception:
            return False
