from alembic import op
import sqlalchemy as sa
revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("verification_jobs", sa.Column("input_text", sa.Text(), nullable=False, server_default=""))
    op.add_column("verification_jobs", sa.Column("result_json", sa.Text()))
    op.add_column("verification_jobs", sa.Column("error", sa.Text()))
    op.add_column("verification_jobs", sa.Column("lease_until", sa.DateTime(timezone=True)))

def downgrade():
    for name in ("lease_until", "error", "result_json", "input_text"):
        op.drop_column("verification_jobs", name)
