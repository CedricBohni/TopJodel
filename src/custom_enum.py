from enum import Enum
from pymongo import DESCENDING, ASCENDING

class PostFields(str, Enum):
    TITLE = "title"
    CONTENT = "text"
    AUTHOR_ID = "user_id"
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    TOPICS = "topics"
    LIKES = "likes"

class SearchMode(str, Enum):
    CONTAINS = "contains"
    Exract = "extract"
    TEXT = "text"

class SortDirection(str, Enum):
    ASCENDING = ASCENDING
    DESCENDING = DESCENDING