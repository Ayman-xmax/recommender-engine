# ML Product Recommendation System

A production-ready, multi-algorithm recommendation engine that learns from customer purchase history. Supports collaborative filtering, content-based filtering, hybrid ensemble, and cold-start scenarios.

## 🎯 Features

- **4 Recommendation Algorithms**
  - User-Based Collaborative Filtering
  - SVD-Based Collaborative Filtering (Matrix Factorization)
  - Content-Based Filtering
  - Hybrid Ensemble (weighted combination)
  
- **Cold-Start Solutions** for new users/products
- **Production APIs** via FastAPI with caching
- **Laravel Integration** ready-to-use service class
- **Model Persistence** (save/load trained models)
- **Multi-tenant Support** for multiple customer/product catalogs
- **Performance Optimized** with caching and async operations

---

## 📦 Installation

### Requirements
```bash
Python 3.8+
pip install fastapi uvicorn scikit-learn pandas numpy
```

### Quick Start
```bash
# 1. Clone/download the recommendation system files
# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the API server
python fastapi_recommendation_api.py
# Server runs on http://localhost:8000

# 4. Access the docs
# Interactive API docs: http://localhost:8000/docs
# Alternative docs: http://localhost:8000/redoc
```

---

## 🔧 How It Works

### 1. **User-Based Collaborative Filtering**
Finds customers with similar purchase patterns, recommends products they liked.

**Pros:**
- Captures complex user preferences
- Effective for diverse catalogs
- Works with implicit feedback

**Cons:**
- Cold-start problem (new users)
- Requires many users to be effective

**When to use:** Mature e-commerce with large user base

**Example:**
```
Customer A bought: Laptop, Mouse, Keyboard
Customer B bought: Laptop, Mouse, Monitor

→ Recommend Monitor to Customer A
```

---

### 2. **SVD-Based Collaborative Filtering (Matrix Factorization)**
Decomposes customer-item rating matrix into latent factors.

**Pros:**
- Scalable to millions of users/items
- Discovers hidden patterns
- Handles sparse data well
- Fast inference

**Cons:**
- Black-box (less interpretable)
- Needs tuning of factors parameter
- Cold-start still applies

**When to use:** Large-scale systems, sparse data

**Example Code:**
```python
recs = system.collaborative_filtering_svd(
    customer_id="C001",
    n_recommendations=5,
    n_factors=20  # Latent dimensions
)
```

---

### 3. **Content-Based Filtering**
Recommends products similar to what customer already bought.

**Pros:**
- Works for new products (no purchase history needed)
- Interpretable (based on product features)
- No cold-start for items
- Deterministic

**Cons:**
- Limited discovery (similar to existing purchases)
- Requires good product features
- Can create filter bubbles

**When to use:** Specialized catalogs, new product launches

**Example:**
```
Customer bought: "Gaming Laptop" (features: high_performance, 17_inch)
→ Recommend: "Gaming Mouse" (features: high_performance, gaming_optimized)
```

---

### 4. **Hybrid Ensemble (Recommended)**
Combines all algorithms with configurable weights.

**Default weights:**
- SVD: 40% (captures patterns well)
- Content: 35% (product similarity)
- User-Based: 25% (social proof)

**Pros:**
- Best accuracy
- Balances all approaches
- Robust to algorithm failures

**Cons:**
- More computational cost
- Requires tuning weights

**When to use:** Production systems (default choice)

---

### 5. **Cold-Start Strategy**
For completely new users, recommend popular/highly-rated products by category.

**Algorithm:**
```
Score = avg_rating × log(1 + purchase_count)
```

**When to use:** First-time visitors, guest checkouts

---

## 📊 Data Format

### Products
```python
Product(
    product_id="P001",
    name="Laptop",
    category="Electronics",
    price=999.99,
    features={
        "performance": 0.9,      # 0-1 scale
        "portability": 0.7,
        "price_value": 0.3,
        "battery_life": 0.8
    }
)
```

### Purchases
```python
PurchaseRecord(
    customer_id="C001",
    product_id="P001",
    rating=4.5,                 # 1-5, or binary (0=not purchased, 1=purchased)
    timestamp=1704067200
)
```

---

## 🚀 API Endpoints

### Base URL
```
http://localhost:8000
```

### Recommendation Endpoints

