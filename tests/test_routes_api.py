import io
from flask_migrate import upgrade
from sqlalchemy import inspect
from app import create_app
from app.extensions import db
from app.models import Product, PurchaseOrder, Supplier, User
from tests.conftest import add_sample_product, create_org_user, login_as


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "service": "warehouse-backend"}


def test_products_search_category_filter_and_pagination(client, app):
    with app.app_context():
        for i in range(12):
            db.session.add(Product(
                name=f"Bulk Box {i}",
                sku=f"BULK-{i:03d}",
                category="Boxes" if i % 2 == 0 else "Tape",
                quantity=20,
                min_stock=5,
                unit_price=10.0,
                organization_id=1,
            ))
        db.session.commit()

    login_as(client, "admin", "admin123")
    page1 = client.get("/products?page=1")
    page2 = client.get("/products?page=2")
    assert page1.status_code == 200
    assert b"Page 1 of 2" in page1.data
    assert b"Page 2 of 2" in page2.data

    filtered = client.get("/products?q=BULK-002&category=Boxes")
    assert b"Bulk Box 2" in filtered.data
    assert b"Bulk Box 1<" not in filtered.data


def test_product_image_upload_and_serve(client, app):
    login_as(client, "admin", "admin123")
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    resp = client.post(
        "/products",
        data={
            "name": "Imaged Item",
            "sku": "IMG-001",
            "category": "Demo",
            "quantity": 5,
            "min_stock": 2,
            "unit_price": 50,
            "image": (io.BytesIO(png_bytes), "pallet.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Product added" in resp.data

    with app.app_context():
        p = Product.query.filter_by(sku="IMG-001").first()
        assert p.image_key is not None
        pid = p.id

    img_resp = client.get(f"/products/{pid}/image")
    assert img_resp.status_code == 200


def test_supplier_edit_and_delete_blocked_when_linked_to_po(client, app):
    login_as(client, "admin", "admin123")
    client.post(
        "/suppliers",
        data={"name": "Old Vendor", "contact": "12345", "email": "old@vendor.com"},
        follow_redirects=True,
    )
    with app.app_context():
        sup = Supplier.query.filter_by(name="Old Vendor").first()
        sid = sup.id

    client.post(
        f"/suppliers/{sid}/edit",
        data={"name": "New Vendor", "contact": "99999", "email": "new@vendor.com"},
        follow_redirects=True,
    )
    with app.app_context():
        assert Supplier.query.get(sid).name == "New Vendor"
        db.session.add(PurchaseOrder(
            supplier_name="New Vendor",
            supplier_id=sid,
            item_description="Crates",
            quantity=10,
            status="Pending",
            organization_id=1,
        ))
        db.session.commit()

    del_resp = client.post(f"/suppliers/{sid}/delete", follow_redirects=True)
    assert b"cannot be deleted" in del_resp.data


def test_documents_upload_list_download_delete_local_fallback(client):
    login_as(client, "admin", "admin123")
    up = client.post(
        "/documents",
        data={"document": (io.BytesIO(b"hello manifest"), "manifest.txt")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert up.status_code == 200
    assert b"manifest.txt" in up.data

    dl = client.get("/documents/download/manifest.txt")
    assert dl.status_code == 200
    assert dl.data == b"hello manifest"

    rm = client.post("/documents/delete", data={"key": "manifest.txt"}, follow_redirects=True)
    assert rm.status_code == 200
    assert b"Deleted manifest.txt" in rm.data


def test_reports_csv_export_and_import(client, app):
    login_as(client, "admin", "admin123")
    csv_body = "name,sku,category,quantity,min_stock,unit_price\nImported Wrap,IMP-001,Material,40,10,150.5\n"
    imp = client.post(
        "/reports/import/products",
        data={"csv_file": (io.BytesIO(csv_body.encode()), "products.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert imp.status_code == 200
    assert b"1 added" in imp.data

    exp = client.get("/reports/export/products.csv")
    assert exp.status_code == 200
    assert "text/csv" in exp.content_type
    assert b"IMP-001" in exp.data


def test_api_token_issue_and_bearer_auth_products_and_stock(client, app):
    tok_resp = client.post("/api/token", json={"username": "admin", "password": "admin123"})
    assert tok_resp.status_code == 200
    token = tok_resp.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Unauthenticated request rejected
    assert client.get("/api/products").status_code == 401

    # Create product via API
    create_resp = client.post(
        "/api/products",
        json={"name": "API Crate", "sku": "API-001", "quantity": 12, "min_stock": 4, "unit_price": 99},
        headers=headers,
    )
    assert create_resp.status_code == 201
    pid = create_resp.get_json()["id"]

    # Record stock movement via API
    stock_resp = client.post(
        "/api/stock",
        json={"product_id": pid, "transaction_type": "OUT", "quantity": 2, "note": "API test"},
        headers=headers,
    )
    assert stock_resp.status_code == 201
    assert stock_resp.get_json()["quantity"] == 10

    summary = client.get("/api/reports/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.get_json()["product_types"] >= 4


def test_api_viewer_token_cannot_write(client, app):
    with app.app_context():
        viewer, _ = create_org_user("api_viewer", "secret123", role="viewer")
        p = add_sample_product(sku="APIV-1", quantity=10)
        token = viewer.api_token
        pid = p.id

    headers = {"X-API-Token": token}
    assert client.get("/api/products", headers=headers).status_code == 200
    assert client.post(
        "/api/products",
        json={"name": "Blocked", "sku": "BLK-1"},
        headers=headers,
    ).status_code == 403
    assert client.post(
        "/api/stock",
        json={"product_id": pid, "transaction_type": "IN", "quantity": 1},
        headers=headers,
    ).status_code == 403


def test_flask_migrate_upgrade_on_fresh_sqlite_db(tmp_path):
    db_file = tmp_path / "migrated.db"
    mig_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file}",
    })
    with mig_app.app_context():
        upgrade()
        tables = set(inspect(db.engine).get_table_names())
        expected = {
            "user",
            "organization",
            "product",
            "supplier",
            "stock_transaction",
            "purchase_order",
            "audit_log",
        }
        assert expected.issubset(tables)
        assert User.query.count() == 0
