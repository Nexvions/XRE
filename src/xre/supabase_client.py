"""Supabase database helpers for XRE."""

import os
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


def get_supabase_client() -> Client:
    if not SUPABASE_URL:
        raise ValueError("SUPABASE_URL is missing. Check your .env file.")
    if not SUPABASE_KEY:
        raise ValueError("SUPABASE_KEY is missing. Check your .env file.")
    if not SUPABASE_URL.startswith("https://"):
        raise ValueError("SUPABASE_URL must start with https://")
    if not SUPABASE_KEY.startswith("sb_publishable_"):
        raise ValueError("Use the Supabase Publishable Key (sb_publishable_...).")
    return create_client(SUPABASE_URL, SUPABASE_KEY)


def get_current_user(client: Client):
    response = client.auth.get_user()
    return response.user


def save_repository(client: Client, repo_name: str, repo_url: str,
                    stars: int = 0, forks: int = 0):
    user = get_current_user(client)
    if user is None:
        raise RuntimeError("You must be logged in before saving a repository.")

    payload = {
        "user_id": user.id,
        "repo_name": repo_name,
        "repo_url": repo_url,
        "stars": int(stars or 0),
        "forks": int(forks or 0),
    }
    return client.table("repositories").insert(payload).execute()


def get_user_repositories(client: Client):
    user = get_current_user(client)
    if user is None:
        raise RuntimeError("You must be logged in.")
    return (
        client.table("repositories")
        .select("*")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )


def delete_repository(client: Client, repository_id: str):
    user = get_current_user(client)
    if user is None:
        raise RuntimeError("You must be logged in.")
    return (
        client.table("repositories")
        .delete()
        .eq("id", repository_id)
        .eq("user_id", user.id)
        .execute()
    )


def test_connection():
    client = get_supabase_client()
    client.table("repositories").select("id").limit(1).execute()
    return True
