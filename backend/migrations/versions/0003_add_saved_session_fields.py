"""add saved session fields

Revision ID: 0003
Revises: 0002
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_cols = [col['name'] for col in sa.inspect(bind).get_columns('chat_sessions')]
    with op.batch_alter_table('chat_sessions') as batch_op:
        if 'is_saved' not in existing_cols:
            batch_op.add_column(sa.Column('is_saved', sa.Boolean(), nullable=True, server_default='0'))
        if 'title' not in existing_cols:
            batch_op.add_column(sa.Column('title', sa.String(200), nullable=True))
        if 'saved_at' not in existing_cols:
            batch_op.add_column(sa.Column('saved_at', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('chat_sessions') as batch_op:
        batch_op.drop_column('saved_at')
        batch_op.drop_column('title')
        batch_op.drop_column('is_saved')
