"""add domain and retrieval_source fields

Revision ID: 0004
Revises: 0003
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # query_logs: add domain and retrieval_source
    ql_cols = [col['name'] for col in inspector.get_columns('query_logs')]
    with op.batch_alter_table('query_logs') as batch_op:
        if 'domain' not in ql_cols:
            batch_op.add_column(sa.Column('domain', sa.String(50), nullable=True))
        if 'retrieval_source' not in ql_cols:
            batch_op.add_column(sa.Column('retrieval_source', sa.String(20), nullable=True))

    # escalation_requests: add legal_domain, referred_at, closed_at
    er_cols = [col['name'] for col in inspector.get_columns('escalation_requests')]
    with op.batch_alter_table('escalation_requests') as batch_op:
        if 'legal_domain' not in er_cols:
            batch_op.add_column(sa.Column('legal_domain', sa.String(50), nullable=True))
        if 'referred_at' not in er_cols:
            batch_op.add_column(sa.Column('referred_at', sa.DateTime(), nullable=True))
        if 'closed_at' not in er_cols:
            batch_op.add_column(sa.Column('closed_at', sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('query_logs') as batch_op:
        batch_op.drop_column('retrieval_source')
        batch_op.drop_column('domain')

    with op.batch_alter_table('escalation_requests') as batch_op:
        batch_op.drop_column('closed_at')
        batch_op.drop_column('referred_at')
        batch_op.drop_column('legal_domain')
