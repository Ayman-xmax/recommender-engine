"""
FRAMEWORK INTEGRATION EXAMPLES
Shows how to use the recommendation engine with different frameworks
"""

# ============= FASTAPI INTEGRATION =============
"""
File: fastapi_app.py
Run with: uvicorn fastapi_app:app --reload
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from recommender import RecommendationEngine, Product, Purchase

app = FastAPI(title="Recommendation API")
engine = RecommendationEngine()

# Load data (optional)
# engine.load("data.json")

class ProductRequest(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    features: dict = {}

class PurchaseRequest(BaseModel):
    customer_id: str
    product_id: str
    rating: float = 1.0

@app.post("/products")
async def add_product(data: ProductRequest):
    product = Product(**data.dict())
    engine.add_product(product)
    return {"status": "success", "product_id": product.product_id}

@app.post("/purchases")
async def record_purchase(data: PurchaseRequest):
    purchase = Purchase(**data.dict())
    engine.record_purchase(purchase)
    return {"status": "success"}

@app.get("/recommend/{customer_id}")
async def get_recommendations(
    customer_id: str,
    count: int = 5,
    algorithm: str = "hybrid"
):
    result = engine.recommend(customer_id, count=count, algorithm=algorithm)
    return result.to_dict()

@app.get("/stats")
async def get_stats():
    return engine.get_stats()

@app.post("/save")
async def save_engine(filepath: str = "engine.json"):
    engine.save(filepath)
    return {"status": "success", "filepath": filepath}


# ============= DJANGO INTEGRATION =============
"""
File: django_views.py
Add to your Django app views
"""

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
from recommender import RecommendationEngine, Product, Purchase

# Initialize engine (preferably in Django signal or middleware)
engine = RecommendationEngine()

@csrf_exempt
@require_http_methods(["GET"])
def get_recommendations(request, customer_id):
    """GET /api/recommendations/<customer_id>/"""
    count = int(request.GET.get('count', 5))
    algorithm = request.GET.get('algorithm', 'hybrid')
    
    try:
        result = engine.recommend(customer_id, count=count, algorithm=algorithm)
        return JsonResponse(result.to_dict())
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@csrf_exempt
@require_http_methods(["POST"])
def record_purchase(request):
    """POST /api/purchases/"""
    try:
        data = json.loads(request.body)
        purchase = Purchase(**data)
        engine.record_purchase(purchase)
        return JsonResponse({'status': 'success'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@csrf_exempt
@require_http_methods(["POST"])
def add_product(request):
    """POST /api/products/"""
    try:
        data = json.loads(request.body)
        product = Product(**data)
        engine.add_product(product)
        return JsonResponse({'status': 'success', 'product_id': product.product_id})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

# Django URLs
"""
File: urls.py
"""
from django.urls import path
from . import views

urlpatterns = [
    path('api/recommendations/<str:customer_id>/', views.get_recommendations),
    path('api/purchases/', views.record_purchase),
    path('api/products/', views.add_product),
]


# ============= FLASK INTEGRATION =============
"""
File: flask_app.py
Run with: python flask_app.py
"""

from flask import Flask, request, jsonify
from recommender import RecommendationEngine, Product, Purchase

app = Flask(__name__)
engine = RecommendationEngine()

@app.route('/api/products', methods=['POST'])
def add_product():
    try:
        data = request.get_json()
        product = Product(**data)
        engine.add_product(product)
        return jsonify({'status': 'success', 'product_id': product.product_id})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/purchases', methods=['POST'])
def record_purchase():
    try:
        data = request.get_json()
        purchase = Purchase(**data)
        engine.record_purchase(purchase)
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/recommendations/<customer_id>', methods=['GET'])
def get_recommendations(customer_id):
    try:
        count = request.args.get('count', 5, type=int)
        algorithm = request.args.get('algorithm', 'hybrid')
        
        result = engine.recommend(customer_id, count=count, algorithm=algorithm)
        return jsonify(result.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/stats', methods=['GET'])
def get_stats():
    return jsonify(engine.get_stats())

if __name__ == '__main__':
    app.run(debug=True)


# ============= PLAIN PYTHON (NO FRAMEWORK) =============
"""
File: standalone_example.py
Direct usage without any framework
"""

from recommender import RecommendationEngine, Product, Purchase

def main():
    # Initialize
    engine = RecommendationEngine()
    
    # Add products
    products = [
        Product("P001", "Laptop", "Electronics", 999, {"performance": 0.9}),
        Product("P002", "Mouse", "Electronics", 25, {"performance": 0.6}),
        Product("P003", "Book", "Books", 40, {"complexity": 0.5}),
    ]
    
    for product in products:
        engine.add_product(product)
    
    # Record purchases
    purchases = [
        Purchase("C001", "P001", 5.0),
        Purchase("C001", "P002", 4.0),
        Purchase("C002", "P003", 4.5),
    ]
    
    for purchase in purchases:
        engine.record_purchase(purchase)
    
    # Get recommendations
    result = engine.recommend("C001", count=3)
    
    # Use the result
    print(f"Recommendations for {result.customer_id}:")
    for rec in result.recommendations:
        print(f"  - {rec.product_name}: {rec.score:.3f}")
    
    # Save for later
    engine.save("engine_data.json")
    
    # Load later
    engine2 = RecommendationEngine()
    engine2.load("engine_data.json")
    
    print(f"\nEngine stats: {engine.get_stats()}")

if __name__ == '__main__':
    main()


# ============= DJANGO MANAGEMENT COMMAND =============
"""
File: management/commands/load_recommendations.py
Usage: python manage.py load_recommendations
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from shop.models import Product, Order, OrderItem
from recommender import RecommendationEngine, Product as RecProduct, Purchase

