"""cykliczne wydarzenia; kategoria przepisów Sałatki z przepisem startowym

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-23 10:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.constants import load_json
from app.text import normalize_key


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_CATEGORY = "salatki"


def _add_salads() -> None:
    """Na istniejącej bazie dopisuje kategorię Sałatki i jej przepisy z plików JSON.

    Pusta baza (pierwsze uruchomienie) dostanie je z danych startowych (seed.py) —
    wtedy nic tu nie dodajemy, żeby seed nie uznał tabel za już wypełnione.
    """
    conn = op.get_bind()
    if conn.execute(sa.text("SELECT 1 FROM recipe_categories LIMIT 1")).first() is None:
        return
    if conn.execute(sa.text("SELECT 1 FROM recipe_categories WHERE key = :k"), {"k": NEW_CATEGORY}).first():
        return
    category = next(c for c in load_json("recipe_categories.json") if c["key"] == NEW_CATEGORY)
    position = conn.execute(sa.text("SELECT COALESCE(MAX(position), -1) + 1 FROM recipe_categories")).scalar()
    label_key = normalize_key(category["label"])
    # Nazwa zajęta przez kategorię dodaną ręcznie — zostawiamy bazę bez zmian.
    if conn.execute(sa.text("SELECT 1 FROM recipe_categories WHERE label_key = :k"), {"k": label_key}).first():
        return
    conn.execute(
        sa.text(
            "INSERT INTO recipe_categories (key, label, label_key, emoji, position) "
            "VALUES (:key, :label, :label_key, :emoji, :position)"
        ),
        {**{k: category[k] for k in ("key", "label", "emoji")}, "label_key": label_key, "position": position},
    )
    category_id = conn.execute(sa.text("SELECT id FROM recipe_categories WHERE key = :k"), {"k": NEW_CATEGORY}).scalar()
    recipes = sa.table(
        "recipes",
        sa.column("title"),
        sa.column("category_id"),
        sa.column("servings"),
        sa.column("source"),
        sa.column("ingredients", sa.JSON),
        sa.column("steps", sa.JSON),
        sa.column("image_version"),
    )
    rows = [
        {
            "title": r["title"],
            "category_id": category_id,
            "servings": r.get("servings"),
            "source": r.get("source"),
            "ingredients": r.get("ingredients", []),
            "steps": r.get("steps", []),
            "image_version": 0,
        }
        for r in load_json("recipes.json")
        if r["category"] == NEW_CATEGORY
    ]
    if rows:
        op.bulk_insert(recipes, rows)


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('calendar_events', schema=None) as batch_op:
        batch_op.add_column(sa.Column('recurrence', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('repeat_until', sa.Date(), nullable=True))
    _add_salads()


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('calendar_events', schema=None) as batch_op:
        batch_op.drop_column('repeat_until')
        batch_op.drop_column('recurrence')
