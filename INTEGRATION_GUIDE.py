"""
QUICK INTEGRATION GUIDE
How to use the recommendation engine in your projects
"""

# ============= PROJECT STRUCTURE =============

"""
Your E-commerce Project:

my_ecommerce_project/
├── recommender/                    # Copy the entire recommender folder here
│   ├── __init__.py
│   ├── engine.py
│   ├── data_models.py
│   ├── examples.py
│   ├── README.md
│   └── requirements.txt
├── api/
│   ├── views.py
│   ├── urls.py
│   └── models.py
├── manage.py                       # (if Django)
└── requirements.txt

Then just: from recommender import RecommendationEngine
"""


# ============= METHOD 1: FASTAPI (5 minutes) =============

"""
File: main.py
Run: uvicorn main:app --reload
"""

from fastapi import FastAPI
from pydantic import BaseModel
from recommender import RecommendationEngine, Product, Purchase

app = FastAPI()
engine = RecommendationEngine()

# Load existing data if available
# engine.load("model.json")

class ProductInput(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    features: dict = {}

class PurchaseInput(BaseModel):
    customer_id: str
    product_id: str
    rating: float = 1.0

@app.post("/products")
def add_product(data: ProductInput):
    engine.add_product(Product(**data.dict()))
    return {"status": "ok"}

@app.post("/purchases")
def add_purchase(data: PurchaseInput):
    engine.record_purchase(Purchase(**data.dict()))
    return {"status": "ok"}

@app.get("/recommendations/{customer_id}")
def get_recommendations(customer_id: str, count: int = 5, algorithm: str = "hybrid"):
    result = engine.recommend(customer_id, count=count, algorithm=algorithm)
    return result.to_dict()

@app.get("/stats")
def get_stats():
    return engine.get_stats()

# Test with:
# curl http://localhost:8000/stats
# curl http://localhost:8000/recommendations/C001?count=5


# ============= METHOD 2: DJANGO (5 minutes) =============

"""
File: app/views.py
"""

import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from recommender import RecommendationEngine, Product, Purchase

# Initialize at app level
engine = RecommendationEngine()
# engine.load("model.json")  # Load existing data

@csrf_exempt
@require_http_methods(["GET"])
def get_recommendations(request, customer_id):
    """GET /api/recommendations/<customer_id>/"""
    count = int(request.GET.get('count', 5))
    algorithm = request.GET.get('algorithm', 'hybrid')
    
    result = engine.recommend(customer_id, count=count, algorithm=algorithm)
    return JsonResponse(result.to_dict())

@csrf_exempt
@require_http_methods(["POST"])
def record_purchase(request):
    """POST /api/purchases/"""
    data = json.loads(request.body)
    engine.record_purchase(Purchase(**data))
    return JsonResponse({'status': 'ok'})

@csrf_exempt
@require_http_methods(["POST"])
def add_product(request):
    """POST /api/products/"""
    data = json.loads(request.body)
    engine.add_product(Product(**data))
    return JsonResponse({'status': 'ok'})

# File: app/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('api/recommendations/<str:customer_id>/', views.get_recommendations),
    path('api/purchases/', views.record_purchase),
    path('api/products/', views.add_product),
]

# In your view.py, get recommendations for template:
from django.shortcuts import render
from recommender import RecommendationEngine

engine = RecommendationEngine()

def product_detail(request, product_id):
    product = Product.objects.get(id=product_id)
    
    if request.user.is_authenticated:
        result = engine.recommend(str(request.user.id), count=8)
        recommendations = [r.to_dict() for r in result.recommendations]
    else:
        result = engine.recommend("guest", algorithm="cold_start", count=8)
        recommendations = [r.to_dict() for r in result.recommendations]
    
    return render(request, 'product.html', {
        'product': product,
        'recommendations': recommendations
    })


# ============= METHOD 3: FLASK (5 minutes) =============

"""
File: app.py
Run: python app.py
"""

from flask import Flask, request, jsonify
from recommender import RecommendationEngine, Product, Purchase

app = Flask(__name__)
engine = RecommendationEngine()
# engine.load("model.json")

@app.route('/api/products', methods=['POST'])
def add_product():
    data = request.get_json()
    engine.add_product(Product(**data))
    return jsonify({'status': 'ok'})

@app.route('/api/purchases', methods=['POST'])
def add_purchase():
    data = request.get_json()
    engine.record_purchase(Purchase(**data))
    return jsonify({'status': 'ok'})

@app.route('/api/recommendations/<customer_id>', methods=['GET'])
def get_recommendations(customer_id):
    count = request.args.get('count', 5, type=int)
    algorithm = request.args.get('algorithm', 'hybrid')
    
    result = engine.recommend(customer_id, count=count, algorithm=algorithm)
    return jsonify(result.to_dict())

@app.route('/api/stats', methods=['GET'])
def stats():
    return jsonify(engine.get_stats())

if __name__ == '__main__':
    app.run(debug=True)


# ============= METHOD 4: SYNC WITH DATABASE =============

