from unittest.mock import MagicMock, patch
import pytest
from app.extensions import db
from app.models import AuditLog, Organization, Product, PurchaseOrder, Supplier
from app.services import InventoryService
from tests.conftest import add_sample_product, create_org_user


def test_stock_in_updates_quantity(app):
    with app.app_context():
        p = add_sample_product(sku="SVC-IN-1", quantity=10)
        updated, _ = InventoryService.record_movement(p.id, "IN", 5)
        assert updated.quantity == 15


def test_stock_out_updates_quantity(app):
    with app.app_context():
        p = add_sample_product(sku="SVC-OUT-1", quantity=10)
        updated, _ = InventoryService.record_movement(p.id, "OUT", 4)
        assert updated.quantity == 6


def test_prevents_negative_stock(app):
    with app.app_context():
        p = add_sample_product(sku="SVC-NEG-1", quantity=10)
        with pytest.raises(ValueError):
            InventoryService.record_movement(p.id, "OUT", 20)
        assert p.quantity == 10


def test_rejects_zero_or_negative_quantity(app):
    with app.app_context():
        p = add_sample_product(sku="SVC-ZERO-1", quantity=10)
        with pytest.raises(ValueError):
            InventoryService.record_movement(p.id, "IN", 0)
        with pytest.raises(ValueError):
            InventoryService.record_movement(p.id, "OUT", -2)


def test_rejects_invalid_movement_type(app):
    with app.app_context():
        p = add_sample_product(sku="SVC-BAD-1", quantity=10)
        with pytest.raises(ValueError):
            InventoryService.record_movement(p.id, "ADJ", 2)


def test_low_stock_products_org_isolation(app):
    with app.app_context():
        _, org2 = create_org_user("other_admin", "secret123", role="admin", org_name="Org Two")
        p_org2 = add_sample_product(sku="ORG2-LOW", quantity=1, min_stock=5, org_id=org2.id)
        low_org1 = InventoryService.low_stock_products(organization_id=1)
        low_org2 = InventoryService.low_stock_products(organization_id=org2.id)
        assert all(p.organization_id == 1 for p in low_org1)
        assert [p.id for p in low_org2] == [p_org2.id]


def test_po_approve_and_receive_records_stock_in(app):
    with app.app_context():
        user, org = create_org_user("buyer", "secret123", role="admin")
        sup = Supplier(name="Timber Corp", organization_id=org.id)
        db.session.add(sup)
        p = add_sample_product(sku="PO-SKU-1", quantity=10, org_id=org.id)
        order = PurchaseOrder(
            supplier_name=sup.name,
            supplier_id=sup.id,
            product_id=p.id,
            item_description=p.name,
            quantity=25,
            status="Pending",
            organization_id=org.id,
        )
        db.session.add(order)
        db.session.commit()

        InventoryService.approve_order(order, user=user)
        assert order.status == "Approved"

        InventoryService.receive_order(order, user=user)
        assert order.status == "Received"
        assert db.session.get(Product, p.id).quantity == 35


def test_po_cannot_receive_before_approve(app):
    with app.app_context():
        order = PurchaseOrder(
            supplier_name="Vendor",
            item_description="Boxes",
            quantity=10,
            status="Pending",
            organization_id=1,
        )
        db.session.add(order)
        db.session.commit()
        with pytest.raises(ValueError):
            InventoryService.receive_order(order)


def test_low_stock_smtp_email_alert_mock(app, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "alerts@example.com")
    monkeypatch.setenv("SMTP_PASSWORD", "app-pass")
    monkeypatch.setenv("ALERT_TO_EMAIL", "manager@example.com")

    mock_smtp = MagicMock()
    with patch("app.notifications.smtplib.SMTP") as smtp_cls:
        smtp_cls.return_value.__enter__.return_value = mock_smtp
        with app.app_context():
            p = add_sample_product(sku="ALERT-1", quantity=5, min_stock=4)
            InventoryService.record_movement(p.id, "OUT", 2)
            assert mock_smtp.send_message.called


def test_audit_log_records_who_what_when(app):
    with app.app_context():
        staff, org = create_org_user("staff_audit", "secret123", role="staff")
        p = add_sample_product(sku="AUD-1", quantity=10, org_id=org.id)
        InventoryService.record_movement(p.id, "IN", 3, note="Restock", user=staff, organization_id=org.id)
        entry = AuditLog.query.filter_by(entity_id=p.id, action="STOCK_IN").first()
        assert entry is not None
        assert entry.username == "staff_audit"
        assert entry.created_at is not None
        assert Organization.query.get(org.id) is not None
