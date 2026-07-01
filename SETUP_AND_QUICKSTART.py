"""
REQUIREMENTS.txt
Install all dependencies with: pip install -r requirements.txt
"""

fastapi==0.104.1
uvicorn==0.24.0
scikit-learn==1.3.2
pandas==2.1.4
numpy==1.26.3
pydantic==2.5.3

# Optional but recommended for production:
# redis==5.0.1              # For distributed caching
# python-multipart==0.0.6   # For file uploads
# python-dotenv==1.0.0      # For .env file support
# gunicorn==21.2.0          # Production WSGI server


---

"""
SETUP.sh - Quick Setup Script
Run with: chmod +x setup.sh && ./setup.sh
"""

#!/bin/bash

echo "🚀 Setting up ML Recommendation System"
echo "======================================"

# Check Python version
echo "✓ Checking Python version..."
python3 --version

# Create virtual environment
echo "✓ Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "✓ Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Run example/test
echo "✓ Testing the system..."
python3 recommendation_system.py

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Start the API: python3 fastapi_recommendation_api.py"
echo "3. Open browser: http://localhost:8000/docs"
echo ""


---

"""
QUICK_START.py - Example Usage Script
Shows how to use the recommendation system immediately
"""

#!/usr/bin/env python3
"""
Quick Start Guide for Recommendation System
Copy and modify this for your own data
"""

from recommendation_system import RecommendationSystem, Product, PurchaseRecord
import json

# Initialize the system
print("🎯 Initializing Recommendation System...\n")
system = RecommendationSystem()

# ============= STEP 1: Add Products =============
print("Step 1️⃣ Adding products to catalog...")

products = [
    {
        "product_id": "LAPTOP_001",
        "name": "Premium Laptop Pro",
        "category": "Electronics",
        "price": 1299.99,
        "features": {
            "performance": 0.95,
            "portability": 0.8,
            "battery": 0.85,
            "display": 0.9
        }
    },
    {
        "product_id": "LAPTOP_002",
        "name": "Budget Laptop Lite",
        "category": "Electronics",
        "price": 499.99,
        "features": {
            "performance": 0.6,
            "portability": 0.85,
            "battery": 0.7,
            "display": 0.65
        }
    },
    {
        "product_id": "MOUSE_001",
        "name": "Wireless Gaming Mouse",
        "category": "Accessories",
        "price": 79.99,
        "features": {
            "precision": 0.95,
            "responsiveness": 0.9,
            "comfort": 0.85,
            "customization": 0.8
        }
    },
    {
        "product_id": "KEYBOARD_001",
        "name": "Mechanical Keyboard RGB",
        "category": "Accessories",
        "price": 129.99,
        "features": {
            "tactile_feedback": 0.95,
            "build_quality": 0.9,
            "customization": 0.85,
            "noise_level": 0.6
        }
    },
    {
        "product_id": "MONITOR_001",
        "name": "4K Ultra Monitor",
        "category": "Electronics",
        "price": 599.99,
        "features": {
            "resolution": 0.98,
            "color_accuracy": 0.95,
            "refresh_rate": 0.85,
            "size": 0.9
        }
    },
    {
        "product_id": "HEADPHONES_001",
        "name": "Noise Cancelling Headphones",
        "category": "Accessories",
        "price": 349.99,
        "features": {
            "sound_quality": 0.95,
            "noise_cancellation": 0.98,
            "comfort": 0.9,
            "battery_life": 0.85
        }
    },
    {
        "product_id": "BOOK_001",
        "name": "Machine Learning Guide",
        "category": "Books",
        "price": 49.99,
        "features": {
            "comprehensiveness": 0.85,
            "clarity": 0.8,
            "practical_examples": 0.9,
            "updates": 0.6
        }
    },
    {
        "product_id": "BOOK_002",
        "name": "Python for Data Science",
        "category": "Books",
        "price": 59.99,
        "features": {
            "comprehensiveness": 0.9,
            "clarity": 0.85,
            "practical_examples": 0.95,
            "updates": 0.7
        }
    }
]

for prod in products:
    product = Product(
        product_id=prod["product_id"],
        name=prod["name"],
        category=prod["category"],
        price=prod["price"],
        features=prod["features"]
    )
    system.add_product(product)
    print(f"  ✓ Added: {prod['name']}")

print(f"\n✅ Total products: {len(system.products)}\n")


# ============= STEP 2: Add Purchase History =============
print("Step 2️⃣ Recording customer purchases...")

