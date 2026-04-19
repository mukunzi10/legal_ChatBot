"""add session_role to chat_sessions

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_cols = [col['name'] for col in sa.inspect(bind).get_columns('chat_sessions')]
    if 'session_role' not in existing_cols:
        with op.batch_alter_table('chat_sessions') as batch_op:
            batch_op.add_column(
                sa.Column(
                    'session_role',
                    sa.Enum('citizen', 'law_student', 'professional_lawyer'),
                    nullable=True,
                    server_default='citizen'
                )
            )


def downgrade():
    with op.batch_alter_table('chat_sessions') as batch_op:
        batch_op.drop_column('session_role')
