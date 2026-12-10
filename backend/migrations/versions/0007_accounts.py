"""Account and revocable session storage."""
from alembic import op
import sqlalchemy as sa
revision="0007"
down_revision="0006"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("accounts",sa.Column("id",sa.String(36),primary_key=True),sa.Column("username",sa.String(80),nullable=False,unique=True),sa.Column("password_hash",sa.Text(),nullable=False))
    op.create_table("account_sessions",sa.Column("token_hash",sa.String(64),primary_key=True),sa.Column("account_id",sa.String(36),sa.ForeignKey("accounts.id",ondelete="CASCADE"),nullable=False),sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_account_sessions_account_id","account_sessions",["account_id"])

def downgrade():
    op.drop_table("account_sessions")
    op.drop_table("accounts")
