"""
ML Recommendation Engine - Framework Agnostic Library
Easy plug-and-play for any e-commerce project

Usage:
    from recommender import RecommendationEngine
    
    engine = RecommendationEngine()
    engine.add_product(product_id, name, category, price, features)
    engine.record_purchase(customer_id, product_id, rating)
    recommendations = engine.recommend(customer_id, count=5)
"""

from .engine import RecommendationEngine
from .data_models import Product, Purchase, Recommendation

__version__ = "1.0.0"
__all__ = ["RecommendationEngine", "Product", "Purchase", "Recommendation"]
