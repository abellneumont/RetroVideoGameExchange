from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from pydantic import BaseModel
from typing import Optional, List
from databases import Database
import sqlalchemy as sql

database = Database("sqlite:///./database.db");
metadata = sql.MetaData();

users_table = sql.Table(
    "users",
    metadata,
    sql.Column("id", sql.Integer, primary_key=True, autoincrement=True),
    sql.Column("name", sql.String, nullable=False),
    sql.Column("email", sql.String, nullable=False),
    sql.Column("password", sql.String, nullable=False),
    sql.Column("address", sql.String, nullable=False)
);

games_table = sql.Table(
    "games",
    metadata,
    sql.Column("id", sql.Integer, primary_key=True, autoincrement=True),
    sql.Column("user_id", sql.Integer, nullable=False),
    sql.Column("title", sql.String, nullable=False),
    sql.Column("publisher", sql.String, nullable=False),
    sql.Column("release_year", sql.Integer, nullable=False),
    sql.Column("game_system", sql.String, nullable=False),
    sql.Column("condition", sql.String, nullable=False),
    sql.ForeignKeyConstraint(["user_id"], ["users.id"])
);

class User(BaseModel):
    id: Optional[int] = None
    name: str
    email: str
    password: str
    address: str
    games: Optional[List[str]] = None

class Game(BaseModel):
    id: Optional[int] = None
    user_id: int
    title: str
    publisher: str
    release_year: int
    game_system: str
    condition: str
    user: Optional[str] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.connect();
    #await database.execute(metadata.create_all(bind=database._backend));

    yield;

    await database.disconnect();

app = FastAPI(lifespan=lifespan);

@app.get("/games", response_model=List[Game])
async def getGames():
    query = games_table.select();

    return await database.fetch_all(query);

@app.get("/game/{game_id}", response_model=Game)
async def getGame():
    query = games_table.select().where(games_table.c.id == game_id);
    game = await database.fetch_one(query);

    if game is None:
        raise HTTPException(status_code=404, detail="Game not found");
    
    return game;

@app.post("/game", response_model=Game)
async def addGame(game: Game):
    query = games_table.insert().values(
        user_id = game.user_id,
        title = game.title,
        publisher = game.publisher,
        release_year = game.release_year,
        game_system = game.game_system,
        condition = game.condition
    );
    id = await database.execute(query);

    return { **game.dict(), "id": id };

@app.delete("/game/{game_id}", response_model=dict)
async def deleteGame():
    query = users_table.delete().where(games_table.c.id == game_id);

    if await database.execute(query) == 0:
        raise HTTPException(status_code=404, detail="Game not found");

    return { "detail": "Game deleted" };

@app.put("/game/{game_id}", response_model=Game)
async def putGame(game: Game):
    query = games_table.update().where(games_table.c.id == game_id).values(
        user_id = game.user_id,
        title = game.title,
        publisher = game.publisher,
        release_year = game.release_year,
        game_system = game.game_system,
        condition = game.condition
    );

    if await database.execute(query) == 0:
        raise HTTPException(status_code=404, detail="Game not found");

    return { **game.dict(), "id": game_id };

@app.get("/users", response_model=List[User])
async def getUsers():
    query = users_table.select();

    return await database.fetch_all(query);

@app.get("/user/{user_id}", response_model=User)
async def getUser():
    query = users_table.select().where(users_table.c.id == user_id);
    user = await database.fetch_one(query);

    if user is None:
        raise HTTPException(status_code=404, detail="User not found");
    
    return user;

@app.post("/user", response_model=User)
async def addUser(user: User):
    query = users_table.insert().values(
        name = user.name,
        email = user.email,
        password = user.password,
        address = user.address
    );
    id = await database.execute(query);

    return { **game.dict(), "id": id };

@app.put("/user/{game_id}", response_model=User)
async def putUser(user: User):
    query = games_table.select().where(users_table.c.id == user_id);
    current = await database.fetch_one(query);

    if current is None:
        raise HTTPException(status_code=404, detail="User not found");

    query = users_table.update().where(users_table.c.id == user_id).values(
        name = user.name,
        email = current.email, # no email change allowed
        password = user.password,
        address = user.address
    );

    await database.execute(query);

    return { **user.dict(), "id": user_id, "email": current.email };

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000);