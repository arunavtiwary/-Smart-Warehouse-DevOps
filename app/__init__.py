import os
import secrets
from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix
from .extensions import db, login_manager, migrate, csrf, limiter
from .routes import main
from .auth import auth
from .api import api
from .models import Organization, Product, PurchaseOrder, StockTransaction, Supplier, User


def seed_initial_data():
    """Idempotently seed the default organization, admin user, and sample products."""
    default_org = Organization.query.filter_by(name="Default Warehouse").first()
    if not default_org:
        default_org = Organization(name="Default Warehouse")
        db.session.add(default_org)
        db.session.flush()

    admin = User.query.filter_by(username="admin").first()
    if not admin:
        admin = User(
            username="admin",
            role="admin",
            organization_id=default_org.id,
            api_token=secrets.token_hex(24),
        )
        admin.set_password(os.getenv("ADMIN_PASSWORD", "admin123"))
        db.session.add(admin)
    else:
        admin.role = "admin"
        if admin.organization_id is None:
            admin.organization_id = default_org.id
        if not admin.api_token:
            admin.api_token = secrets.token_hex(24)

    # Backfill any orphaned records created before organizations existed
    Product.query.filter(Product.organization_id.is_(None)).update({"organization_id": default_org.id})
    Supplier.query.filter(Supplier.organization_id.is_(None)).update({"organization_id": default_org.id})
    StockTransaction.query.filter(StockTransaction.organization_id.is_(None)).update(
        {"organization_id": default_org.id}
    )
    PurchaseOrder.query.filter(PurchaseOrder.organization_id.is_(None)).update(
        {"organization_id": default_org.id}
    )

    if Product.query.count() == 0:
        db.session.add_all([
            Product(
                name="Pine Wooden Pallet",
                sku="PAL-001",
                category="Packaging",
                quantity=120,
                min_stock=20,
                unit_price=450.0,
                organization_id=default_org.id,
            ),
            Product(
                name="Wooden Crate",
                sku="CRT-002",
                category="Packaging",
                quantity=35,
                min_stock=10,
                unit_price=850.0,
                organization_id=default_org.id,
            ),
            Product(
                name="Stretch Film Roll",
                sku="FIL-003",
                category="Material",
                quantity=4,
                min_stock=8,
                unit_price=220.0,
                organization_id=default_org.id,
            ),
        ])

    db.session.commit()


def create_app(test_config=None):
    app = Flask(__name__)
    secure_cookies = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///warehouse_dev.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={
            "pool_pre_ping": True,
            "pool_recycle": 280,
        },
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=secure_cookies,
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_SECURE=secure_cookies,
        UPLOAD_FOLDER=os.path.join(app.instance_path, "uploads"),
        MAX_CONTENT_LENGTH=10 * 1024 * 1024,
        RATELIMIT_HEADERS_ENABLED=True,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "error"
    csrf.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(api)
    csrf.exempt(api)

    @app.cli.command("seed")
    def seed_command():
        """Seed initial admin user, default organization, and sample products."""
        seed_initial_data()
        print("Database seeded.")

    @app.errorhandler(429)
    def rate_limit_exceeded(exc):
        return render_template("login.html", rate_limit_error=True), 429

    return app
