from flask import current_app

from .extensions import db
from .models import AuditLog, Product, StockTransaction, User
from .notifications import send_dispatch_blocked_alert, send_low_stock_alert


class InventoryService:
    """Business logic for warehouse inventory operations and audit logging."""

    @staticmethod
    def log_audit(action, entity_type, entity_id=None, details="", user=None, organization_id=None):
        resolved_org = organization_id if organization_id is not None else (user.organization_id if user else None)
        entry = AuditLog(
            organization_id=resolved_org,
            user_id=user.id if user else None,
            username=user.username if user else "system",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=(details or "")[:255],
        )
        db.session.add(entry)
        return entry

    @staticmethod
    def _admin_emails(org_id):
        if org_id is None:
            return []
        return [u.email for u in User.query.filter_by(organization_id=org_id, role="admin").all() if u.email]

    @staticmethod
    def record_movement(
        product_id,
        movement_type,
        quantity,
        note="",
        user=None,
        organization_id=None,
    ):
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if movement_type not in ("IN", "OUT"):
            raise ValueError("Movement must be IN or OUT.")

        product = db.session.get(Product, product_id)
        if product is None:
            raise ValueError("Product does not exist.")
        if organization_id is not None and product.organization_id not in (None, organization_id):
            raise ValueError("Product does not belong to your organization.")
        if movement_type == "OUT" and product.quantity < quantity:
            current_app.logger.warning(
                "LOW_STOCK_DISPATCH_BLOCKED sku=%s name=%s available=%s requested=%s",
                product.sku,
                product.name,
                product.quantity,
                quantity,
            )
            send_dispatch_blocked_alert(
                product,
                quantity,
                extra_recipients=InventoryService._admin_emails(product.organization_id),
            )
            raise ValueError("Insufficient stock for this stock-out.")

        org_id = organization_id if organization_id is not None else product.organization_id
        product.quantity += quantity if movement_type == "IN" else -quantity

        transaction = StockTransaction(
            product_id=product.id,
            transaction_type=movement_type,
            quantity=quantity,
            note=(note or "").strip(),
            user_id=user.id if user else None,
            organization_id=org_id,
        )
        db.session.add(transaction)
        InventoryService.log_audit(
            action=f"STOCK_{movement_type}",
            entity_type="Product",
            entity_id=product.id,
            details=f"{movement_type} {quantity} units of {product.sku} ({product.name}). {note}".strip(),
            user=user,
            organization_id=org_id,
        )
        db.session.commit()

        if product.is_low_stock:
            admin_emails = []
            if org_id is not None:
                admin_emails = [
                    u.email
                    for u in User.query.filter_by(organization_id=org_id, role="admin").all()
                    if u.email
                ]
            send_low_stock_alert(product, extra_recipients=admin_emails)

        return product, transaction

    @staticmethod
    def low_stock_products(organization_id=None):
        query = Product.query.filter(Product.quantity <= Product.min_stock)
        if organization_id is not None:
            query = query.filter(Product.organization_id == organization_id)
        return query.order_by(Product.quantity.asc()).all()

    @staticmethod
    def approve_order(order, user=None):
        if order.status != "Pending":
            raise ValueError("Only Pending orders can be approved.")
        order.status = "Approved"
        InventoryService.log_audit(
            action="PO_APPROVED",
            entity_type="PurchaseOrder",
            entity_id=order.id,
            details=f"Approved PO #{order.id} for {order.quantity} x {order.item_description}",
            user=user,
            organization_id=order.organization_id,
        )
        db.session.commit()
        return order

    @staticmethod
    def receive_order(order, user=None):
        if order.status != "Approved":
            raise ValueError("Order must be Approved before it can be marked Received.")
        order.status = "Received"
        InventoryService.log_audit(
            action="PO_RECEIVED",
            entity_type="PurchaseOrder",
            entity_id=order.id,
            details=f"Marked PO #{order.id} as Received",
            user=user,
            organization_id=order.organization_id,
        )
        if order.product_id:
            InventoryService.record_movement(
                order.product_id,
                "IN",
                order.quantity,
                note=f"PO #{order.id} received ({order.supplier_name})",
                user=user,
                organization_id=order.organization_id,
            )
        else:
            db.session.commit()
        return order
    