import csv
import io
import os
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from functools import wraps

import boto3
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    Response,
    send_from_directory,
    url_for,
    jsonify,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from .extensions import db
from .models import AuditLog, Product, PurchaseOrder, StockTransaction, Supplier, User
from .notifications import smtp_configured
from .services import InventoryService

main = Blueprint("main", __name__)

PLACEHOLDER_BUCKETS = {"", "your-private-bucket-name", "YOUR_PRIVATE_BUCKET_NAME"}
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def _configured_s3_bucket():
    bucket = (os.getenv("S3_BUCKET") or "").strip()
    if bucket in PLACEHOLDER_BUCKETS:
        return None
    return bucket


def _s3_client():
    return boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))


def _org_id():
    return current_user.organization_id


def _local_docs_dir():
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "documents", f"org_{_org_id() or 0}")
    os.makedirs(path, exist_ok=True)
    return path


def _local_images_dir():
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "products", f"org_{_org_id() or 0}")
    os.makedirs(path, exist_ok=True)
    return path


def _save_product_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None
    safe_name = secure_filename(file_storage.filename)
    _, ext = os.path.splitext(safe_name.lower())
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError("Product image must be PNG, JPG, WEBP, or GIF.")

    unique_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    bucket = _configured_s3_bucket()
    if bucket:
        key = f"products/org_{_org_id() or 0}/{unique_name}"
        _s3_client().upload_fileobj(file_storage, bucket, key)
        return key

    dest = os.path.join(_local_images_dir(), unique_name)
    file_storage.save(dest)
    return unique_name


def _movement_trend_data(org_id, days=7):
    today = datetime.now(timezone.utc).replace(tzinfo=None).date()
    start_day = today - timedelta(days=days - 1)
    labels = [(start_day + timedelta(days=i)).strftime("%d %b") for i in range(days)]
    in_map = defaultdict(int)
    out_map = defaultdict(int)

    txs = StockTransaction.query.filter(
        StockTransaction.organization_id == org_id,
        StockTransaction.created_at >= datetime.combine(start_day, datetime.min.time()),
    ).all()
    for tx in txs:
        if tx.created_at:
            key = tx.created_at.strftime("%d %b")
            if tx.transaction_type == "IN":
                in_map[key] += tx.quantity
            else:
                out_map[key] += tx.quantity

    return {
        "labels": labels,
        "in_series": [in_map[lbl] for lbl in labels],
        "out_series": [out_map[lbl] for lbl in labels],
    }


@main.app_errorhandler(403)
def forbidden(_exc):
    flash("You do not have permission to perform that action.", "error")
    return render_template("403.html"), 403


@main.route("/")
@login_required
def dashboard():
    org_id = _org_id()
    products = Product.query.filter_by(organization_id=org_id).order_by(Product.name).all()
    low = InventoryService.low_stock_products(organization_id=org_id)
    recent = (
        StockTransaction.query.filter_by(organization_id=org_id)
        .order_by(StockTransaction.id.desc())
        .limit(8)
        .all()
    )
    supplier_count = Supplier.query.filter_by(organization_id=org_id).count()
    pending_orders = PurchaseOrder.query.filter_by(organization_id=org_id, status="Pending").count()
    trends = _movement_trend_data(org_id, days=7)
    top_products = sorted(products, key=lambda p: p.quantity, reverse=True)[:6]

    return render_template(
        "dashboard.html",
        products=products,
        low=low,
        recent=recent,
        total_units=sum(p.quantity for p in products),
        supplier_count=supplier_count,
        pending_orders=pending_orders,
        chart_trends=trends,
        chart_top_labels=[p.name for p in top_products],
        chart_top_values=[p.quantity for p in top_products],
    )


