from neo4j import Driver


class Neo4jRepository:
    def __init__(self, driver: Driver):
        self.driver = driver

    def run_cypher(self, query, params=None):
        """
        Execute a Cypher query against the Neo4j database.
        :param query:
        :param params:
        :return: results of the query
        """
        with self.driver.session() as session:
            return list(session.run(query, params or {}))


    def create_follow_relationship(self, follower_id: int, followee_id: int, since: str | None = None):
        """
        Creates (or ensures) a FOLLOWS relationship between two users.
        Adds a 'since' timestamp (either the provided value or the current time).

        Args:
            follower_id (int): The ID of the user who follows.
            followee_id (int): The ID of the user being followed.
            since (str | None): Optional ISO-8601 datetime string or None.
                                If None, defaults to the current datetime in Neo4j.

        Returns:
            The created or existing FOLLOWS relationship.
        """
        query = """
        MATCH (a:User {userId: $follower_id})
        MATCH (b:User {userId: $followee_id})
        MERGE (a)-[r:FOLLOWS]->(b)
        ON CREATE SET r.since = 
            CASE 
                WHEN $since IS NULL THEN datetime()
                ELSE datetime($since)
            END
        RETURN r
        """

        params = {
            "follower_id": follower_id,
            "followee_id": followee_id,
            "since": since
        }

        return self.run_cypher(query, params)


    def unfollow_user(self, follower_id: int, followee_id: int):
        """
        Removes a FOLLOWS relationship between two users.

        Args:
            follower_id (int): The ID of the user who follows.
            followee_id (int): The ID of the user being unfollowed.

        Returns:
            The number of relationships deleted.
        """
        query = """
        MATCH (a:User {userId: $follower_id})-[r:FOLLOWS]->(b:User {userId: $followee_id})
        DELETE r
        RETURN count(r) AS deleted_count
        """

        result = self.run_cypher(query, {
            "follower_id": follower_id,
            "followee_id": followee_id
        })

        # Optionally extract the count from the result (depends on your neo_repo wrapper)
        try:
            deleted_count = result[0]["deleted_count"]
        except (KeyError, IndexError, TypeError):
            deleted_count = 0

        return deleted_count

    def get_follow_stats(self, user_id: int):
        """
        Retrieves how many followers a user has, and how many users they follow.

        Args:
            user_id (int): The user's ID.

        Returns:
            dict: {
                "followers": int,   # how many users follow this user
                "following": int    # how many users this user follows
            }
        """
        query = """
        MATCH (u:User {userId: $user_id})
        OPTIONAL MATCH (u)<-[f:FOLLOWS]-(:User)
        WITH u, count(f) AS followers
        OPTIONAL MATCH (u)-[r:FOLLOWS]->(:User)
        RETURN followers, count(r) AS following
        """

        result = self.run_cypher(query, {"user_id": user_id})

        if not result:
            return {"followers": 0, "following": 0}

        row = result[0]
        return {
            "followers": row.get("followers", 0),
            "following": row.get("following", 0)
        }

    def create_user_node(self, user_id: int, username: str):
        """
        Creates a new user node in Neo4j (or updates it if it already exists).

        Args:
            user_id (int): Unique ID of the user.
            username (str): The username of the user.

        Returns:
            dict: The created or matched user node.
        """
        query = """
        MERGE (u:User {userId: $user_id})
        SET u.username = $username
        RETURN u
        """

        result = self.run_cypher(query, {
            "user_id": user_id,
            "username": username
        })

        return result

    def change_username(self, user_id: int, new_username: str) -> bool:
        """
        Changes the username of an existing user.

        Args:
            user_id (int): The ID of the user to update.
            new_username (str): The new username.

        Returns:
            bool: True if the username was updated, False if the user does not exist.
        """
        query = """
        MATCH (u:User {userId: $user_id})
        SET u.username = $new_username
        RETURN u
        """

        result = self.run_cypher(query, {
            "user_id": user_id,
            "new_username": new_username
        })

        return bool(result)

    def get_followers(self, user_id: int):
        """
        Retrieves all followers of a given user.

        Args:
            user_id (int): The ID of the user whose followers to fetch.

        Returns:
            list[dict]: A list of followers with 'id' and 'username'.
        """
        query = """
            MATCH (f:User)-[r:FOLLOWS]->(u:User {userId: $user_id})
            RETURN f.userId AS id, f.username AS name, r.since AS since
            ORDER BY r.since DESC
            """
        result = self.run_cypher(query, {"user_id": user_id})
        return [dict(record) for record in result] if result else []

    def get_following(self, user_id: int):
        """
        Retrieves all users that a given user follows.

        Args:
            user_id (int): The ID of the user whose followees to fetch.

        Returns:
            list[dict]: A list of followees with 'id' and 'username'.
        """
        query = """
            MATCH (u:User {userId: $user_id})-[r:FOLLOWS]->(f:User)
            RETURN f.userId AS id, f.username AS username, r.since AS since
            ORDER BY r.since DESC
            """
        result = self.run_cypher(query, {"user_id": user_id})
        return [dict(record) for record in result] if result else []

    def get_unfollowed_followers(self, user_id: int):
        query = """
            MATCH (f:User)-[r:FOLLOWS]->(u:User {userId: $user_id})
            WHERE NOT (u)-[:FOLLOWS]->(f)
            RETURN f.userId AS id, f.username AS name
            ORDER BY f.userId
            """
        result = self.run_cypher(query, {"user_id": user_id})
        return [dict(record) for record in result] if result else []

    def get_following_of_following(self, user_id: int):
        query = """
                    MATCH (u:User {userId: $user_id})-[r:FOLLOWS]->(f:User)-[s:FOLLOWS]->(g:User)
                    WHERE g.userId <> $user_id AND NOT (u)-[:FOLLOWS]->(g)
                    RETURN DISTINCT g.userId AS id, g.username AS name
                    ORDER BY g.username
                    """
        result = self.run_cypher(query, {"user_id": user_id})
        return [dict(record) for record in result] if result else []

    def unfollow_all(self, user_id: int):
        """
        Removes all FOLLOWS relationships involving the given user:
          1. Outgoing: user -> others (user unfollows everyone)
          2. Incoming: others -> user (everyone stops following this user)

        Args:
            user_id (int): The ID of the user.

        Returns:
            The number of relationships deleted.
        """
        query = """
        MATCH (u:User {userId: $user_id})
        OPTIONAL MATCH (u)-[r:FOLLOWS]->(:User)   // outgoing follows
        OPTIONAL MATCH (:User)-[s:FOLLOWS]->(u)   // incoming follows
        DELETE r, s
        RETURN count(r) + count(s) AS deleted_count
        """

        result = self.run_cypher(query, {
            "user_id": user_id
        })

        # Extract deleted count safely
        try:
            deleted_count = result[0]["deleted_count"]
        except (KeyError, IndexError, TypeError):
            deleted_count = 0

        return deleted_count