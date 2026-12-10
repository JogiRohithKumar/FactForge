from alembic import op
import sqlalchemy as sa
revision="0006"
down_revision="0005"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("evidence_runs",sa.Column("attempts",sa.Integer(),nullable=False,server_default="0"))
    op.add_column("evidence_runs",sa.Column("lease_until",sa.DateTime(timezone=True)))
    op.execute("UPDATE evidence_runs SET status='queued' WHERE status='running'")

def downgrade():
    op.drop_column("evidence_runs","lease_until")
    op.drop_column("evidence_runs","attempts")
