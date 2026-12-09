import secrets
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from .extensions import db, login_manager


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Organization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    email = db.Column(db.String(120), default="")
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)
    api_token = db.Column(db.String(64), unique=True, nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    organization = db.relationship("Organization", backref="users", lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def ensure_api_token(self):
        if not self.api_token:
            self.api_token = secrets.token_hex(24)
            db.session.commit()
        return self.api_token

    def regenerate_api_token(self):
        self.api_token = secrets.token_hex(24)
        db.session.commit()
        return self.api_token

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def can_write(self):
        return self.role in ("admin", "staff")

    @staticmethod
    def create_admin(username, password, organization_id=None, email=""):
        user = User(
            username=username,
            role="admin",
            organization_id=organization_id,
            email=email,
            api_token=secrets.token_hex(24),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(50), unique=True, nullable=False)
    category = db.Column(db.String(80), default="")
    quantity = db.Column(db.Integer, nullable=False, default=0)
    min_stock = db.Column(db.Integer, nullable=False, default=5)
    unit_price = db.Column(db.Float, nullable=False, default=0)
    image_key = db.Column(db.String(255), nullable=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)
    transactions = db.relationship("StockTransaction", backref="product", lazy=True)

    @property
    def is_low_stock(self):
        return self.quantity <= self.min_stock


class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(40), default="")
    email = db.Column(db.String(120), default="")
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)


class StockTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    transaction_type = db.Column(db.String(3), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(255), default="")
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    performed_by = db.relationship("User", lazy=True)


class PurchaseOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    supplier_name = db.Column(db.String(120), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"), nullable=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=True)
    item_description = db.Column(db.String(255), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="Pending")
    created_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    supplier = db.relationship("Supplier", backref="purchase_orders", lazy=True)
    product = db.relationship("Product", lazy=True)
    created_by = db.relationship("User", lazy=True)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organization.id"), nullable=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    username = db.Column(db.String(80), nullable=False, default="system")
    action = db.Column(db.String(60), nullable=False)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=utcnow, index=True)
