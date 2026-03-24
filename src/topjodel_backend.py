# SQL

from SQL.initialize import create_tables
from SQL.types.profile import change_profile, retieve_profile_by_user_id, retrieve_profiles
from SQL.types.user import *

# MongoDB
from MongoDB.mongo_repo import MongoPostsRepository
from MongoDB.connection import get_mongo_client

# Neo4j
from NeoDB.neo4j_repo import Neo4jRepository
from NeoDB.connection import get_neo4j_driver
from src.custom_enum import *


class TopJodelBackend():

    def __init__(self):
        client = get_mongo_client()
        self.mongo_repo = MongoPostsRepository(db=client["appdb"])

        driver = get_neo4j_driver()
        self.neo_repo = Neo4jRepository(driver)

        create_tables()

        self.user_id = None
        self.token = None

    def register(self, email: str, password: str, username: str, first_name: str, last_name: str):
        """
        Creates a new user in the SQL database and crate Node for User in neo4j database.
        :param email:
        :param password:
        :param username:
        :param first_name:
        :param last_name:
        :return: user_id
        """
        user_id = register_user(username=username, email=email, password=password, first_name=first_name, last_name=last_name)
        self.neo_repo.create_user_node(user_id=user_id, username=username)
        return user_id

    def login(self, email, password):
        session = login_user(email, password)
        self.user_id = session["user_id"]
        self.token = session["token"]

    def logout(self):
        logout_user(self.token)
        self.user_id = None
        self.token = None

    def change_credentials(self, old_email, old_password, new_email=None, new_password=None):
        return change_credentials(self.user_id, self.token, old_email, old_password, new_email, new_password)

    def change_profile(self, new_profile_data):
        """
        Updates the user's profile and synchronizes the username in Neo4j.

        Args:
            new_profile_data (dict): Profile fields to update.

        Returns:
            bool: True if the profile was updated successfully, False otherwise.
        """

        try:
            check_login(self.user_id, self.token)
        except AuthenticationError:
            return 0, "You are not logged in"

        # Update profile in external system
        success = change_profile(self.token, self.user_id, self.user_id, new_profile_data)
        if not success:
            return False

        # Update username in Neo4j if provided
        username = new_profile_data.get("username")
        if username:
            return self.neo_repo.change_username(self.user_id, username)

        return True

    def delete_user(self, email, password):

        if self.user_id or self.token:
            self.logout()
        self.login(email, password)

        self.neo_repo.unfollow_all(self.user_id)

        self.mongo_repo.remove_all_user_like(self.user_id)

        self.mongo_repo.delete_all_posts(self.user_id)

        if delete_user(self.user_id, self.token, email, password):
            self.user_id = None
            self.token = None


    def retrieve_user(self, user_id):
        return retrieve_user(user_id)

    def retrieve_all_users(self):
        return retrieve_all_users()

    def retieve_profile_by_user_id(self, user_id):
        return retieve_profile_by_user_id(user_id)

    def retrieve_profile_ids(self, operation, query_criteria, exact=True):
        return retrieve_profiles(operation= operation, query_criteria =query_criteria, exact=exact)

    def retrieve_profiles(self, operation, query_criteria, exact=True):
        return retrieve_profiles(operation= operation, query_criteria =query_criteria, exact=exact, id_only=False)



    def create_post(self, title, content, topics):

        try:
            check_login(self.user_id, self.token)
        except AuthenticationError:
            return 0, "You are not logged in"

        post_id = self.mongo_repo.create_post(
            user_id=self.user_id,
            title=title,
            text=content,
            topics=topics
        )

        return post_id

    def edit_post(self, post_id, title=None, content=None, topics=None):
        try:
            check_login(self.user_id, self.token)
        except AuthenticationError:
            return 0, "You are not logged in"

        if not title and not content and not topics:
            return 0, "No changes to requested"

        self.mongo_repo.edit_post(post_id, user_id=self.user_id, title=title, text=content)

        if topics:
            self.mongo_repo.update_topics(post_id, user_id=self.user_id, topics=topics)

        return 1, "Post updated successfully"

    def delete_post(self, post_id):

        check_login(self.user_id, self.token)
        post = self.mongo_repo.get_post_by_id(post_id=post_id)
        post_owner_id = post.user_id
        if post_owner_id == self.user_id:
            self.mongo_repo.delete_post(post_id=post_id)
            return 1, "Post deleted successfully"
        else:
            return 0, "You are not the owner of this post"

    def retrieve_post(self, post_id):
        return self.mongo_repo.get_post_by_id(post_id=post_id)

    def retrieve_all_posts(self, limit=20, skip=0):
        return self.mongo_repo.get_posts(limit, skip, None)


    def retrieve_posts(self,limit=20, skip=0, query=None, search_mode=SearchMode.CONTAINS, search_fields=None, sort=PostFields.CREATED_AT, direction=SortDirection.DESCENDING):

        search_fields = [field.value for field in search_fields] if search_fields else None

        return self.mongo_repo.get_posts(limit, skip, query=query,
                  search_fields=search_fields, search_mode=search_mode.value,
                  sort_field=sort.value, sort_direction=direction.value)


    def retrieve_latest_posts_of_followed_users(self, limit: int = 20, skip: int = 0):

        # Query the neo4j database to get the list of user IDs that the given user follows
        list_users = self.neo_repo.get_following(self.user_id)

        # Get the latest posts from those users
        list_user_ids = [user.get("id") for user in list_users]

        posts = self.mongo_repo.get_posts(limit=limit, skip=skip, user_ids=list_user_ids )

        return posts

    def retrieve_user_posts(self, user_id):
        return self.mongo_repo.get_posts_by_user(user_id=user_id)



    def like_post(self, post_id):
        try:
            check_login(self.user_id, self.token)
        except AuthenticationError:
            return 0, "You are not logged in"

        if self.mongo_repo.add_like(post_id, self.user_id):
            return 1, "Post liked successfully"
        else:
            return 0, "You have already liked this post"

    def unlike_post(self, post_id):
        try:
            check_login(self.user_id, self.token)
        except AuthenticationError:
            return 0, "You are not logged in"

        if self.mongo_repo.remove_like(post_id, self.user_id):
            return 1, "Post unliked successfully"
        else:
            return 0, "You have not liked this post"

    def retrieve_user_likes(self, user_id: int | None = None, limit: int = 20, skip: int = 0):
        if user_id is None:
            user_id = self.user_id
        return self.mongo_repo.get_liked_posts(user_id=user_id, limit=limit, skip=skip)



    def follow_user(self, name_to_follow: str="", last_name_to_follow:str = ""):
        """
        Follows a user by creating a FOLLOWS relationship in the Neo4j database.
        name_to_follow: First name of the user to follow
        last_name_to_follow: Last name of the user to follow
        :param logged_in_user_id:
        :param name_to_follow:
        :param last_name_to_follow:
        :return:
        """
        check_login(self.user_id, self.token)

        query = {"first_name": name_to_follow, "last_name": last_name_to_follow}
        profile_ids = retrieve_profiles("OR", query)

        if len(profile_ids) > 0:
            follow_profile_id = profile_ids[0]
            print(f"Following profile id: {follow_profile_id}")

            self.neo_repo.create_follow_relationship(follower_id=self.user_id, followee_id=follow_profile_id, since=datetime.now().isoformat())

            return 1, f"Successfully followed"
        else:
            print(f"No profile found for name: {name_to_follow} {last_name_to_follow}")
            return 0, f"No profile found for name: {name_to_follow} {last_name_to_follow}"

    def unfollow_user(self, name_to_follow: str="", last_name_to_follow:str = ""):
        """
        Unfollows a user by removing the FOLLOWS relationship in the Neo4j database.
        name_to_follow: First name of the user to unfollow
        last_name_to_follow: Last name of the user to unfollow
        :param follower_id:
        :param name_to_follow:
        :param last_name_to_follow:
        :return:
        """
        check_login(self.user_id, self.token)

        query = {"first_name": name_to_follow, "last_name": last_name_to_follow}
        profile_ids = retrieve_profiles("OR", query)

        if len(profile_ids) > 0:
            followee_id = profile_ids[0]
            print(f"Following profile id: {followee_id}")

            self.neo_repo.unfollow_user(follower_id=self.user_id, followee_id=followee_id)

            return 1, f"Successfully unfollowed"

        else:
            print(f"No profile found for name: {name_to_follow} {last_name_to_follow}")
            return 0, f"Unfollow failed - No profile found for name: {name_to_follow} {last_name_to_follow}"

    def retrieve_follow_stats(self, user_id):
        stats = self.neo_repo.get_follow_stats(user_id=user_id)
        # print(f"User {user_id} has {stats['followers']} followers and follows {stats['following']} users.")
        return stats

    def retrieve_followers(self, user_id):
        followers = self.neo_repo.get_followers(user_id=user_id)

        if not followers:
            print(f"User {user_id} doesn’t have any followers.")
            return None
        else:
            # print(f"Followers of User {user_id}:")
            # for user in followers:
            #     print(f"  • {user['username']} (id={user['id']}) --> since: {user['since']})")
            return followers

    def retrieve_following(self, user_id):
        following = self.neo_repo.get_following(user_id=user_id)

        if not following:
            print(f"User {user_id} doesn’t follow anyone.")
            return None
        else:
            # print(f"User {user_id} follows:")
            # for user in following:
            #     print(f"  • {user['username']} (id={user['id']}) --> since: {user['since']})")
            return following

    def retrieve_following_recommendation(self):
        check_login(self.user_id, self.token)
        following = self.neo_repo.get_following_of_following(user_id=self.user_id)
        follower = self.neo_repo.get_unfollowed_followers(user_id=self.user_id)

        seen = set()
        recommendation = []
        for u in (following or []) + (follower or []):
            uid = u.get("id")
            if uid is None or uid in seen:
                continue
            seen.add(uid)
            recommendation.append(u)

        return recommendation