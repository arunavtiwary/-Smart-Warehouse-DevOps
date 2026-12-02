import os
from flask import Flask
from .extensions import db, login_manager
from .routes import main
from .auth import auth
from .models import User, Product

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///warehouse_dev.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"

    app.register_blueprint(main)
    app.register_blueprint(auth)

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username="admin").first():
            User.create_admin("admin", os.getenv("ADMIN_PASSWORD", "admin123"))
        if Product.query.count() == 0:
            db.session.add_all([
                Product(name="Pine Wooden Pallet", sku="PAL-001", category="Packaging",
                        quantity=120, min_stock=20, unit_price=450.0),
                Product(name="Wooden Crate", sku="CRT-002", category="Packaging",
                        quantity=35, min_stock=10, unit_price=850.0),
                Product(name="Stretch Film Roll", sku="FIL-003", category="Material",
                        quantity=4, min_stock=8, unit_price=220.0),
            ])
            db.session.commit()
    return app