@main.route("/products", methods=["GET", "POST"])
@login_required
def products():
    org_id = _org_id()
    if request.method == "POST":
        if not current_user.can_write:
            abort(403)
        try:
            name = request.form["name"].strip()
            sku = request.form["sku"].strip().upper()
            category = request.form.get("category", "").strip()
            quantity = int(request.form.get("quantity", 0))
            min_stock = int(request.form.get("min_stock", 5))
            unit_price = float(request.form.get("unit_price", 0))
            if not name or not sku or quantity < 0 or min_stock < 0 or unit_price < 0:
                raise ValueError("Check the product details and numeric values.")

            image_key = _save_product_image(request.files.get("image"))
            p = Product(
                name=name,
                sku=sku,
                category=category,
                quantity=quantity,
                min_stock=min_stock,
                unit_price=unit_price,
                image_key=image_key,
                organization_id=org_id,
            )
            db.session.add(p)
            db.session.flush()
            InventoryService.log_audit(
                action="PRODUCT_CREATED",
                entity_type="Product",
                entity_id=p.id,
                details=f"Added {p.sku} ({p.name}) with qty {p.quantity}",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash("Product added.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc) or "Check the product details and numeric values.", "error")
        except Exception:
            db.session.rollback()
            flash("Could not add product. SKU may already exist.", "error")
        return redirect(url_for("main.products"))

    q = (request.args.get("q") or "").strip()
    category_filter = (request.args.get("category") or "").strip()
    page = max(1, request.args.get("page", 1, type=int))

    query = Product.query.filter_by(organization_id=org_id)
    if q:
        like = f"%{q}%"
        query = query.filter((Product.name.ilike(like)) | (Product.sku.ilike(like)))
    if category_filter:
        query = query.filter(Product.category == category_filter)

    pagination = query.order_by(Product.id.desc()).paginate(page=page, per_page=10, error_out=False)
    categories = [
        row[0]
        for row in db.session.query(Product.category)
        .filter(Product.organization_id == org_id, Product.category != "")
        .distinct()
        .order_by(Product.category)
        .all()
    ]
    return render_template(
        "products.html",
        products=pagination.items,
        pagination=pagination,
        categories=categories,
        q=q,
        category_filter=category_filter,
    )


@main.route("/products/<int:pid>/image")
@login_required
def product_image(pid):
    p = Product.query.filter_by(id=pid, organization_id=_org_id()).first_or_404()
    if not p.image_key:
        abort(404)
    bucket = _configured_s3_bucket()
    if bucket and "/" in p.image_key:
        presigned = _s3_client().generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": p.image_key},
            ExpiresIn=300,
        )
        return redirect(presigned)
    return send_from_directory(_local_images_dir(), os.path.basename(p.image_key))


@main.route("/products/<int:pid>/edit", methods=["POST"])
@login_required
@role_required("admin", "staff")
def edit_product(pid):
    org_id = _org_id()
    p = Product.query.filter_by(id=pid, organization_id=org_id).first()
    if not p:
        flash("Product not found.", "error")
        return redirect(url_for("main.products"))
    try:
        name = request.form["name"].strip()
        if not name:
            raise ValueError("Product name is required.")
        p.name = name
        p.category = request.form.get("category", "").strip()
        p.min_stock = max(0, int(request.form["min_stock"]))
        p.unit_price = max(0, float(request.form["unit_price"]))

        new_image = _save_product_image(request.files.get("image"))
        if new_image:
            p.image_key = new_image

        InventoryService.log_audit(
            action="PRODUCT_UPDATED",
            entity_type="Product",
            entity_id=p.id,
            details=f"Updated {p.sku} ({p.name})",
            user=current_user,
            organization_id=org_id,
        )
        db.session.commit()
        flash("Product updated.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "error")
    except Exception:
        db.session.rollback()
        flash("Invalid product details.", "error")
    return redirect(url_for("main.products"))


@main.route("/products/<int:pid>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_product(pid):
    org_id = _org_id()
    p = Product.query.filter_by(id=pid, organization_id=org_id).first()
    linked_orders = PurchaseOrder.query.filter_by(product_id=pid).count() if p else 0
    if p and not p.transactions and linked_orders == 0:
        InventoryService.log_audit(
            action="PRODUCT_DELETED",
            entity_type="Product",
            entity_id=p.id,
            details=f"Deleted {p.sku} ({p.name})",
            user=current_user,
            organization_id=org_id,
        )
        db.session.delete(p)
        db.session.commit()
        flash("Product deleted.", "success")
    else:
        flash("Product not found or has transaction/order history; it cannot be deleted.", "error")
    return redirect(url_for("main.products"))


@main.route("/stock", methods=["GET", "POST"])
@login_required
def stock():
    org_id = _org_id()
    if request.method == "POST":
        if not current_user.can_write:
            abort(403)
        try:
            InventoryService.record_movement(
                int(request.form["product_id"]),
                request.form["transaction_type"],
                int(request.form["quantity"]),
                request.form.get("note", ""),
                user=current_user,
                organization_id=org_id,
            )
            flash("Stock movement saved and quantity updated.", "success")
        except (ValueError, KeyError) as exc:
            flash(str(exc), "error")
        return redirect(url_for("main.stock"))
    return render_template(
        "stock.html",
        products=Product.query.filter_by(organization_id=org_id).order_by(Product.name).all(),
        history=(
            StockTransaction.query.filter_by(organization_id=org_id)
            .order_by(StockTransaction.id.desc())
            .limit(50)
            .all()
        ),
    )


@main.route("/suppliers", methods=["GET", "POST"])
@login_required
def suppliers():
    org_id = _org_id()
    if request.method == "POST":
        if not current_user.can_write:
            abort(403)
        name = request.form.get("name", "").strip()
        if name:
            sup = Supplier(
                name=name,
                contact=request.form.get("contact", "").strip(),
                email=request.form.get("email", "").strip(),
                organization_id=org_id,
            )
            db.session.add(sup)
            db.session.flush()
            InventoryService.log_audit(
                action="SUPPLIER_CREATED",
                entity_type="Supplier",
                entity_id=sup.id,
                details=f"Added supplier {sup.name}",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash("Supplier added.", "success")
        else:
            flash("Supplier name is required.", "error")
        return redirect(url_for("main.suppliers"))
    return render_template(
        "suppliers.html",
        suppliers=Supplier.query.filter_by(organization_id=org_id).order_by(Supplier.id.desc()).all(),
    )


@main.route("/suppliers/<int:sid>/edit", methods=["POST"])
@login_required
@role_required("admin", "staff")
def edit_supplier(sid):
    org_id = _org_id()
    sup = Supplier.query.filter_by(id=sid, organization_id=org_id).first()
    if not sup:
        flash("Supplier not found.", "error")
        return redirect(url_for("main.suppliers"))
    name = (request.form.get("name") or "").strip()
    if not name:
        flash("Supplier name is required.", "error")
        return redirect(url_for("main.suppliers"))
    sup.name = name
    sup.contact = (request.form.get("contact") or "").strip()
    sup.email = (request.form.get("email") or "").strip()
    InventoryService.log_audit(
        action="SUPPLIER_UPDATED",
        entity_type="Supplier",
        entity_id=sup.id,
        details=f"Updated supplier {sup.name}",
        user=current_user,
        organization_id=org_id,
    )
    db.session.commit()
    flash("Supplier updated.", "success")
    return redirect(url_for("main.suppliers"))


@main.route("/suppliers/<int:sid>/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_supplier(sid):
    org_id = _org_id()
    sup = Supplier.query.filter_by(id=sid, organization_id=org_id).first()
    if not sup:
        flash("Supplier not found.", "error")
        return redirect(url_for("main.suppliers"))
    if sup.purchase_orders:
        flash("Supplier has linked purchase orders and cannot be deleted.", "error")
        return redirect(url_for("main.suppliers"))
    InventoryService.log_audit(
        action="SUPPLIER_DELETED",
        entity_type="Supplier",
        entity_id=sup.id,
        details=f"Deleted supplier {sup.name}",
        user=current_user,
        organization_id=org_id,
    )
    db.session.delete(sup)
    db.session.commit()
    flash("Supplier deleted.", "success")
    return redirect(url_for("main.suppliers"))


@main.route("/orders", methods=["GET", "POST"])
@login_required
def orders():
    org_id = _org_id()
    if request.method == "POST":
        if not current_user.can_write:
            abort(403)
        try:
            supplier_id = request.form.get("supplier_id", type=int)
            product_id = request.form.get("product_id", type=int)
            quantity = int(request.form["quantity"])
            item_desc = (request.form.get("item_description") or "").strip()
            supplier_name = (request.form.get("supplier_name") or "").strip()

            sup = Supplier.query.filter_by(id=supplier_id, organization_id=org_id).first() if supplier_id else None
            if sup:
                supplier_name = sup.name

            prod = Product.query.filter_by(id=product_id, organization_id=org_id).first() if product_id else None
            if prod and not item_desc:
                item_desc = f"{prod.name} ({prod.sku})"

            if not supplier_name or not item_desc or quantity <= 0:
                raise ValueError()

            order = PurchaseOrder(
                supplier_name=supplier_name,
                supplier_id=sup.id if sup else None,
                product_id=prod.id if prod else None,
                item_description=item_desc,
                quantity=quantity,
                status="Pending",
                created_by_id=current_user.id,
                organization_id=org_id,
            )
            db.session.add(order)
            db.session.flush()
            InventoryService.log_audit(
                action="PO_CREATED",
                entity_type="PurchaseOrder",
                entity_id=order.id,
                details=f"Created PO #{order.id} ({order.quantity} x {order.item_description})",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash("Purchase order created.", "success")
        except Exception:
            db.session.rollback()
            flash("Enter valid order information.", "error")
        return redirect(url_for("main.orders"))

    return render_template(
        "orders.html",
        orders=PurchaseOrder.query.filter_by(organization_id=org_id).order_by(PurchaseOrder.id.desc()).all(),
        suppliers=Supplier.query.filter_by(organization_id=org_id).order_by(Supplier.name).all(),
        products=Product.query.filter_by(organization_id=org_id).order_by(Product.name).all(),
    )


@main.route("/orders/<int:oid>/approve", methods=["POST"])
@login_required
@role_required("admin")
def approve_order(oid):
    order = PurchaseOrder.query.filter_by(id=oid, organization_id=_org_id()).first()
    if not order:
        flash("Purchase order not found.", "error")
        return redirect(url_for("main.orders"))
    try:
        InventoryService.approve_order(order, user=current_user)
        flash(f"Order #{order.id} approved.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.orders"))


@main.route("/orders/<int:oid>/receive", methods=["POST"])
@login_required
@role_required("admin", "staff")
def receive_order(oid):
    order = PurchaseOrder.query.filter_by(id=oid, organization_id=_org_id()).first()
    if not order:
        flash("Purchase order not found.", "error")
        return redirect(url_for("main.orders"))
    try:
        InventoryService.receive_order(order, user=current_user)
        if order.product_id:
            flash(
                f"Order #{order.id} marked Received and stock automatically increased by {order.quantity}.",
                "success",
            )
        else:
            flash(f"Order #{order.id} marked Received.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.orders"))


@main.route("/documents", methods=["GET", "POST"])
@login_required
def documents():
    org_id = _org_id()
    bucket = _configured_s3_bucket()
    s3_prefix = f"documents/org_{org_id or 0}/"

    if request.method == "POST":
        if not current_user.can_write:
            abort(403)
        uploaded = request.files.get("document")
        if not uploaded or not uploaded.filename:
            flash("Choose a file to upload.", "error")
            return redirect(url_for("main.documents"))

        safe_name = secure_filename(uploaded.filename)
        if not safe_name:
            flash("Invalid filename.", "error")
            return redirect(url_for("main.documents"))

        if bucket:
            try:
                key = f"{s3_prefix}{safe_name}"
                _s3_client().upload_fileobj(uploaded, bucket, key)
                InventoryService.log_audit(
                    action="DOCUMENT_UPLOADED",
                    entity_type="Document",
                    details=f"Uploaded {safe_name} to S3",
                    user=current_user,
                    organization_id=org_id,
                )
                db.session.commit()
                flash(f"Uploaded {safe_name} to S3 bucket {bucket}.", "success")
            except Exception as exc:
                flash(f"S3 upload failed: {exc}", "error")
        else:
            dest = os.path.join(_local_docs_dir(), safe_name)
            uploaded.save(dest)
            InventoryService.log_audit(
                action="DOCUMENT_UPLOADED",
                entity_type="Document",
                details=f"Uploaded {safe_name} to local storage",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash(f"Uploaded {safe_name} to local document storage.", "success")
        return redirect(url_for("main.documents"))

    files = []
    if bucket:
        try:
            resp = _s3_client().list_objects_v2(Bucket=bucket, Prefix=s3_prefix)
            for obj in resp.get("Contents", []):
                files.append({
                    "key": obj["Key"],
                    "name": os.path.basename(obj["Key"]),
                    "size_kb": round(obj["Size"] / 1024, 1),
                    "modified": obj["LastModified"].strftime("%d-%m-%Y %H:%M"),
                })
        except Exception as exc:
            flash(f"Could not list S3 objects: {exc}", "error")
    else:
        docs_dir = _local_docs_dir()
        for entry in sorted(os.scandir(docs_dir), key=lambda e: e.stat().st_mtime, reverse=True):
            if entry.is_file():
                st = entry.stat()
                files.append({
                    "key": entry.name,
                    "name": entry.name,
                    "size_kb": round(st.st_size / 1024, 1),
                    "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%m-%Y %H:%M"),
                })

    return render_template("documents.html", bucket=bucket, files=files)


@main.route("/documents/download/<path:key>")
@login_required
def download_document(key):
    org_id = _org_id()
    bucket = _configured_s3_bucket()
    safe_key = secure_filename(os.path.basename(key))
    if not safe_key:
        flash("Invalid document key.", "error")
        return redirect(url_for("main.documents"))

    if bucket:
        expected_prefix = f"documents/org_{org_id or 0}/"
        if not key.startswith(expected_prefix):
            abort(403)
        try:
            presigned = _s3_client().generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": key},
                ExpiresIn=300,
            )
            return redirect(presigned)
        except Exception as exc:
            flash(f"Could not generate download link: {exc}", "error")
            return redirect(url_for("main.documents"))

    docs_dir = _local_docs_dir()
    file_path = os.path.join(docs_dir, safe_key)
    if not os.path.isfile(file_path):
        flash("Document not found.", "error")
        return redirect(url_for("main.documents"))
    return send_from_directory(docs_dir, safe_key, as_attachment=True)


@main.route("/documents/delete", methods=["POST"])
@login_required
@role_required("admin")
def delete_document():
    org_id = _org_id()
    bucket = _configured_s3_bucket()
    key = (request.form.get("key") or "").strip()
    safe_key = secure_filename(os.path.basename(key))
    if not safe_key:
        flash("Invalid document.", "error")
        return redirect(url_for("main.documents"))

    if bucket:
        expected_prefix = f"documents/org_{org_id or 0}/"
        if not key.startswith(expected_prefix):
            abort(403)
        try:
            _s3_client().delete_object(Bucket=bucket, Key=key)
            InventoryService.log_audit(
                action="DOCUMENT_DELETED",
                entity_type="Document",
                details=f"Deleted {safe_key} from S3",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash(f"Deleted {safe_key} from S3.", "success")
        except Exception as exc:
            flash(f"Delete failed: {exc}", "error")
    else:
        file_path = os.path.join(_local_docs_dir(), safe_key)
        if os.path.isfile(file_path):
            os.remove(file_path)
            InventoryService.log_audit(
                action="DOCUMENT_DELETED",
                entity_type="Document",
                details=f"Deleted {safe_key}",
                user=current_user,
                organization_id=org_id,
            )
            db.session.commit()
            flash(f"Deleted {safe_key}.", "success")
        else:
            flash("Document not found.", "error")
    return redirect(url_for("main.documents"))


@main.route("/reports")
@login_required
def reports():
    org_id = _org_id()
    products = Product.query.filter_by(organization_id=org_id).order_by(Product.quantity.desc()).all()
    low_count = sum(1 for p in products if p.is_low_stock)
    healthy_count = len(products) - low_count
    trends = _movement_trend_data(org_id, days=7)
    total_value = round(sum(p.quantity * p.unit_price for p in products), 2)

    return render_template(
        "reports.html",
        products=products,
        low_count=low_count,
        healthy_count=healthy_count,
        total_value=total_value,
        trends=trends,
        smtp_enabled=smtp_configured(),
    )


@main.route("/reports/export/products.csv")
@login_required
def export_products_csv():
    org_id = _org_id()
    products = Product.query.filter_by(organization_id=org_id).order_by(Product.id).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["name", "sku", "category", "quantity", "min_stock", "unit_price"])
    for p in products:
        writer.writerow([p.name, p.sku, p.category, p.quantity, p.min_stock, p.unit_price])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=warehouse_products.csv"},
    )


@main.route("/reports/import/products", methods=["POST"])
@login_required
@role_required("admin", "staff")
def import_products_csv():
    org_id = _org_id()
    uploaded = request.files.get("csv_file")
    if not uploaded or not uploaded.filename:
        flash("Please choose a CSV file to import.", "error")
        return redirect(url_for("main.reports"))

    try:
        raw = uploaded.read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw))
        created, updated, skipped = 0, 0, 0

        for row in reader:
            name = (row.get("name") or "").strip()
            sku = (row.get("sku") or "").strip().upper()
            if not name or not sku:
                skipped += 1
                continue
            try:
                qty = max(0, int(row.get("quantity") or 0))
                min_stock = max(0, int(row.get("min_stock") or 5))
                price = max(0.0, float(row.get("unit_price") or 0))
            except ValueError:
                skipped += 1
                continue

            existing = Product.query.filter_by(sku=sku).first()
            if existing:
                if existing.organization_id == org_id:
                    existing.name = name
                    existing.category = (row.get("category") or "").strip()
                    existing.quantity = qty
                    existing.min_stock = min_stock
                    existing.unit_price = price
                    updated += 1
                else:
                    skipped += 1
            else:
                db.session.add(
                    Product(
                        name=name,
                        sku=sku,
                        category=(row.get("category") or "").strip(),
                        quantity=qty,
                        min_stock=min_stock,
                        unit_price=price,
                        organization_id=org_id,
                    )
                )
                created += 1

        InventoryService.log_audit(
            action="CSV_IMPORT",
            entity_type="Product",
            details=f"CSV import: {created} created, {updated} updated, {skipped} skipped",
            user=current_user,
            organization_id=org_id,
        )
        db.session.commit()
        flash(f"CSV imported: {created} added, {updated} updated, {skipped} skipped.", "success")
    except Exception as exc:
        db.session.rollback()
        flash(f"CSV import failed: {exc}", "error")

    return redirect(url_for("main.reports"))


