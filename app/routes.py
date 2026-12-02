from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
import os
import boto3
from werkzeug.utils import secure_filename
from .extensions import db
from .models import Product, Supplier, StockTransaction, PurchaseOrder
from .services import InventoryService

main = Blueprint("main", __name__)

@main.route("/")
@login_required
def dashboard():
    products = Product.query.order_by(Product.name).all()
    low = InventoryService.low_stock_products()
    recent = StockTransaction.query.order_by(StockTransaction.id.desc()).limit(8).all()
    return render_template("dashboard.html", products=products, low=low, recent=recent,
                           total_units=sum(p.quantity for p in products),
                           supplier_count=Supplier.query.count())

@main.route("/products", methods=["GET", "POST"])
@login_required
def products():
    if request.method == "POST":
        try:
            p = Product(
                name=request.form["name"].strip(),
                sku=request.form["sku"].strip().upper(),
                category=request.form.get("category", "").strip(),
                quantity=int(request.form.get("quantity", 0)),
                min_stock=int(request.form.get("min_stock", 5)),
                unit_price=float(request.form.get("unit_price", 0))
            )
            if p.quantity < 0 or p.min_stock < 0 or p.unit_price < 0:
                raise ValueError()
            db.session.add(p)
            db.session.commit()
            flash("Product added.", "success")
        except (ValueError, KeyError):
            db.session.rollback()
            flash("Check the product details and numeric values.", "error")
        except Exception:
            db.session.rollback()
            flash("Could not add product. SKU may already exist.", "error")
        return redirect(url_for("main.products"))
    return render_template("products.html", products=Product.query.order_by(Product.id.desc()).all())

@main.route("/products/<int:pid>/edit", methods=["POST"])
@login_required
def edit_product(pid):
    p = db.session.get(Product, pid)
    if not p:
        flash("Product not found.", "error")
        return redirect(url_for("main.products"))
    try:
        p.name = request.form["name"].strip()
        p.category = request.form.get("category", "").strip()
        p.min_stock = max(0, int(request.form["min_stock"]))
        p.unit_price = max(0, float(request.form["unit_price"]))
        db.session.commit()
        flash("Product updated.", "success")
    except Exception:
        db.session.rollback()
        flash("Invalid product details.", "error")
    return redirect(url_for("main.products"))

@main.route("/products/<int:pid>/delete", methods=["POST"])
@login_required
def delete_product(pid):
    p = db.session.get(Product, pid)
    if p and not p.transactions:
        db.session.delete(p)
        db.session.commit()
        flash("Product deleted.", "success")
    else:
        flash("Product not found or has transaction history; it cannot be deleted.", "error")
    return redirect(url_for("main.products"))

@main.route("/stock", methods=["GET", "POST"])
@login_required
def stock():
    if request.method == "POST":
        try:
            InventoryService.record_movement(
                int(request.form["product_id"]),
                request.form["transaction_type"],
                int(request.form["quantity"]),
                request.form.get("note", "")
            )
            flash("Stock movement saved and quantity updated.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("main.stock"))
    return render_template("stock.html",
        products=Product.query.order_by(Product.name).all(),
        history=StockTransaction.query.order_by(StockTransaction.id.desc()).limit(50).all())

@main.route("/suppliers", methods=["GET", "POST"])
@login_required
def suppliers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if name:
            db.session.add(Supplier(name=name, contact=request.form.get("contact", ""),
                                    email=request.form.get("email", "")))
            db.session.commit()
            flash("Supplier added.", "success")
        return redirect(url_for("main.suppliers"))
    return render_template("suppliers.html", suppliers=Supplier.query.order_by(Supplier.id.desc()).all())

@main.route("/orders", methods=["GET", "POST"])
@login_required
def orders():
    if request.method == "POST":
        try:
            order = PurchaseOrder(
                supplier_name=request.form["supplier_name"].strip(),
                item_description=request.form["item_description"].strip(),
                quantity=int(request.form["quantity"]),
                status="Pending"
            )
            if order.quantity <= 0:
                raise ValueError()
            db.session.add(order)
            db.session.commit()
            flash("Purchase order created.", "success")
        except Exception:
            db.session.rollback()
            flash("Enter valid order information.", "error")
        return redirect(url_for("main.orders"))
    return render_template("orders.html", orders=PurchaseOrder.query.order_by(PurchaseOrder.id.desc()).all())


@main.route("/documents", methods=["GET", "POST"])
@login_required
def documents():
    bucket = os.getenv("S3_BUCKET")
    if request.method == "POST":
        uploaded = request.files.get("document")
        if not bucket:
            flash("S3_BUCKET is not configured. Set it in the environment before uploading.", "error")
        elif not uploaded or not uploaded.filename:
            flash("Choose a file to upload.", "error")
        else:
            safe_name = secure_filename(uploaded.filename)
            try:
                s3 = boto3.client("s3", region_name=os.getenv("AWS_REGION", "ap-south-1"))
                s3.upload_fileobj(uploaded, bucket, safe_name)
                flash(f"Uploaded {safe_name} to S3 bucket {bucket}.", "success")
            except Exception as exc:
                flash(f"S3 upload failed: {exc}", "error")
        return redirect(url_for("main.documents"))
    return render_template("documents.html", bucket=bucket)

@main.route("/health")
def health():
    return jsonify(status="ok", service="warehouse-backend")

@main.route("/api/products")
@login_required
def api_products():
    return jsonify([{"id": p.id, "name": p.name, "sku": p.sku,
                     "quantity": p.quantity, "low_stock": p.is_low_stock}
                    for p in Product.query.order_by(Product.id).all()])
