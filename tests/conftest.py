import tempfile
import pytest
from app import create_app, seed_initial_data
from app.extensions import db, limiter
from app.models import Organization, Product, User


@pytest.fixture()
def app():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
            "RATELIMIT_ENABLED": False,
            "UPLOAD_FOLDER": tmpdir,
        })
        with test_app.app_context():
            db.create_all()
            seed_initial_data()
            yield test_app
            db.session.remove()
            db.drop_all()


@pytest.fixture()
def csrf_app():
    with tempfile.TemporaryDirectory() as tmpdir:
        test_app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": True,
            "RATELIMIT_ENABLED": True,
            "UPLOAD_FOLDER": tmpdir,
        })
        with test_app.app_context():
            limiter.reset()
            db.create_all()
            seed_initial_data()
            yield test_app
            db.session.remove()
            db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def create_org_user(username, password, role="staff", org_name="Default Warehouse"):
    org = Organization.query.filter_by(name=org_name).first()
    if not org:
        org = Organization(name=org_name)
        db.session.add(org)
        db.session.flush()
    user = User(username=username, role=role, organization_id=org.id)
    user.set_password(password)
    user.ensure_api_token()
    db.session.add(user)
    db.session.commit()
    return user, org


def add_sample_product(sku="TEST-1", name="Test Pallet", quantity=10, min_stock=3, org_id=1):
    p = Product(
        name=name,
        sku=sku,
        category="Packaging",
        quantity=quantity,
        min_stock=min_stock,
        unit_price=100.0,
        organization_id=org_id,
    )
    db.session.add(p)
    db.session.commit()
    return p