@main.route("/audit")
@login_required
def audit():
    logs = (
        AuditLog.query.filter_by(organization_id=_org_id())
        .order_by(AuditLog.id.desc())
        .limit(100)
        .all()
    )
    return render_template("audit.html", logs=logs)


@main.route("/users", methods=["GET", "POST"])
@login_required
@role_required("admin")
def users():
    org_id = _org_id()
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""
        role = (request.form.get("role") or "staff").strip().lower()
        if role not in ("admin", "staff", "viewer"):
            role = "staff"

        if not username or len(password) < 6:
            flash("Username and password (6+ chars) are required.", "error")
            return redirect(url_for("main.users"))
        if User.query.filter_by(username=username).first():
            flash("Username already exists.", "error")
            return redirect(url_for("main.users"))

        new_user = User(username=username, email=email, role=role, organization_id=org_id)
        new_user.set_password(password)
        new_user.ensure_api_token()
        db.session.add(new_user)
        db.session.flush()
        InventoryService.log_audit(
            action="USER_CREATED",
            entity_type="User",
            entity_id=new_user.id,
            details=f"Added user {new_user.username} with role {role}",
            user=current_user,
            organization_id=org_id,
        )
        db.session.commit()
        flash(f"User {new_user.username} added as {role}.", "success")
        return redirect(url_for("main.users"))

    team = User.query.filter_by(organization_id=org_id).order_by(User.id).all()
    return render_template("users.html", team=team)


