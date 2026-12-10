from alembic import op
import sqlalchemy as sa
revision="0008"
down_revision="0007"
branch_labels=None
depends_on=None

def upgrade():
    with op.batch_alter_table("investigations") as batch:
        batch.add_column(sa.Column("owner_id",sa.String(36),nullable=True))
        batch.create_foreign_key("fk_investigation_owner","accounts",["owner_id"],["id"])
        batch.create_index("ix_investigations_owner_id",["owner_id"])

def downgrade():
    with op.batch_alter_table("investigations") as batch:
        batch.drop_index("ix_investigations_owner_id")
        batch.drop_constraint("fk_investigation_owner",type_="foreignkey")
        batch.drop_column("owner_id")
