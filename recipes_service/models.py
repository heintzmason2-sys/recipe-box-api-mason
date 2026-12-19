from recipes_service.extensions import db


class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String, nullable=False, unique=True)
    ingredients = db.Column(db.Text, nullable=False)
    instructions = db.Column(db.Text, nullable=False, server_default="")
    is_public = db.Column(db.Integer, nullable=False, server_default="1")
    user_id = db.Column(db.Integer, nullable=False)
    prep_time = db.Column(db.Integer, nullable=True)

    tags = db.relationship(
        "RecipeTag",
        back_populates="recipe",
        cascade="all, delete-orphan"
    )


class RecipeTag(db.Model):
    __tablename__ = "recipe_tags"

    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(
        db.Integer,
        db.ForeignKey("recipes.id"),
        nullable=False
    )
    name = db.Column(db.String(50), nullable=False)

    recipe = db.relationship("Recipe", back_populates="tags")