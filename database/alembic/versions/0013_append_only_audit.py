"""Make application audit events append-only for the runtime database role."""
from alembic import op

revision = "0013_append_only_audit"
down_revision = "0012_single_admin"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        CREATE OR REPLACE FUNCTION traceback_reject_audit_mutation()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit records are append-only'
                USING ERRCODE = '42501';
        END;
        $$
    """)
    for table in ("api_audit_logs", "security_events"):
        op.execute(f"""
            DROP TRIGGER IF EXISTS {table}_append_only ON {table};
            CREATE TRIGGER {table}_append_only
            BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION traceback_reject_audit_mutation()
        """)
        op.execute(f"""
            DROP TRIGGER IF EXISTS {table}_no_truncate ON {table};
            CREATE TRIGGER {table}_no_truncate
            BEFORE TRUNCATE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION traceback_reject_audit_mutation()
        """)
    op.execute("""
        DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'traceback_runtime') THEN
                REVOKE UPDATE, DELETE, TRUNCATE ON api_audit_logs, security_events FROM traceback_runtime;
            END IF;
        END $$
    """)


def downgrade():
    for table in ("api_audit_logs", "security_events"):
        op.execute(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
        op.execute(f"DROP TRIGGER IF EXISTS {table}_no_truncate ON {table}")
    op.execute("DROP FUNCTION IF EXISTS traceback_reject_audit_mutation()")
