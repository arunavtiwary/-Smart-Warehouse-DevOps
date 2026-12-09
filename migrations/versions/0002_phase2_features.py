"""Phase 2: organizations, roles, API tokens, product images, PO links, and audit log.

Revision ID: 0002_phase2_features
Revises: 0001_initial
Create Date: 2026-12-09 00:10:00.000000
"""
from datetime import datetime, timezone
from alembic import op
import sqlalchemy as sa

revision = "0002_phase2_features"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "organization",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    conn = op.get_bind()
    now_str = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        sa.text("INSERT INTO organization (id, name, created_at) VALUES (1, :name, :created_at)"),
        {"name": "Default Warehouse", "created_at": now_str},
    )

    with op.batch_alter_table("user") as batch_op:
        batch_op.add_column(sa.Column("role", sa.String(length=20), nullable=False, server_default="staff"))
        batch_op.add_column(sa.Column("email", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("api_token", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("created_at", sa.DateTime(), nullable=True))
        batch_op.create_index("ix_user_organization_id", ["organization_id"])
        batch_op.create_index("ix_user_api_token", ["api_token"], unique=True)
        batch_op.create_foreign_key("fk_user_org", "organization", ["organization_id"], ["id"])

    conn.execute(sa.text("UPDATE user SET organization_id = 1 WHERE organization_id IS NULL"))
    conn.execute(sa.text("UPDATE user SET role = 'admin' WHERE username = 'admin'"))

    with op.batch_alter_table("product") as batch_op:
        batch_op.add_column(sa.Column("image_key", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_product_organization_id", ["organization_id"])
        batch_op.create_foreign_key("fk_product_org", "organization", ["organization_id"], ["id"])

    conn.execute(sa.text("UPDATE product SET organization_id = 1 WHERE organization_id IS NULL"))

    with op.batch_alter_table("supplier") as batch_op:
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_supplier_organization_id", ["organization_id"])
        batch_op.create_foreign_key("fk_supplier_org", "organization", ["organization_id"], ["id"])

    conn.execute(sa.text("UPDATE supplier SET organization_id = 1 WHERE organization_id IS NULL"))

    with op.batch_alter_table("stock_transaction") as batch_op:
        batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_stock_transaction_organization_id", ["organization_id"])
        batch_op.create_foreign_key("fk_tx_user", "user", ["user_id"], ["id"])
        batch_op.create_foreign_key("fk_tx_org", "organization", ["organization_id"], ["id"])

    conn.execute(sa.text("UPDATE stock_transaction SET organization_id = 1 WHERE organization_id IS NULL"))

    with op.batch_alter_table("purchase_order") as batch_op:
        batch_op.add_column(sa.Column("supplier_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("product_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("created_by_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("organization_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_purchase_order_organization_id", ["organization_id"])
        batch_op.create_foreign_key("fk_po_supplier", "supplier", ["supplier_id"], ["id"])
        batch_op.create_foreign_key("fk_po_product", "product", ["product_id"], ["id"])
        batch_op.create_foreign_key("fk_po_user", "user", ["created_by_id"], ["id"])
        batch_op.create_foreign_key("fk_po_org", "organization", ["organization_id"], ["id"])

    conn.execute(sa.text("UPDATE purchase_order SET organization_id = 1 WHERE organization_id IS NULL"))

    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("username", sa.String(length=80), nullable=False),
        sa.Column("action", sa.String(length=60), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("details", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organization.id"], name="fk_audit_org"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"], name="fk_audit_user"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_log_organization_id", "audit_log", ["organization_id"])
    op.create_index("ix_audit_log_created_at", "audit_log", ["created_at"])


def downgrade():
    op.drop_index("ix_audit_log_created_at", table_name="audit_log")
    op.drop_index("ix_audit_log_organization_id", table_name="audit_log")
    op.drop_table("audit_log")

    with op.batch_alter_table("purchase_order") as batch_op:
        batch_op.drop_constraint("fk_po_org", type_="foreignkey")
        batch_op.drop_constraint("fk_po_user", type_="foreignkey")
        batch_op.drop_constraint("fk_po_product", type_="foreignkey")
        batch_op.drop_constraint("fk_po_supplier", type_="foreignkey")
        batch_op.drop_index("ix_purchase_order_organization_id")
        batch_op.drop_column("organization_id")
        batch_op.drop_column("created_by_id")
        batch_op.drop_column("product_id")
        batch_op.drop_column("supplier_id")

    with op.batch_alter_table("stock_transaction") as batch_op:
        batch_op.drop_constraint("fk_tx_org", type_="foreignkey")
        batch_op.drop_constraint("fk_tx_user", type_="foreignkey")
        batch_op.drop_index("ix_stock_transaction_organization_id")
        batch_op.drop_column("organization_id")
        batch_op.drop_column("user_id")

    with op.batch_alter_table("supplier") as batch_op:
        batch_op.drop_constraint("fk_supplier_org", type_="foreignkey")
        batch_op.drop_index("ix_supplier_organization_id")
        batch_op.drop_column("organization_id")

    with op.batch_alter_table("product") as batch_op:
        batch_op.drop_constraint("fk_product_org", type_="foreignkey")
        batch_op.drop_index("ix_product_organization_id")
        batch_op.drop_column("organization_id")
        batch_op.drop_column("image_key")

    with op.batch_alter_table("user") as batch_op:
        batch_op.drop_constraint("fk_user_org", type_="foreignkey")
        batch_op.drop_index("ix_user_api_token")
        batch_op.drop_index("ix_user_organization_id")
        batch_op.drop_column("created_at")
        batch_op.drop_column("api_token")
        batch_op.drop_column("organization_id")
        batch_op.drop_column("email")
        batch_op.drop_column("role")

    op.drop_table("organization")
