from .db import get_db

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