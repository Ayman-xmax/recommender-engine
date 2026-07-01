#!/usr/bin/env python3
"""
Simple 5-minute example of the recommendation engine
Run with: python example.py
"""

from recommender import RecommendationEngine, Product, Purchase

def main():
    print("=" * 60)
    print("🎯 RECOMMENDATION ENGINE - 5 MINUTE EXAMPLE")
    print("=" * 60)
    
    # ============= STEP 1: Initialize =============
    print("\n1️⃣  Initializing recommendation engine...")
    engine = RecommendationEngine()
    print("✓ Engine ready\n")
    
    # ============= STEP 2: Add Products =============
    print("2️⃣  Adding products to catalog...")
    
    products = [
        Product("LAPTOP_001", "MacBook Pro", "Laptops", 1299.99, 
                {"performance": 0.95, "portability": 0.8, "price": 0.5}),
        Product("LAPTOP_002", "Dell XPS", "Laptops", 999.99, 
                {"performance": 0.9, "portability": 0.85, "price": 0.6}),
        Product("MOUSE_001", "Magic Mouse", "Accessories", 79.99, 
                {"precision": 0.95, "wireless": 1.0, "price": 0.7}),
        Product("KEYBOARD_001", "Magic Keyboard", "Accessories", 99.99, 
                {"ergonomic": 0.9, "wireless": 1.0, "price": 0.6}),
        Product("MONITOR_001", "LG 4K Monitor", "Monitors", 399.99, 
                {"resolution": 0.98, "color": 0.95, "size": 0.9}),
        Product("HEADPHONES_001", "AirPods Pro", "Audio", 249.99, 
                {"noise_cancel": 0.98, "battery": 0.9, "comfort": 0.95}),
        Product("USB_HUB", "USB-C Hub", "Accessories", 49.99, 
                {"functionality": 0.8, "compact": 0.95, "price": 0.9}),
    ]
    
    for product in products:
        engine.add_product(product)
        print(f"   ✓ Added: {product.name}")
    
    print(f"\n✅ Total products: {len(engine.products)}\n")
    
    # ============= STEP 3: Record Purchases =============
    print("3️⃣  Recording customer purchases...")
    
    purchases = [
        # Customer 1: Apple Enthusiast
        Purchase("CUST_001", "LAPTOP_001", 5.0),
        Purchase("CUST_001", "MOUSE_001", 5.0),
        Purchase("CUST_001", "KEYBOARD_001", 4.5),
        
        # Customer 2: Budget Conscious
        Purchase("CUST_002", "LAPTOP_002", 4.0),
        Purchase("CUST_002", "MOUSE_001", 3.5),
        Purchase("CUST_002", "USB_HUB", 4.0),
        
        # Customer 3: Content Creator
        Purchase("CUST_003", "LAPTOP_001", 4.5),
        Purchase("CUST_003", "MONITOR_001", 5.0),
        Purchase("CUST_003", "HEADPHONES_001", 5.0),
        
        # Customer 4: Gamer/Enthusiast
        Purchase("CUST_004", "LAPTOP_002", 4.5),
        Purchase("CUST_004", "MOUSE_001", 5.0),
        Purchase("CUST_004", "HEADPHONES_001", 4.5),
        
        # Customer 5: Minimalist
        Purchase("CUST_005", "LAPTOP_001", 3.5),
        Purchase("CUST_005", "USB_HUB", 4.5),
    ]
    
    for purchase in purchases:
        engine.record_purchase(purchase)
    
    print(f"   ✓ Recorded {len(purchases)} purchases")
    print(f"\n✅ Total purchases: {len(engine.purchases)}\n")
    
    # ============= STEP 4: Get Recommendations =============
    print("4️⃣  Generating recommendations...\n")
    
    test_customers = ["CUST_001", "CUST_002", "new_customer"]
    
    for customer_id in test_customers:
        print(f"\n{'─' * 60}")
        print(f"📊 Customer: {customer_id}")
        print('─' * 60)
        
        # Try different algorithms
        algorithms = [
            ("Hybrid (Best)", "hybrid"),
            ("Content-Based", "content_based"),
            ("SVD", "svd"),
        ]
        
        for algo_name, algo_code in algorithms:
            result = engine.recommend(customer_id, count=3, algorithm=algo_code)
            
            if not result.recommendations:
                # For new customers, use cold-start
                if customer_id == "new_customer":
                    result = engine.recommend(customer_id, count=3, algorithm="cold_start")
            
            print(f"\n🔹 {algo_name}:")
            if result.recommendations:
                for i, rec in enumerate(result.recommendations, 1):
                    print(f"   {i}. {rec.product_name}")
                    print(f"      Score: {rec.score:.3f} | Confidence: {rec.confidence:.1%}")
                    print(f"      Price: ${rec.price} | Reason: {rec.reason}")
            else:
                print(f"   (No recommendations available)")
    
    # ============= STEP 5: Stats & Health =============
    print(f"\n\n{'=' * 60}")
    print("📈 SYSTEM STATISTICS")
    print('=' * 60)
    
    stats = engine.get_stats()
    print(f"Total Products:      {stats['total_products']}")
    print(f"Total Purchases:     {stats['total_purchases']}")
    print(f"Total Customers:     {stats['total_customers']}")
    print(f"Categories:          {', '.join(stats['categories'])}")
    print(f"Avg Rating:          {stats['avg_rating']:.2f}/5.0")
    print(f"Health Check:        {'✅ Healthy' if engine.is_healthy() else '❌ No data'}")
    
    # ============= STEP 6: Save Model =============
    print(f"\n{'=' * 60}")
    print("💾 SAVING MODEL")
    print('=' * 60)
    
    engine.save("recommendation_model.json")
    print("✅ Model saved to: recommendation_model.json\n")
    
    # ============= STEP 7: Load Model =============
    print('=' * 60)
    print("📂 LOADING MODEL")
    print('=' * 60)
    
    engine2 = RecommendationEngine()
    engine2.load("recommendation_model.json")
    print(f"✅ Loaded {len(engine2.products)} products")
    print(f"✅ Loaded {len(engine2.purchases)} purchases\n")
    
    # ============= STEP 8: Real-world Usage =============
    print('=' * 60)
    print("🌐 REAL-WORLD USAGE EXAMPLES")
    print('=' * 60)
    
    # Example 1: Product page
    print("\n1️⃣  Product Page - Show recommendations:")
    customer_id = "CUST_001"
    result = engine.recommend(customer_id, count=4, algorithm="hybrid")
    print(f"   Customer {customer_id} might also like:")
    for rec in result.recommendations:
        print(f"   • {rec.product_name} (${rec.price})")
    
    # Example 2: New customer
    print("\n2️⃣  New Customer - Show popular products:")
    result = engine.recommend("new_user", count=4, algorithm="cold_start")
    print(f"   Popular products for new visitors:")
    for rec in result.recommendations:
        print(f"   • {rec.product_name} (${rec.price})")
    
    # Example 3: Record new purchase and update
    print("\n3️⃣  Record new purchase and get fresh recommendations:")
    new_purchase = Purchase("CUST_002", "MONITOR_001", 5.0)
    engine.record_purchase(new_purchase)
    print(f"   ✓ Recorded purchase: CUST_002 → MONITOR_001")
    
    result = engine.recommend("CUST_002", count=3, algorithm="hybrid")
    print(f"   Updated recommendations for CUST_002:")
    for rec in result.recommendations:
        print(f"   • {rec.product_name} (${rec.price})")
    
    # ============= STEP 9: Integration Examples =============
    print(f"\n\n{'=' * 60}")
    print("🔌 READY TO INTEGRATE!")
    print('=' * 60)
    print("""
Next step: Copy the recommender/ folder to your project:

FastAPI:
    from recommender import RecommendationEngine
    
    engine = RecommendationEngine()
    engine.load("recommendation_model.json")
    
    @app.get("/recommendations/{customer_id}")
    def get_recs(customer_id: str):
        return engine.recommend(customer_id).to_dict()

Django:
    from recommender import RecommendationEngine
    
    engine = RecommendationEngine()
    engine.load("recommendation_model.json")
    
    def product_detail(request, product_id):
        recommendations = engine.recommend(
            request.user.id, 
            count=8
        )
        return render(request, 'template.html', 
                     {'recommendations': recommendations})

Flask:
    from recommender import RecommendationEngine
    
    engine = RecommendationEngine()
    engine.load("recommendation_model.json")
    
    @app.route('/recommendations/<customer_id>')
    def get_recommendations(customer_id):
        result = engine.recommend(customer_id)
        return jsonify(result.to_dict())
""")
    
    print("✨ You're ready to ship! ✨\n")

if __name__ == "__main__":
    main()
