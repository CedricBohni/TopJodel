# TopJodel - Advanced Databases Project

This is a social media backend project for a database class. It spins up PostgreSQL, MongoDB and Neo4j as docker containers.

![img.png](img.png)

## Prerequisites
> Docker and Docker Compose installed

## Quick start
1. Clone or download the project from Github https://github.com/RicoStaedeli/TopJodel --> Unzip the project if need
2. Start Docker Desktop
3. In the project directory:
   ```bash
   uv sync
   docker compose build 
   docker compose up -d
   ```  
5. Open [00_Initialize.ipynb](00_Initialize.ipynb) --> Run all cells to initialize the databases
6. Open [01_TopJdel.ipynb](01_TopJodel.ipynb) --> Run the cells step by step
7. When done, stop the containers: docker compose down

## Build and run
```bash
  docker compose up -d
```

To stop and remove containers:
```bash
docker compose down
```

## Services

- PostgreSQL - localhost:55432 - db: `socialdb`, user: `app`, password: `app_pw1234`
- MongoDB - localhost:27099 - root user: `app`, password: `app_pw1234`
- Neo4j - Browser http UI at http://localhost:7474 - Bolt at bolt://localhost:7687 - user: `neo4j`, password: `app_pw1234`

## Project Structure
- `docker-compose.yml`: Docker Compose configuration file
- `MongoDB/`: Directory containing MongoDB specific connection handler and query repository
- `SQL/`: Directory containing PostgreSQL specific connection handler and query repository
- `NeoDB/`: Directory containing Neo4j specific connection handler and query repository
- `src/`: Directory containing TopJodel backend application code to combine the three databases
- `00_Initialize.ipynb`: Jupyter notebook to initialize the databases with sample data
- `01_TopJodel.ipynb`: Jupyter notebook containing the main project logic
