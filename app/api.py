from functools import wraps
from flask import Blueprint, g, jsonify, request
from flask_login import current_user
from .extensions import db
from .models import Product, PurchaseOrder, StockTransaction, User
from .services import InventoryService

api = Blueprint("api", __name__, url_prefix="/api")


def _extract_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header[7:].strip()
    return (request.headers.get("X-API-Token") or "").strip()


def api_auth_required(roles=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = None
            token = _extract_token()
            if token:
                user = User.query.filter_by(api_token=token).first()
                if not user:
                    return jsonify(error="Invalid API token"), 401
            elif current_user.is_authenticated:
                user = current_user
            else:
                return jsonify(error="Authentication required"), 401

            if roles and user.role not in roles:
                return jsonify(error="Insufficient permissions for this action"), 403

            g.api_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@api.route("/token", methods=["POST"])
def issue_token():
    payload = request.get_json(silent=True) or {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify(error="Invalid credentials"), 401
    token = user.ensure_api_token()
    return jsonify(
        token=token,
        username=user.username,
        role=user.role,
        organization_id=user.organization_id,
    )


@api.route("/products", methods=["GET"])
@api_auth_required()
def list_products():
    user = g.api_user
    query = Product.query.filter_by(organization_id=user.organization_id)
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter((Product.name.ilike(like)) | (Product.sku.ilike(like)))
    if category:
        query = query.filter(Product.category == category)

    products = query.order_by(Product.id).all()
    return jsonify([
        {
            "id": p.id,
            "name": p.name,
            "sku": p.sku,
            "category": p.category,
            "quantity": p.quantity,
            "min_stock": p.min_stock,
            "unit_price": p.unit_price,
            "low_stock": p.is_low_stock,
        }
        for p in products
    ])


@api.route("/products", methods=["POST"])
@api_auth_required(roles={"admin", "staff"})
def create_product():
    user = g.api_user
    data = request.get_json(silent=True) or {}
    try:
        name = (data.get("name") or "").strip()
        sku = (data.get("sku") or "").strip().upper()
        category = (data.get("category") or "").strip()
        quantity = int(data.get("quantity", 0))
        min_stock = int(data.get("min_stock", 5))
        unit_price = float(data.get("unit_price", 0))
        if not name or not sku or quantity < 0 or min_stock < 0 or unit_price < 0:
            raise ValueError("Invalid product fields")
        product = Product(
            name=name,
            sku=sku,
            category=category,
            quantity=quantity,
            min_stock=min_stock,
            unit_price=unit_price,
            organization_id=user.organization_id,
        )
        db.session.add(product)
        db.session.flush()
        InventoryService.log_audit(
            action="PRODUCT_CREATED",
            entity_type="Product",
            entity_id=product.id,
            details=f"API created {product.sku} ({product.name})",
            user=user,
            organization_id=user.organization_id,
        )
        db.session.commit()
        return jsonify(
            id=product.id,
            name=product.name,
            sku=product.sku,
            quantity=product.quantity,
            low_stock=product.is_low_stock,
        ), 201
    except ValueError as exc:
        db.session.rollback()
        return jsonify(error=str(exc)), 400
    except Exception:
        db.session.rollback()
        return jsonify(error="Could not create product; SKU may already exist."), 409


@api.route("/products/<int:pid>", methods=["GET"])
@api_auth_required()
def get_product(pid):
    user = g.api_user
    p = Product.query.filter_by(id=pid, organization_id=user.organization_id).first()
    if not p:
        return jsonify(error="Product not found"), 404
    return jsonify(
        id=p.id,
        name=p.name,
        sku=p.sku,
        category=p.category,
        quantity=p.quantity,
        min_stock=p.min_stock,
        unit_price=p.unit_price,
        low_stock=p.is_low_stock,
    )


@api.route("/stock", methods=["POST"])
@api_auth_required(roles={"admin", "staff"})
def record_stock():
    user = g.api_user
    data = request.get_json(silent=True) or {}
    try:
        product, tx = InventoryService.record_movement(
            int(data["product_id"]),
            (data.get("transaction_type") or "").upper(),
            int(data["quantity"]),
            data.get("note", ""),
            user=user,
            organization_id=user.organization_id,
        )
        return jsonify(
            transaction_id=tx.id,
            product_id=product.id,
            quantity=product.quantity,
            low_stock=product.is_low_stock,
        ), 201
    except (KeyError, ValueError, TypeError) as exc:
        return jsonify(error=str(exc)), 400


@api.route("/orders", methods=["GET"])
@api_auth_required()
def list_orders():
    user = g.api_user
    orders = PurchaseOrder.query.filter_by(organization_id=user.organization_id).order_by(PurchaseOrder.id.desc()).all()
    return jsonify([
        {
            "id": o.id,
            "supplier_name": o.supplier_name,
            "supplier_id": o.supplier_id,
            "product_id": o.product_id,
            "item_description": o.item_description,
            "quantity": o.quantity,
            "status": o.status,
            "created_at": o.created_at.isoformat() if o.created_at else None,
        }
        for o in orders
    ])


@api.route("/reports/summary", methods=["GET"])
@api_auth_required()
def report_summary():
    user = g.api_user
    products = Product.query.filter_by(organization_id=user.organization_id).all()
    low = [p for p in products if p.is_low_stock]
    tx_count = StockTransaction.query.filter_by(organization_id=user.organization_id).count()
    return jsonify(
        product_types=len(products),
        total_units=sum(p.quantity for p in products),
        low_stock_count=len(low),
        transaction_count=tx_count,
    )
