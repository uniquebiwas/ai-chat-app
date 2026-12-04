"""initial schema

Revision ID: 001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "001_initial"
down_revision = None

def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table("profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("full_name", sa.String(200)),
        sa.Column("preferred_name", sa.String(100)),
        sa.Column("location", sa.String(200)),
        sa.Column("introduction", sa.Text()),
        sa.Column("professional_title", sa.String(200)),
        sa.Column("organization", sa.String(200)),
        sa.Column("professional_summary", sa.Text()),
        sa.Column("work_experience", sa.Text()),
        sa.Column("skills", sa.Text()),
        sa.Column("education", sa.Text()),
        sa.Column("certifications", sa.Text()),
        sa.Column("communication_preferences", sa.Text()),
        sa.Column("preferred_language", sa.String(50)),
        sa.Column("additional_notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )

def downgrade():
    op.drop_table("profiles")