#### Get Hybrid Recommendations (Recommended)
```bash
GET /recommend/hybrid/{customer_id}?n=5

Response:
{
  "customer_id": "C001",
  "algorithm": "hybrid-ensemble",
  "recommendations": [
    {
      "product_id": "P004",
      "product_name": "Monitor 4K",
      "score": 0.89,
      "category": "Electronics",
      "price": 299.99
    },
    ...
  ],
  "timestamp": "2024-01-15T10:30:00"
}
```

#### Get User-Based Recommendations
```bash
GET /recommend/user-based/{customer_id}?n=5&use_cache=true
```

#### Get SVD Recommendations
```bash
GET /recommend/svd/{customer_id}?n=5&factors=20
```

#### Get Content-Based Recommendations
```bash
GET /recommend/content-based/{customer_id}?n=5
```

#### Get Cold-Start Recommendations
```bash
GET /recommend/cold-start?n=5&category=Electronics
```

### Product Management

#### Add Single Product
```bash
POST /products/add
{
  "product_id": "P001",
  "name": "Laptop",
  "category": "Electronics",
  "price": 999.99,
  "features": {"performance": 0.9, "portability": 0.7}
}
```

#### Bulk Add Products
```bash
POST /products/batch
[
  {...},
  {...}
]
```

### Purchase Recording

#### Record Single Purchase
```bash
POST /purchases/add
{
  "customer_id": "C001",
  "product_id": "P001",
  "rating": 4.5,
  "timestamp": 1704067200
}
```

#### Bulk Record Purchases
```bash
POST /purchases/batch
[
  {"customer_id": "C001", "product_id": "P001", "rating": 4.5},
  {...}
]
```

#### Rebuild Customer-Item Matrix
```bash
POST /build-matrix
# Call after bulk operations for SVD to work
```

### Model Management

#### Save Model
```bash
POST /model/save?filepath=recommendation_model.json
```

#### Load Model
```bash
POST /model/load?filepath=recommendation_model.json
```

#### Get Statistics
```bash
GET /stats
{
  "total_products": 100,
  "total_purchases": 5000,
  "total_customers": 500,
  "categories": ["Electronics", "Books", "Accessories"],
  "cache_size": 45
}
```

#### Health Check
```bash
GET /health
{
  "status": "healthy",
  "products": 100,
  "purchases": 5000
}
```

### Cache Management

#### Clear Cache
```bash
POST /cache/clear
{
  "status": "success",
  "cleared": 45
}
```

---

## 🔌 Laravel Integration

### 1. Add Service Class
Copy `app/Services/RecommendationService.php` to your Laravel app.

### 2. Configure Environment
```bash
# .env
RECOMMENDATION_API_URL=http://localhost:8000
RECOMMENDATION_API_CACHE_MINUTES=60
```

### 3. Use in Controller
```php
use App\Services\RecommendationService;

class ProductController extends Controller {
    public function show(RecommendationService $recommender)
    {
        $recommendations = $recommender->getHybridRecommendations(
            auth()->id(),
            limit: 8
        );
        
        return view('products.show', compact('recommendations'));
    }
}
```

### 4. Auto-Sync Purchases
Register observer in `app/Providers/AppServiceProvider.php`:
```php
use App\Models\Purchase;
use App\Observers\PurchaseObserver;

public function boot()
{
    Purchase::observe(PurchaseObserver::class);
}
```

Now every purchase automatically syncs to the recommendation engine.

### 5. API Routes
```php
Route::middleware('auth:sanctum')->group(function () {
    Route::get('/recommendations', [RecommendationController::class, 'index']);
    Route::post('/purchases', [RecommendationController::class, 'recordPurchase']);
});
```

---

## 📈 Performance Considerations

### Scaling Strategies

| Scale | User Count | Item Count | Algorithm | Notes |
|-------|-----------|-----------|-----------|-------|
| Small | < 1K | < 100 | All | Single server fine |
| Medium | 1K-100K | 100-10K | SVD + Content | Use Redis cache |
| Large | 100K-1M | 10K-100K | SVD + Cold-start | Shard by category |
| Enterprise | > 1M | > 100K | Approximate SVD | Use Spark/distributed |

### Optimization Tips

1. **Caching**
   - Recommendations cached for 60 minutes by default
   - Clear cache after bulk operations
   - Use Redis for distributed systems

2. **Background Jobs**
   ```php
   // Rebuild matrix nightly
   Schedule::call(function () {
       app(RecommendationService::class)->rebuildMatrix();
   })->daily()->at('2:00am');
   ```

