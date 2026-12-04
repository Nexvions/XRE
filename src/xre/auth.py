
"""Authentication module for XRE using Supabase."""

from supabase import Client

from supabase_client import get_supabase_client


class XREAuth:
    """Handle user authentication for XRE."""

    def __init__(self):
        self.client: Client = get_supabase_client()

    def sign_up(self, email: str, password: str):
        """Create a new user account."""

        try:
            response = self.client.auth.sign_up({
                "email": email,
                "password": password,
            })

            if response.user is None:
                print("Account creation failed.")
                return None

            print("Account created successfully!")

            if response.session is None:
                print("Check your email to confirm your account.")

            return response

        except Exception as error:
            print(f"Sign up failed: {error}")
            return None

    def login(self, email: str, password: str):
        """Log in an existing user."""

        try:
            response = self.client.auth.sign_in_with_password({
                "email": email,
                "password": password,
            })

            if response.user is None:
                print("Login failed.")
                return None

            print("Login successful!")
            return response

        except Exception as error:
            print(f"Login failed: {error}")
            return None

    def logout(self):
        """Log out the current user."""

        try:
            self.client.auth.sign_out()
            print("Logged out successfully!")
            return True

        except Exception as error:
            print(f"Logout failed: {error}")
            return False

    def get_current_user(self):
        """Get the currently authenticated user."""

        try:
            response = self.client.auth.get_user()
            return response.user

        except Exception:
            return None

    def is_authenticated(self) -> bool:
        """Check whether a user is logged in."""

        return self.get_current_user() is not None


if __name__ == "__main__":
    auth = XREAuth()

    print("XRE Authentication module")
    print("-------------------------")

    choice = input("1. Sign Up\n2. Login\n3. Logout\nChoose: ")

    if choice == "1":
        email = input("Email: ")
        password = input("Password: ")
        auth.sign_up(email, password)

    elif choice == "2":
        email = input("Email: ")
        password = input("Password: ")
        auth.login(email, password)

    elif choice == "3":
        auth.logout()

    else:
        print("Invalid choice.")
