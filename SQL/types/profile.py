import psycopg2

from SQL.connection import connect_to_sql_database
from SQL.types.token import validate_token
from SQL.utils import clean_input
from datetime import datetime, UTC

class ProfileError(Exception):
    PREFIX = "❌ Profile error: "

    def __init__(self, message):
        super().__init__(self.PREFIX + str(message))

def output_profile(profile):
    return {
        "id": profile[0],
        "username": profile[1],
        "first_name": profile[2],
        "last_name": profile[3],
        "updated_at": profile[4]
    }

def change_profile(token, user_id, id, new_profile_data):

    if len(new_profile_data) == 0:
        print("⚠️ Nothing to update.")
        return False

    user_id = clean_input(user_id)
    token = clean_input(token)

    validate_token(user_id, token)

    try:
        with connect_to_sql_database() as conn:
            with conn.cursor() as cur:
                base_query = "UPDATE profile"
                conditions = []
                values = []

                for key, value in new_profile_data.items():
                    if key == "id" or key == "user_id" or key == "updated_at":
                        continue
                    conditions.append(f"{key} = %s")
                    values.append(clean_input(value))

                conditions.append(f"updated_at = %s")
                values.append(datetime.now(UTC))

                where_clause = " WHERE id = %s"
                values.append(clean_input(id))

                if conditions:
                    set_clause = " SET " + f", ".join(conditions)
                    final_query = base_query + set_clause + where_clause

                cur.execute(final_query, tuple(values))
                conn.commit()
                print(f"✅ Profile successfully changed (id={id})")

        return True
    except psycopg2.Error as e:
        raise ProfileError(f"Database error occurred: {e.pgerror}") from e
    except Exception as e:
        raise ProfileError(f" Failed to change profile: {e}") from e

def retieve_profile_by_user_id(user_id):

    user_id = clean_input(user_id)

    try:
        with connect_to_sql_database() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM profile WHERE id = %s;", (user_id,))

                profile = cur.fetchone()

                if not profile:
                    print(f"⚠️ Profile not found for user_id {user_id}")
                    return None
                return output_profile(profile)
    except psycopg2.Error as e:
        raise ProfileError(f"Database error occurred: {e.pgerror}") from e
    except Exception as e:
        raise ProfileError(f"An unexpected error occurred: {e}") from e

def retrieve_profile_by_username(username):

    username = clean_input(username)

    try:
        with connect_to_sql_database() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM profile WHERE username = %s;", (username,))

                profile = cur.fetchone()

                if not profile:
                    print(f"⚠️ Profile not found for username {username}")
                    return None

                return output_profile(profile)
    except psycopg2.Error as e:
        raise ProfileError(f"Database error occurred: {e.pgerror}") from e
    except Exception as e:
        raise ProfileError(f"An unexpected error occurred: {e}") from e

def retrieve_profiles(operation, query_criteria, exact=True, id_only=True):
    try:
        with connect_to_sql_database() as conn:
            with conn.cursor() as cur:
                if id_only:
                    base_query = "SELECT id FROM profile"
                else:
                    base_query = "SELECT * FROM profile"
                conditions = []
                values = []

                ALLOWED_COLUMNS = {"username", "first_name", "last_name"}

                for key, value in query_criteria.items():
                    if key not in ALLOWED_COLUMNS:
                        raise ProfileError(f"Invalid search field: {key}")
                    if exact:
                        conditions.append(f"{key} = %s")
                        values.append(clean_input(value))
                    else:
                        conditions.append(f"{key} ILIKE %s")
                        values.append(f"%{clean_input(value)}%")

                if conditions:
                    where_clause = " WHERE " + f" {operation} ".join(conditions)
                    final_query = base_query + where_clause
                else:
                    final_query = base_query

                cur.execute(final_query, tuple(values))

                profiles = cur.fetchall()

                if not profiles:
                    print("⚠️ No profiles found matching the criteria")
                    return []
                if id_only:
                    return [row[0] for row in profiles]
                else:
                    return [output_profile(row) for row in profiles]
    except psycopg2.Error as e:
        raise ProfileError(f"Database error occurred: {e.pgerror}") from e
    except Exception as e:
        raise ProfileError(f"An unexpected error occurred: {e}") from e


# currently not used
def retrieve_all_profiles():
    """
    Retrieve all users' IDs and names.

    Name resolution priority:
      1) "first_name last_name" (trimmed), if available
      2) username

    Returns:
        List[Dict[str, Any]]: [{"id": <int>, "name": <str>}, ...]
    """
    try:
        with connect_to_sql_database() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        id,
                        COALESCE(
                            NULLIF(TRIM(COALESCE(first_name, '') || ' ' || COALESCE(last_name, '')), ''),
                            username
                        ) AS name
                    FROM profile
                    ORDER BY id;
                """)
                rows = cur.fetchall()

                profiles = [{"id": row[0], "name": row[1]} for row in rows]
                print(f"✅ Retrieved {len(profiles)} profiles")
                return profiles

    except psycopg2.Error as e:
        raise ProfileError("❌ Failed to fetch profiles: Database error") from e
    except Exception as e:
        print(f"❌ Failed to fetch profiles: {e}")
        raise