purchases = [
    # Customer 1: Tech Enthusiast
    ("CUST_001", "LAPTOP_001", 5.0),
    ("CUST_001", "MOUSE_001", 5.0),
    ("CUST_001", "KEYBOARD_001", 4.5),
    ("CUST_001", "MONITOR_001", 5.0),
    
    # Customer 2: Budget Conscious
    ("CUST_002", "LAPTOP_002", 4.0),
    ("CUST_002", "MOUSE_001", 3.5),
    ("CUST_002", "BOOK_001", 4.5),
    
    # Customer 3: Content Creator
    ("CUST_003", "LAPTOP_001", 4.5),
    ("CUST_003", "MONITOR_001", 5.0),
    ("CUST_003", "HEADPHONES_001", 5.0),
    
    # Customer 4: Reader/Learner
    ("CUST_004", "BOOK_001", 5.0),
    ("CUST_004", "BOOK_002", 4.5),
    ("CUST_004", "LAPTOP_002", 3.5),
    
    # Customer 5: Gaming Enthusiast
    ("CUST_005", "LAPTOP_001", 4.5),
    ("CUST_005", "MOUSE_001", 5.0),
    ("CUST_005", "KEYBOARD_001", 5.0),
    ("CUST_005", "HEADPHONES_001", 4.5),
]

for customer_id, product_id, rating in purchases:
    purchase = PurchaseRecord(
        customer_id=customer_id,
        product_id=product_id,
        rating=rating,
        timestamp=0
    )
    system.add_purchase(purchase)
    print(f"  ✓ {customer_id} purchased {product_id} (Rating: {rating})")

print(f"\n✅ Total purchases: {len(system.purchases)}\n")


# ============= STEP 3: Build Recommendation System =============
print("Step 3️⃣ Building customer-item matrix...")
system.build_customer_item_matrix()
print("✅ Matrix ready for recommendations\n")


# ============= STEP 4: Get Recommendations =============
print("Step 4️⃣ Generating recommendations...\n")

test_customer = "CUST_001"
print(f"📊 Recommendations for {test_customer}:\n")

# Test each algorithm
algorithms = [
    ("Hybrid (Recommended)", lambda: system.hybrid_recommendation(test_customer, 3)),
    ("User-Based CF", lambda: system.collaborative_filtering_user_based(test_customer, 3)),
    ("SVD-Based CF", lambda: system.collaborative_filtering_svd(test_customer, 3)),
    ("Content-Based", lambda: system.content_based_filtering(test_customer, 3)),
]

for algo_name, algo_func in algorithms:
    print(f"\n🔹 {algo_name}:")
    recs = algo_func()
    for product_id, score in recs:
        product = system.products[product_id]
        print(f"   • {product.name}")
        print(f"     Score: {score:.3f} | Price: ${product.price}")


# ============= STEP 5: Cold Start =============
print("\n\n🆕 Cold-Start Recommendations (for new users):\n")

cold_recs = system.cold_start_recommendation(n_recommendations=4)
print("Top Popular Products:")
for product_id, score in cold_recs:
    product = system.products[product_id]
    print(f"   • {product.name} (Score: {score:.2f})")


# ============= STEP 6: Save Model =============
print("\n\n💾 Saving trained model...")
system.save("my_recommendation_model.json")
print("✅ Model saved to: my_recommendation_model.json")


# ============= STEP 7: Load Model =============
print("\n📂 Loading model back...")
system2 = RecommendationSystem()
system2.load("my_recommendation_model.json")
print(f"✅ Loaded {len(system2.products)} products and {len(system2.purchases)} purchases")


# ============= API USAGE EXAMPLE =============
print("\n\n" + "="*60)
print("🌐 TO USE VIA API:")
print("="*60)
print("""
1. Start the API server:
   $ python3 fastapi_recommendation_api.py

2. In another terminal, test endpoints:
   
   # Get recommendations for customer
   $ curl http://localhost:8000/recommend/hybrid/CUST_001?n=5
   
   # Record a new purchase
   $ curl -X POST http://localhost:8000/purchases/add \\
     -H "Content-Type: application/json" \\
     -d '{
       "customer_id": "CUST_001",
       "product_id": "HEADPHONES_001",
       "rating": 5.0
     }'
   
   # View API documentation
   Open: http://localhost:8000/docs

3. Integrate with Laravel:
   
   # In your controller:
   $recommendations = $recommendationService->getHybridRecommendations(
       auth()->id(),
       limit: 8
   );
""")

print("\n✨ Setup complete! You now have a working recommendation system.")
