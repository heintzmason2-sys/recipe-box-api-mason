
from app.extensions import db
from .db import get_db
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, nullable=False, unique=True)
    email = db.Column(db.String, nullable=False, unique=True)
    password_hash = db.Column(db.String, nullable=False)
    role = db.Column(db.String, nullable=False, server_default="user")

class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False, unique=True)
    ingredients = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False, server_default="")
    is_public = db.Column(db.Integer, nullable=False, server_default="1")
    owner_id = db.Column(db.Integer)


def list_public_recipes():
    db = get_db()
    rows = db.execute("SELECT * FROM recipes WHERE is_public = 1 ORDER BY id").fetchall()
    return rows

def get_recipe_by_id(recipe_id):
    db = get_db()
    row = db.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    return row

def insert_recipe(title, ingredients, instructions, is_public, owner_id):
    db = get_db()
    cur = db.execute(
        "INSERT INTO recipes (title, ingredients, instructions, is_public, owner_id) "
        "VALUES (?, ?, ?, ?, ?)",
        (title, ingredients, instructions, is_public, owner_id),
    )
    db.commit()
    row = db.execute("SELECT * FROM recipes WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row

def insert_user(username, email, password_hash):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO users (username, email, password_hash) "
        "VALUES (?, ?, ?)",
        (username, email, password_hash)
    )
    db.commit()

    row = db.execute(
        "SELECT * FROM users WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()

    return row

def get_user_by_username(username):
    db = get_db()
    row = db.execute(
        "SELECT id, username, password_hash, role FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    return row

def get_recipes_by_owner(owner_id):
    db = get_db()
    rows = db.execute(
       "SELECT * FROM recipes WHERE owner_id = ? ORDER BY id",
       (owner_id,), 
    ).fetchall()
    return rows

