"""Initial recipes service schema

Revision ID: fd51d6a12512
Revises:
Create Date: 2026-12-18
"""

from alembic import op
import sqlalchemy as sa


revision = 'fd51d6a12512'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'recipes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('ingredients', sa.Text(), nullable=False),
        sa.Column(
            'instructions',
            sa.Text(),
            server_default='',
            nullable=False
        ),
        sa.Column(
            'is_public',
            sa.Integer(),
            server_default='1',
            nullable=False
        ),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('prep_time', sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('title')
    )

    op.create_table(
        'recipe_tags',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('recipe_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(
            ['recipe_id'],
            ['recipes.id']
        ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade():
    op.drop_table('recipe_tags')
    op.drop_table('recipes')