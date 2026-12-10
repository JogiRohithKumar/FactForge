from alembic import op
import sqlalchemy as sa
revision="0004"
down_revision="0003"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("source_documents",sa.Column("source_url",sa.Text()))

def downgrade():
    op.drop_column("source_documents","source_url")
