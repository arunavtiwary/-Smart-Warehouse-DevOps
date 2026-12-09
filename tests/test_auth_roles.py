from app.models import Organization, Product, User
from tests.conftest import add_sample_product, create_org_user, login_as


def test_register_creates_isolated_organization(client, app):
    resp = client.post(
        "/register",
        data={
            "organization_name": "Alpha Corp",
            "username": "alpha_admin",
            "email": "alpha@example.com",
            "role": "admin",
            "password": "password123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Alpha Corp" in resp.data
    with app.app_context():
        org = Organization.query.filter_by(name="Alpha Corp").first()
        user = User.query.filter_by(username="alpha_admin").first()
        assert org is not None
        assert user is not None
        assert user.organization_id == org.id
        assert user.role == "admin"


def test_login_and_logout_flow(client):
    resp = login_as(client, "admin", "admin123")
    assert resp.status_code == 200
    assert b"Warehouse Dashboard" in resp.data

    out = client.get("/logout", follow_redirects=True)
    assert out.status_code == 200
    assert b"Warehouse Login" in out.data


def test_login_rate_limiting_returns_429(csrf_app):
    c = csrf_app.test_client()
    # Fetch login page to get CSRF token
    page = c.get("/login")
    html = page.data.decode()
    marker = 'name="csrf_token" value="'
    token = html.split(marker)[1].split('"')[0]

    for _ in range(5):
        r = c.post("/login", data={"username": "admin", "password": "wrong", "csrf_token": token})
        assert r.status_code == 200

    blocked = c.post("/login", data={"username": "admin", "password": "wrong", "csrf_token": token})
    assert blocked.status_code == 429


def test_csrf_blocks_form_without_token(csrf_app):
    c = csrf_app.test_client()
    resp = c.post("/login", data={"username": "admin", "password": "admin123"})
    assert resp.status_code == 400


def test_viewer_role_cannot_create_product_or_move_stock(client, app):
    with app.app_context():
        create_org_user("viewer1", "secret123", role="viewer")
        p = add_sample_product(sku="VIEW-1", quantity=10)
        pid = p.id

    login_as(client, "viewer1", "secret123")
    assert client.get("/").status_code == 200
    assert client.post("/products", data={"name": "X", "sku": "X-1"}).status_code == 403
    assert client.post("/stock", data={"product_id": pid, "transaction_type": "IN", "quantity": 5}).status_code == 403
    assert client.get("/users").status_code == 403


def test_staff_permissions_vs_admin_only_actions(client, app):
    with app.app_context():
        create_org_user("staff1", "secret123", role="staff")
        p = add_sample_product(sku="STF-1", quantity=10)
        pid = p.id

    login_as(client, "staff1", "secret123")
    # Staff can edit products
    edit_resp = client.post(
        f"/products/{pid}/edit",
        data={"name": "Updated Pallet", "category": "Wood", "min_stock": 4, "unit_price": 120},
        follow_redirects=True,
    )
    assert edit_resp.status_code == 200
    assert b"Product updated" in edit_resp.data

    # Staff cannot delete products or manage users
    assert client.post(f"/products/{pid}/delete").status_code == 403
    assert client.get("/users").status_code == 403


def test_admin_can_create_and_update_team_roles(client, app):
    login_as(client, "admin", "admin123")
    create_resp = client.post(
        "/users",
        data={"username": "team_staff", "email": "t@example.com", "password": "password123", "role": "staff"},
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert b"team_staff" in create_resp.data

    with app.app_context():
        member = User.query.filter_by(username="team_staff").first()
        assert member.role == "staff"
        mid = member.id

    upd_resp = client.post(f"/users/{mid}/role", data={"role": "viewer"}, follow_redirects=True)
    assert upd_resp.status_code == 200
    with app.app_context():
        assert User.query.get(mid).role == "viewer"


def test_organization_data_isolation(client, app):
    with app.app_context():
        _, org2 = create_org_user("org2_admin", "secret123", role="admin", org_name="Beta Org")
        add_sample_product(sku="BETA-999", name="Beta Secret Item", org_id=org2.id)

    login_as(client, "admin", "admin123")
    page = client.get("/products")
    assert b"Beta Secret Item" not in page.data

    with app.app_context():
        beta_prod = Product.query.filter_by(sku="BETA-999").first()
        bpid = beta_prod.id

    edit_other = client.post(
        f"/products/{bpid}/edit",
        data={"name": "Hacked", "category": "X", "min_stock": 1, "unit_price": 1},
        follow_redirects=True,
    )
    assert b"Product not found" in edit_other.data