"""
Auto-sync with your database (Django ORM example)
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from recommender import RecommendationEngine, Product, Purchase
from myapp.models import Product as DBProduct, Order, OrderItem

engine = RecommendationEngine()

# Auto-sync new products
@receiver(post_save, sender=DBProduct)
def sync_product(sender, instance, created, **kwargs):
    if created:
        engine.add_product(Product(
            product_id=str(instance.id),
            name=instance.name,
            category=instance.category,
            price=float(instance.price),
            features={
                'rating': float(instance.rating or 0),
                'popularity': float(instance.views / 1000 if instance.views else 0)
            }
        ))

# Auto-sync new orders
@receiver(post_save, sender=Order)
def sync_order(sender, instance, created, **kwargs):
    if created:
        for item in instance.items.all():
            engine.record_purchase(Purchase(
                customer_id=str(instance.customer.id),
                product_id=str(item.product.id),
                rating=5.0  # Implicit feedback (purchased = liked)
            ))


# ============= METHOD 5: BATCH IMPORT =============

"""
Import historical data from CSV/Database
"""

import csv
from recommender import RecommendationEngine, Product, Purchase

def import_data():
    engine = RecommendationEngine()
    
    # Import products
    products = []
    with open('products.csv') as f:
        reader = csv.DictReader(f)
        for row in reader:
            products.append(Product(
                product_id=row['id'],
                name=row['name'],
                category=row['category'],
                price=float(row['price']),
                features={'rating': float(row.get('rating', 0))}
            ))
    
    engine.add_products_batch(products)
    print(f"Imported {len(products)} products")
    
    # Import purchases
    purchases = []
    with open('purchases.csv') as f:
        reader = csv.DictReader(f)
        for row in reader:
            purchases.append(Purchase(
                customer_id=row['customer_id'],
                product_id=row['product_id'],
                rating=float(row.get('rating', 1.0))
            ))
    
    engine.record_purchases_batch(purchases)
    print(f"Imported {len(purchases)} purchases")
    
    # Save
    engine.save("engine.json")
    print("Engine saved")

if __name__ == '__main__':
    import_data()


# ============= METHOD 6: TEMPLATE INTEGRATION =============

"""
Django Template - Show recommendations in frontend
"""

# File: templates/product.html

{% load static %}

<div class="recommendations-section">
    <h2>You Might Also Like</h2>
    
    <div class="products-grid">
        {% for rec in recommendations %}
            <div class="product-card">
                <h3>{{ rec.product_name }}</h3>
                <p class="price">${{ rec.price }}</p>
                <p class="reason">{{ rec.reason }}</p>
                <div class="confidence-bar">
                    <div style="width: {{ rec.confidence }}%"></div>
                </div>
                <a href="{% url 'product_detail' rec.product_id %}" class="btn">View</a>
            </div>
        {% empty %}
            <p>No recommendations available yet</p>
        {% endfor %}
    </div>
</div>

<script>
// Fetch via AJAX if you prefer
fetch('/api/recommendations/{{ user.id }}/?count=8')
    .then(response => response.json())
    .then(data => {
        console.log('Recommendations:', data.recommendations);
        // Update DOM with results
    });
</script>


# ============= METHOD 7: STANDALONE (NO FRAMEWORK) =============

"""
Use directly in your Python code without any framework
"""

from recommender import RecommendationEngine, Product, Purchase

# Initialize
engine = RecommendationEngine()

# Add data
engine.add_product(Product("P1", "Laptop", "Electronics", 999, {}))
engine.record_purchase(Purchase("C1", "P1", 5.0))

# Get recommendations
result = engine.recommend("C1", count=5)

# Use directly
for rec in result.recommendations:
    print(f"{rec.product_name} - {rec.score:.3f}")


# ============= METHOD 8: BACKGROUND JOB (BATCH SYNC) =============

"""
Celery task for periodic syncing with database
"""

from celery import shared_task
from recommender import RecommendationEngine, Product, Purchase
from myapp.models import Product as DBProduct, Order

@shared_task
def sync_recommendations():
    """Run hourly to keep recommendations fresh"""
    engine = RecommendationEngine()
    
    # Load products
    products = []
    for db_product in DBProduct.objects.all():
        products.append(Product(
            product_id=str(db_product.id),
            name=db_product.name,
            category=db_product.category,
            price=float(db_product.price),
            features={'rating': float(db_product.rating or 0)}
        ))
    
    engine.add_products_batch(products)
    
    # Load recent orders
    purchases = []
    for order in Order.objects.filter(created_at__gte=timezone.now() - timedelta(hours=1)):
        for item in order.items.all():
            purchases.append(Purchase(
                customer_id=str(order.customer.id),
                product_id=str(item.product.id),
                rating=float(item.rating or 1.0)
            ))
    
    engine.record_purchases_batch(purchases)
    
    # Save
    engine.save("engine_latest.json")

# Schedule in settings.py:
# CELERY_BEAT_SCHEDULE = {
#     'sync-recommendations': {
#         'task': 'myapp.tasks.sync_recommendations',
#         'schedule': crontab(minute=0),  # Every hour
#     },
# }


# ============= USAGE CHECKLIST =============

"""
✅ Integration Checklist:

1. Copy recommender/ folder to your project
2. Install: pip install -r recommender/requirements.txt
3. Import: from recommender import RecommendationEngine
4. Create engine instance: engine = RecommendationEngine()
5. Add data:
   - engine.add_product(Product(...))
   - engine.record_purchase(Purchase(...))
6. Get recommendations:
   - result = engine.recommend(customer_id)
7. Optional: Save/Load
   - engine.save("model.json")
   - engine.load("model.json")
8. Optional: Expose via API (FastAPI/Django/Flask)
9. Optional: Sync with database via signals/tasks
10. Deploy and monitor

That's it! You're done! 🎉
"""