@main.route("/users/<int:uid>/role", methods=["POST"])
@login_required
@role_required("admin")
def update_user_role(uid):
    org_id = _org_id()
    target = User.query.filter_by(id=uid, organization_id=org_id).first()
    if not target:
        flash("User not found.", "error")
        return redirect(url_for("main.users"))

    new_role = (request.form.get("role") or "").strip().lower()
    if new_role not in ("admin", "staff", "viewer"):
        flash("Invalid role.", "error")
        return redirect(url_for("main.users"))

    if target.id == current_user.id and new_role != "admin":
        admin_count = User.query.filter_by(organization_id=org_id, role="admin").count()
        if admin_count <= 1:
            flash("Cannot demote the only admin in the organization.", "error")
            return redirect(url_for("main.users"))

    target.role = new_role
    InventoryService.log_audit(
        action="USER_ROLE_UPDATED",
        entity_type="User",
        entity_id=target.id,
        details=f"Changed {target.username} role to {new_role}",
        user=current_user,
        organization_id=org_id,
    )
    db.session.commit()
    flash(f"Updated {target.username} to {new_role}.", "success")
    return redirect(url_for("main.users"))


@main.route("/api-docs")
@login_required
def api_docs():
    token = current_user.ensure_api_token()
    return render_template("api_docs.html", api_token=token)


@main.route("/api-docs/regenerate-token", methods=["POST"])
@login_required
def regenerate_token():
    current_user.regenerate_api_token()
    flash("API token regenerated.", "success")
    return redirect(url_for("main.api_docs"))


@main.route("/health")
def health():
    return jsonify(status="ok", service="warehouse-backend")
