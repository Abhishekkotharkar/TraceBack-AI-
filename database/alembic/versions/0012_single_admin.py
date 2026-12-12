"""Reserve one administrator seat. Existing conflicting grants require operator review."""
from alembic import op

revision = "0012_single_admin"
down_revision = "0011_remote_recovery_commands"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_single_administrator ON user_roles (role) WHERE role = 'admin'")


def downgrade():
    op.drop_index("uq_single_administrator", table_name="user_roles")
