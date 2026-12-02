from .extensions import db
from .models import Product, StockTransaction

class InventoryService:
    """Business logic for warehouse inventory operations."""

    @staticmethod
    def record_movement(product_id, movement_type, quantity, note=""):
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if movement_type not in ("IN", "OUT"):
            raise ValueError("Movement must be IN or OUT.")

        product = db.session.get(Product, product_id)
        if product is None:
            raise ValueError("Product does not exist.")
        if movement_type == "OUT" and product.quantity < quantity:
            raise ValueError("Insufficient stock for this stock-out.")

        product.quantity += quantity if movement_type == "IN" else -quantity
        transaction = StockTransaction(
            product_id=product.id,
            transaction_type=movement_type,
            quantity=quantity,
            note=note
        )
        db.session.add(transaction)
        db.session.commit()
        return product, transaction

    @staticmethod
    def low_stock_products():
        return Product.query.filter(Product.quantity <= Product.min_stock).all()
