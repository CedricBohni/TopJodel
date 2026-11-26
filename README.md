# TopJodel: A Polyglot-Persistence Social Media Backend

![Python](https://img.shields.io/badge/python-3.12-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-7-47A248?logo=mongodb&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-5-4581C3?logo=neo4j&logoColor=white)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

TopJodel is the backend of a small Jodel-style social network. Users register, write posts, like posts,
follow each other and get a news feed and friend suggestions. Each kind of data is stored in the database
that suits it best:

| Data | Database | Why |
|---|---|---|
| Accounts, profiles, session tokens | **PostgreSQL** | Relational data with constraints, unique emails and usernames, cascading deletes |
| Posts and likes | **MongoDB** | Flexible documents with topic arrays, text search and a high write volume of likes |
| Who follows whom | **Neo4j** | Graph traversals such as followers, following and friends of friends |

A single Python facade, [`TopJodelBackend`](src/topjodel_backend.py), hides the three databases and keeps
them consistent. For example, registering a user creates a row in PostgreSQL and a node in Neo4j, and
deleting a user removes their follows, likes and posts from all three stores.

Built as a team project for an **Advanced Databases** university course by *Cedric Bohni* and *Rico Staedeli*.

<img src="img.png" alt="Mock-up of the TopJodel app: a search bar, a column of followed users and a feed of post cards with like buttons" width="240">

**Highlights**

- **Three databases, one API.** Registration, profile changes and account deletion stay in sync across
  PostgreSQL, MongoDB and Neo4j.
- **Token-based authentication.** Passwords are hashed with bcrypt. Logging in issues a random
  128-character token that expires after 24 hours and is checked before every write.
- **Document modelling in MongoDB.** JSON Schema validation on posts, indexes for feeds and topics, and a
  unique `(post_id, user_id)` index so that a user can like a post only once. The like counter on each
  post is updated together with the like.
- **Graph queries in Neo4j.** Follower and following lists, follow statistics, and friend-of-friend
  recommendations in a single Cypher query.
- **Sample data included.** The setup notebook creates 80 users, 1,000 posts, randomly distributed likes
  and a random follow graph.

## Architecture

```mermaid
flowchart LR
    NB["Jupyter notebooks"] --> BE["TopJodelBackend<br/>(src/topjodel_backend.py)"]
    BE --> SQL["SQL/<br/>users, profiles, tokens"]
    BE --> MG["MongoDB/<br/>posts, likes"]
    BE --> NEO["NeoDB/<br/>follow graph"]
    SQL --> PG[("PostgreSQL 16<br/>:55433")]
    MG --> MO[("MongoDB 7<br/>:27099")]
    NEO --> N4[("Neo4j 5<br/>:7687 / :7474")]
```

Some operations combine several databases. The news feed, for example, reads the users you follow
from Neo4j and then loads their latest posts from MongoDB.

**Data model**

- **PostgreSQL:** `users` (email, bcrypt hash), `profile` (username, first and last name) and `api_tokens`
  (token, expiry). Profiles and tokens are deleted together with their user.
- **MongoDB** (`appdb`): `posts` (`user_id`, title, text, topics, like counter, timestamps) and
  `post_likes` (`post_id`, `user_id`).
- **Neo4j:** `(:User {userId, username})-[:FOLLOWS {since}]->(:User)`, with a uniqueness constraint
  on `userId`.

## Quick start

You only need **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** and
**[uv](https://docs.astral.sh/uv/)**. The databases run in containers, so you don't have to install
PostgreSQL, MongoDB or Neo4j, and uv downloads Python 3.12 if it is missing.

```bash
git clone https://github.com/CedricBohni/TopJodel.git
cd TopJodel
cp .env.example .env      # database credentials for local development
uv sync                   # install Python dependencies into .venv
docker compose up -d      # start PostgreSQL, MongoDB and Neo4j
```

Then open the notebooks, either in VS Code with the `.venv` kernel or in the browser with
`uv run jupyter notebook`:

1. **[`00_Initialize.ipynb`](00_Initialize.ipynb)**: run all cells **once**. It creates the tables and
   indexes and loads the sample data.
2. **[`01_TopJodel.ipynb`](01_TopJodel.ipynb)**: run the cells one at a time to try every feature.

When you are done:

```bash
docker compose down       # stop the containers, keep the data
docker compose down -v    # stop the containers and delete all data
```

**Troubleshooting:** if `uv sync` fails with `invalid peer certificate: UnknownIssuer`, which is common
behind antivirus software or corporate proxies, run `uv sync --system-certs` instead.

## Services

All credentials come from `.env` and are for local development only.

| Service | Address | Credentials |
|---|---|---|
| PostgreSQL | `localhost:55433`, database `socialdb` | `app` / `app_pw1234` |
| MongoDB | `localhost:27099`, database `appdb` | `app` / `app_pw1234` |
| Neo4j Browser | <http://localhost:7474> | `neo4j` / `app_pw1234` |
| Neo4j Bolt | `bolt://localhost:7687` | `neo4j` / `app_pw1234` |

## Features

The demo notebook [`01_TopJodel.ipynb`](01_TopJodel.ipynb) walks through these operations:

| Area | Operations | Databases |
|---|---|---|
| Accounts | Register, log in and out, change email or password, delete account | PostgreSQL, Neo4j, MongoDB |
| Profiles | View and edit your profile, search profiles by username or name (exact or partial, `AND`/`OR`) | PostgreSQL, Neo4j |
| Posts | Create, edit, delete, view by ID, list all, search by title, content or topics, sort | MongoDB |
| Likes | Like, unlike, list the posts a user has liked | MongoDB |
| Social graph | Follow, unfollow, followers, following, follow statistics | Neo4j, PostgreSQL |
| Recommendations | Friends of friends you don't follow yet, a news feed of followed users' posts | Neo4j, MongoDB |

A short example:

```python
from src.topjodel_backend import TopJodelBackend

topjodel = TopJodelBackend()
topjodel.register(username="jane", email="jane@example.ch", password="Secret123",
                  first_name="Jane", last_name="Doe")
topjodel.login("jane@example.ch", "Secret123")

post_id = topjodel.create_post("Hello", "My first post!", ["intro"])
topjodel.follow_user(name_to_follow="Sabrina", last_name_to_follow="Silva")
topjodel.retrieve_latest_posts_of_followed_users(limit=10)
topjodel.retrieve_following_recommendation()
```

Sample users are named `user001@example.ch` to `user080@example.ch`, and all use the password `Test1234`.

## Repository layout

```text
├── 00_Initialize.ipynb      # create schemas and load sample data (run once)
├── 01_TopJodel.ipynb        # feature walkthrough
├── src/
│   ├── topjodel_backend.py  # TopJodelBackend: facade over all three databases
│   └── custom_enum.py       # search modes, post fields, sort directions
├── SQL/
│   ├── connection.py        # psycopg2 connection from .env
│   ├── initialize.py        # CREATE TABLE statements
│   └── types/               # users, profiles and tokens (bcrypt, sessions)
├── MongoDB/
│   ├── connection.py        # pymongo client from .env
│   ├── mongo_repo.py        # posts and likes repository, indexes, schema validation
│   ├── initialize.py        # loads posts and generates likes
│   └── import/init_posts.json   # 1,000 sample posts
├── NeoDB/
│   ├── connection.py        # Neo4j driver from .env
│   └── neo4j_repo.py        # follow graph queries in Cypher
├── docker-compose.yml       # PostgreSQL 16, MongoDB 7, Neo4j 5 (with APOC)
├── .env.example             # template for .env
└── pyproject.toml / uv.lock # Python dependencies
```

## Limitations

This is a course project that demonstrates polyglot persistence. It is not a production service.

- **No HTTP API.** The backend is a Python class that you call from the notebooks.
- **No distributed transactions.** Operations that touch several databases run one after the other, so a
  failure halfway through can leave the stores out of sync.
- **Single session per backend object.** The logged-in user and token are stored on the `TopJodelBackend`
  instance.
- **Development credentials.** The passwords in `.env.example` are for local use only.

## Authors

**Cedric Bohni** and **Rico Staedeli**, team project for an Advanced Databases course.