class Command(BaseCommand):
    help = 'Load e-commerce data into recommendation engine'
    
    def handle(self, *args, **options):
        engine = RecommendationEngine()
        
        # Load products
        for product in Product.objects.all():
            rec_product = RecProduct(
                product_id=str(product.id),
                name=product.name,
                category=product.category,
                price=float(product.price),
                features={
                    'rating': float(product.rating or 0),
                    'popularity': float(product.views / 1000 if product.views else 0)
                }
            )
            engine.add_product(rec_product)
        
        # Load purchases
        for order in Order.objects.all():
            for item in order.items.all():
                purchase = Purchase(
                    customer_id=str(order.customer.id),
                    product_id=str(item.product.id),
                    rating=float(item.rating or 1.0),
                    timestamp=int(order.created_at.timestamp())
                )
                engine.record_purchase(purchase)
        
        # Save
        engine.save("recommendations.json")
        self.stdout.write(self.style.SUCCESS('Recommendations loaded successfully'))


# ============= CLASS-BASED SERVICE (For Dependency Injection) =============
"""
File: recommendation_service.py
Use with any framework using dependency injection
"""

from typing import List, Optional
from recommender import RecommendationEngine, Product, Purchase, Recommendation

class RecommendationService:
    """Service wrapper for dependency injection"""
    
    def __init__(self, engine: Optional[RecommendationEngine] = None):
        self.engine = engine or RecommendationEngine()
    
    def add_product(self, product_id: str, name: str, category: str, price: float, features: dict = None):
        product = Product(product_id, name, category, price, features or {})
        self.engine.add_product(product)
    
    def record_purchase(self, customer_id: str, product_id: str, rating: float = 1.0):
        purchase = Purchase(customer_id, product_id, rating)
        self.engine.record_purchase(purchase)
    
    def get_recommendations(self, customer_id: str, count: int = 5) -> List[dict]:
        result = self.engine.recommend(customer_id, count=count)
        return [r.to_dict() for r in result.recommendations]
    
    def get_stats(self) -> dict:
        return self.engine.get_stats()

# Usage in FastAPI with DI
from fastapi import Depends

def get_recommendation_service() -> RecommendationService:
    return RecommendationService()

@app.get("/recommendations/{customer_id}")
async def get_recs(
    customer_id: str,
    service: RecommendationService = Depends(get_recommendation_service)
):
    return {'recommendations': service.get_recommendations(customer_id)}
