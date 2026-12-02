import pytest
from app import create_app
from app.extensions import db
from app.models import Product
from app.services import InventoryService

@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.drop_all()
        db.create_all()
        p = Product(name="Test Pallet", sku="TEST-1", quantity=10, min_stock=3, unit_price=100)
        db.session.add(p)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()

def test_stock_in_updates_quantity(app):
    with app.app_context():
        p = Product.query.filter_by(sku="TEST-1").first()
        updated, _ = InventoryService.record_movement(p.id, "IN", 5)
        assert updated.quantity == 15

def test_stock_out_updates_quantity(app):
    with app.app_context():
        p = Product.query.filter_by(sku="TEST-1").first()
        updated, _ = InventoryService.record_movement(p.id, "OUT", 4)
        assert updated.quantity == 6

def test_prevents_negative_stock(app):
    with app.app_context():
        p = Product.query.filter_by(sku="TEST-1").first()
        with pytest.raises(ValueError):
            InventoryService.record_movement(p.id, "OUT", 20)
        assert p.quantity == 10