3. **Matrix Factorization Tuning**
   ```python
   # More factors = better quality, slower
   # Less factors = faster, lower quality
   # Sweet spot: 20-50 factors for most datasets
   
   n_factors = int(log(num_users * num_items))  # Formula
   ```

4. **Batching**
   ```php
   // Instead of looping:
   foreach ($purchases as $purchase) {
       $service->recordPurchase(...);  // Slow!
   }
   
   // Use batch:
   $service->recordPurchasesBatch($purchases);  // Fast!
   ```

---

## 🎓 Algorithms Comparison

| Algorithm | Quality | Speed | Cold-Start | Scalability | Interpretability |
|-----------|---------|-------|-----------|-------------|-----------------|
| User-Based | ⭐⭐⭐⭐ | ⭐⭐ | ❌ | ⭐⭐ | ⭐⭐⭐⭐ |
| SVD | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ❌ | ⭐⭐⭐⭐⭐ | ⭐ |
| Content-Based | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ✅ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| Hybrid | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ✅ | ⭐⭐⭐⭐ | ⭐⭐⭐ |

---

## 🧪 Testing

### Standalone Test
```python
python recommendation_system.py
```

### API Integration Test
```bash
curl http://localhost:8000/recommend/hybrid/C001?n=5
curl -X POST http://localhost:8000/purchases/add \
  -H "Content-Type: application/json" \
  -d '{"customer_id":"C001","product_id":"P001","rating":5}'
```

### Laravel Test
```bash
php artisan test tests/Feature/RecommendationTest.php
```

---

## 📋 Production Checklist

- [ ] Configure `.env` with API URL
- [ ] Set up systemd service for API
- [ ] Configure Nginx reverse proxy
- [ ] Set up Redis for caching
- [ ] Enable CORS properly (restrict to your domain)
- [ ] Add error logging and monitoring
- [ ] Set up daily matrix rebuild job
- [ ] Test with sample data
- [ ] Monitor API response times
- [ ] Set up alerts for API downtime
- [ ] Document API credentials/secrets
- [ ] Plan for data backup

---

## 🐛 Troubleshooting

### No Recommendations Returned
- **Cause:** Customer has no purchase history
- **Solution:** Use cold-start recommendations
- **Check:** `GET /stats` to verify data loaded

### API Returns 500 Error
- **Cause:** Missing purchase data or matrix not built
- **Solution:** Call `POST /build-matrix` after bulk operations

### Recommendations Not Updating
- **Cause:** Cache not cleared
- **Solution:** Call `POST /cache/clear` or wait 60 minutes

### Slow Response Times
- **Cause:** SVD computation with many factors
- **Solution:** Reduce `n_factors` parameter, increase caching

### Cold-Start Returns Nothing
- **Cause:** No products in system or wrong category
- **Solution:** Verify products added with `GET /stats`

---

## 📚 Further Reading

- [Collaborative Filtering explained](https://en.wikipedia.org/wiki/Collaborative_filtering)
- [Matrix Factorization techniques](https://datascienceguide.github.io/matrix-factorization)
- [Content-based recommendations](https://towardsdatascience.com/content-based-recommender-systems)
- [Hybrid recommender systems](https://medium.com/@iamjagdeesh/hybrid-recommender-systems)

---

## 📄 License

Open source. Use freely in your projects.

---

## 🤝 Support

For issues, questions, or improvements:
1. Check the troubleshooting section
2. Review the API docs at `/docs`
3. Check logs for error details
4. Test with sample data first

---

## 🎉 Quick Examples

### Example 1: E-Commerce Site
```php
// In ProductController
public function index()
{
    $customer = auth()->user();
    $recommendations = $this->recommender->getHybridRecommendations(
        customer_id: $customer->id,
        limit: 8
    );
    
    return view('products.list', [
        'recommendations' => $recommendations,
        'category' => 'Electronics'
    ]);
}
```

### Example 2: Sync Existing Data
```bash
# 1. Export from Laravel
php artisan tinker
>>> Product::all()->map(fn($p) => [...])
>>> Purchase::all()->map(fn($p) => [...])

# 2. Import via API
curl -X POST http://localhost:8000/products/batch ...
curl -X POST http://localhost:8000/purchases/batch ...
curl -X POST http://localhost:8000/build-matrix
```

### Example 3: Monitor System
```bash
# Health check
curl http://localhost:8000/health

# Get stats
curl http://localhost:8000/stats

# Clear cache before maintenance
curl -X POST http://localhost:8000/cache/clear
```

---

**Built for production. Scale as you grow.** ✨
