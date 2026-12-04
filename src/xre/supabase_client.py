
"""Supabase database connection and repository management for XRE."""

from supabase import Client, create_client


# Supabase configuration
SUPABASE_URL = "https://csvzoiyehivgtspdotuv.supabase.co"
SUPABASE_KEY = "sb_publishable_eDWkjW9Njj6PjXdWbTtypQ_AbsalgQ3"


def get_supabase_client() -> Client:
    """Create and return a Supabase client."""

    if not SUPABASE_URL.startswith("https://"):
        raise ValueError("Invalid Supabase Project URL.")

    if not SUPABASE_KEY.startswith("sb_publishable_"):
        raise ValueError("Invalid Supabase Publishable Key.")

    return create_client(SUPABASE_URL, SUPABASE_KEY)


def get_current_user(client: Client):
    """Return the currently authenticated user."""

    response = client.auth.get_user()

    if response.user is None:
        raise ValueError("User is not authenticated.")

    return response.user


def save_repository(
    client: Client,
    repo_name: str,
    repo_url: str,
    stars: int,
    forks: int,
):
    """Save a GitHub repository for the authenticated user."""

    try:
        user = get_current_user(client)

        repository_data = {
            "user_id": str(user.id),
            "repo_name": repo_name,
            "repo_url": repo_url,
            "stars": stars,
            "forks": forks,
        }

        response = (
            client.table("repositories")
            .insert(repository_data)
            .execute()
        )

        print("Repository saved successfully!")
        return response.data

    except Exception as error:
        print("Failed to save repository:", error)
        return None


def get_user_repositories(client: Client):
    """Retrieve repositories belonging to the authenticated user."""

    try:
        user = get_current_user(client)

        response = (
            client.table("repositories")
            .select("*")
            .eq("user_id", str(user.id))
            .execute()
        )

        return response.data

    except Exception as error:
        print("Failed to retrieve repositories:", error)
        return None


def delete_repository(client: Client, repository_id: str):
    """Delete a repository belonging to the authenticated user."""

    try:
        user = get_current_user(client)

        response = (
            client.table("repositories")
            .delete()
            .eq("id", repository_id)
            .eq("user_id", str(user.id))
            .execute()
        )

        print("Repository deleted successfully!")
        return response.data

    except Exception as error:
        print("Failed to delete repository:", error)
        return None


def test_connection():
    """Test access to the repositories table."""

    try:
        client = get_supabase_client()

        client.table("repositories").select("id").limit(1).execute()

        print("Supabase connection successful!")
        print("Repositories table is accessible.")

        return client

    except Exception as error:
        print("Supabase connection failed:", error)
        return None


if __name__ == "__main__":
    test_connection()
