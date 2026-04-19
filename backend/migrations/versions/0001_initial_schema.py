"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-04-18

Creates all tables:
  - users
  - chat_sessions
  - query_logs
  - escalation_requests
  - audit_logs
"""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing = sa.inspect(bind).get_table_names()

    if 'users' in existing:
        return  # tables already exist, skip — 0002/0003 handle the ALTER TABLE additions

    op.create_table(
        'users',
        sa.Column('user_id',               sa.Integer(),     nullable=False),
        sa.Column('full_name',             sa.String(120),   nullable=False),
        sa.Column('email',                 sa.String(120),   nullable=False),
        sa.Column('password_hash',         sa.String(255),   nullable=False),
        sa.Column('role',                  sa.Enum('admin', 'legal_reviewer', 'registered_user', 'guest'), nullable=True),
        sa.Column('is_active',             sa.Boolean(),     nullable=True),
        sa.Column('failed_login_attempts', sa.Integer(),     nullable=True),
        sa.Column('locked_until',          sa.DateTime(),    nullable=True),
        sa.Column('last_login',            sa.DateTime(),    nullable=True),
        sa.Column('created_at',            sa.DateTime(),    nullable=True),
        sa.PrimaryKeyConstraint('user_id'),
        sa.UniqueConstraint('email')
    )

    op.create_table(
        'chat_sessions',
        sa.Column('session_id',   sa.Integer(),  nullable=False),
        sa.Column('user_id',      sa.Integer(),  nullable=True),
        sa.Column('started_at',   sa.DateTime(), nullable=True),
        sa.Column('ended_at',     sa.DateTime(), nullable=True),
        sa.Column('query_count',  sa.Integer(),  nullable=True),
        sa.Column('is_guest',     sa.Boolean(),  nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('session_id')
    )

    op.create_table(
        'query_logs',
        sa.Column('query_id',          sa.Integer(),    nullable=False),
        sa.Column('session_id',        sa.Integer(),    nullable=False),
        sa.Column('query_text_hashed', sa.String(255),  nullable=True),
        sa.Column('query_text',        sa.Text(),       nullable=True),
        sa.Column('response_summary',  sa.Text(),       nullable=True),
        sa.Column('citations',         sa.Text(),       nullable=True),
        sa.Column('rating',            sa.SmallInteger(), nullable=True),
        sa.Column('timestamp',         sa.DateTime(),   nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.session_id']),
        sa.PrimaryKeyConstraint('query_id')
    )

    op.create_table(
        'escalation_requests',
        sa.Column('request_id',  sa.Integer(),    nullable=False),
        sa.Column('session_id',  sa.Integer(),    nullable=False),
        sa.Column('user_id',     sa.Integer(),    nullable=True),
        sa.Column('legal_topic', sa.String(255),  nullable=True),
        sa.Column('created_at',  sa.DateTime(),   nullable=True),
        sa.Column('status',      sa.Enum('pending', 'referred', 'closed'), nullable=True),
        sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.session_id']),
        sa.ForeignKeyConstraint(['user_id'],    ['users.user_id']),
        sa.PrimaryKeyConstraint('request_id')
    )

    op.create_table(
        'audit_logs',
        sa.Column('log_id',      sa.Integer(),   nullable=False),
        sa.Column('actor_id',    sa.Integer(),   nullable=True),
        sa.Column('action',      sa.String(100), nullable=False),
        sa.Column('entity_type', sa.String(50),  nullable=True),
        sa.Column('entity_id',   sa.String(50),  nullable=True),
        sa.Column('old_value',   sa.Text(),      nullable=True),
        sa.Column('new_value',   sa.Text(),      nullable=True),
        sa.Column('ip_address',  sa.String(45),  nullable=True),
        sa.Column('timestamp',   sa.DateTime(),  nullable=True),
        sa.ForeignKeyConstraint(['actor_id'], ['users.user_id']),
        sa.PrimaryKeyConstraint('log_id')
    )


def downgrade():
    op.drop_table('audit_logs')
    op.drop_table('escalation_requests')
    op.drop_table('query_logs')
    op.drop_table('chat_sessions')
    op.drop_table('users')
