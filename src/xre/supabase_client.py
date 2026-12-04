"""Supabase connection for XRE.

Add your Supabase Project URL and Publishable Key below.
Do not use or paste your Supabase Secret Key here.
"""

from supabase import Client, create_client


SUPABASE_URL = "PASTE_YOUR_PROJECT_URL_HERE"
SUPABASE_KEY = "PASTE_YOUR_PUBLISHABLE_KEY_HERE"


def get_supabase_client() -> Client:
    """Create and return the Supabase client."""
    if (
        SUPABASE_URL == "https://csvzoiyehivgtspdotuv.supabase.co/rest/v1/"
        or SUPABASE_KEY == "sb_publishable_eDWkjW9Njj6PjXdWbTtypQ_AbsalgQ3"
    ):
        raise ValueError(
            "Add your Supabase Project URL and Publishable Key "
            "in supabase_client.py first."
        )

    return create_client(SUPABASE_URL, SUPABASE_KEY)


if __name__ == "__main__":
    client = get_supabase_client()
    print("Supabase connection client created successfully.")
