"""
LARAVEL INTEGRATION GUIDE
How to integrate the FastAPI Recommendation System with Laravel
"""

# ============= 1. LARAVEL SERVICE CLASS =============

"""
File: app/Services/RecommendationService.php

This class acts as a wrapper around the FastAPI recommendation API.
Add it to your Laravel application to communicate with the recommendation engine.
"""

<?php

namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Cache;
use App\Models\Product;
use App\Models\Customer;

class RecommendationService
{
    protected string $apiUrl;
    protected int $cacheMinutes = 60;
    
    public function __construct()
    {
        $this->apiUrl = env('RECOMMENDATION_API_URL', 'http://localhost:8000');
    }
    
    /**
     * Get hybrid recommendations for a customer
     * (Best for most use cases)
     */
    public function getHybridRecommendations(string $customerId, int $limit = 5)
    {
        $cacheKey = "recommendations.hybrid.{$customerId}.{$limit}";
        
        return Cache::remember($cacheKey, $this->cacheMinutes, function () use ($customerId, $limit) {
            try {
                $response = Http::get(
                    "{$this->apiUrl}/recommend/hybrid/{$customerId}",
                    ['n' => $limit]
                );
                
                if ($response->successful()) {
                    return $response->json('recommendations', []);
                }
                
                return [];
            } catch (\Exception $e) {
                \Log::error('Recommendation API Error: ' . $e->getMessage());
                return [];
            }
        });
    }
    
    /**
     * Get cold-start recommendations for new users
     */
    public function getColdStartRecommendations(string $category = null, int $limit = 5)
    {
        $params = ['n' => $limit];
        if ($category) {
            $params['category'] = $category;
        }
        
        try {
            $response = Http::get(
                "{$this->apiUrl}/recommend/cold-start",
                $params
            );
            
            if ($response->successful()) {
                return $response->json('recommendations', []);
            }
            
            return [];
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return [];
        }
    }
    
    /**
     * Record a purchase (will trigger retraining)
     */
    public function recordPurchase(string $customerId, string $productId, float $rating = 1.0)
    {
        try {
            $response = Http::post("{$this->apiUrl}/purchases/add", [
                'customer_id' => $customerId,
                'product_id' => $productId,
                'rating' => $rating,
                'timestamp' => now()->timestamp
            ]);
            
            // Invalidate customer's cache
            Cache::forget("recommendations.hybrid.{$customerId}*");
            Cache::forget("recommendations.svd.{$customerId}*");
            Cache::forget("recommendations.content.{$customerId}*");
            
            return $response->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return false;
        }
    }
    
    /**
     * Add a product to recommendation engine
     */
    public function addProduct(Product $product, array $features)
    {
        try {
            $response = Http::post("{$this->apiUrl}/products/add", [
                'product_id' => (string)$product->id,
                'name' => $product->name,
                'category' => $product->category,
                'price' => (float)$product->price,
                'features' => $features
            ]);
            
            return $response->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return false;
        }
    }
    
    /**
     * Bulk add multiple products
     */
    public function addProductsBatch(array $productsData)
    {
        try {
            $response = Http::post("{$this->apiUrl}/products/batch", $productsData);
            
            // Rebuild the matrix after bulk operations
            $this->rebuildMatrix();
            
            return $response->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return false;
        }
    }
    
    /**
     * Record multiple purchases at once
     */
    public function recordPurchasesBatch(array $purchasesData)
    {
        try {
            $response = Http::post("{$this->apiUrl}/purchases/batch", $purchasesData);
            
            // Rebuild the matrix and clear all caches
            $this->rebuildMatrix();
            Cache::flush();
            
            return $response->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return false;
        }
    }
    
    /**
     * Rebuild customer-item matrix (call after bulk data imports)
     */
    public function rebuildMatrix()
    {
        try {
            return Http::post("{$this->apiUrl}/build-matrix")->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return false;
        }
    }
    
    /**
     * Get system statistics
     */
    public function getStats()
    {
        try {
            $response = Http::get("{$this->apiUrl}/stats");
            return $response->successful() ? $response->json() : null;
        } catch (\Exception $e) {
            \Log::error('Recommendation API Error: ' . $e->getMessage());
            return null;
        }
    }
    
    /**
     * Check if API is healthy
     */
    public function isHealthy()
    {
        try {
            $response = Http::get("{$this->apiUrl}/health");
            return $response->successful();
        } catch (\Exception $e) {
            \Log::error('Recommendation API Health Check Failed: ' . $e->getMessage());
            return false;
        }
    }
}


# ============= 2. ELOQUENT MODEL INTEGRATION =============

"""
File: app/Models/Purchase.php
Add observer to automatically sync purchases with recommendation engine
"""

<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Purchase extends Model
{
    protected $fillable = ['customer_id', 'product_id', 'rating'];
    
    public function customer()
    {
        return $this->belongsTo(Customer::class);
    }
    
    public function product()
    {
        return $this->belongsTo(Product::class);
    }
}

# Observer file: app/Observers/PurchaseObserver.php

<?php

namespace App\Observers;

use App\Models\Purchase;
use App\Services\RecommendationService;

class PurchaseObserver
{
    protected $recommendationService;
    
    public function __construct(RecommendationService $recommendationService)
    {
        $this->recommendationService = $recommendationService;
    }
    
    public function created(Purchase $purchase)
    {
        // Auto-sync new purchase to recommendation engine
        $this->recommendationService->recordPurchase(
            (string)$purchase->customer_id,
            (string)$purchase->product_id,
            $purchase->rating ?? 1.0
        );
    }
}

# Register observer in AppServiceProvider:

public function boot()
{
    Purchase::observe(\App\Observers\PurchaseObserver::class);
}


# ============= 3. LARAVEL CONTROLLER USAGE =============

"""
File: app/Http/Controllers/RecommendationController.php
"""

<?php

namespace App\Http\Controllers;

use App\Services\RecommendationService;
use App\Models\Customer;
use Illuminate\Http\Request;

class RecommendationController extends Controller
{
    protected $recommendationService;
    
    public function __construct(RecommendationService $recommendationService)
    {
        $this->recommendationService = $recommendationService;
    }
    
    /**
     * Get recommendations for authenticated customer
     * GET /api/recommendations
     */
    public function index(Request $request)
    {
        $customerId = auth()->id();
        $limit = $request->get('limit', 5);
        
        $recommendations = $this->recommendationService->getHybridRecommendations(
            (string)$customerId,
            $limit
        );
        
        return response()->json([
            'success' => true,
            'data' => $recommendations
        ]);
    }
    
    /**
     * Get cold-start recommendations (for new/unknown users)
     * GET /api/recommendations/new
     */
    public function newUserRecommendations(Request $request)
    {
        $category = $request->get('category');
        $limit = $request->get('limit', 5);
        
        $recommendations = $this->recommendationService->getColdStartRecommendations(
            $category,
            $limit
        );
        
        return response()->json([
            'success' => true,
            'data' => $recommendations
        ]);
    }
    
    /**
     * Post purchase and get new recommendations
     * POST /api/purchases
     */
    public function recordPurchase(Request $request)
    {
        $validated = $request->validate([
            'product_id' => 'required|integer',
            'rating' => 'sometimes|numeric|between:1,5'
        ]);
        
        $customerId = auth()->id();
        $rating = $validated['rating'] ?? 1.0;
        
        // Record in DB
        $purchase = auth()->user()->purchases()->create([
            'product_id' => $validated['product_id'],
            'rating' => $rating
        ]);
        
        // Sync to recommendation engine (observer handles this)
        // But you can also call manually:
        $this->recommendationService->recordPurchase(
            (string)$customerId,
            (string)$validated['product_id'],
            $rating
        );
        
        // Get updated recommendations
        $recommendations = $this->recommendationService->getHybridRecommendations(
            (string)$customerId,
            5
        );
        
        return response()->json([
            'success' => true,
            'purchase' => $purchase,
            'new_recommendations' => $recommendations
        ]);
    }
    
    /**
     * Get API health status
     * GET /api/recommendations/health
     */
    public function health()
    {
        $isHealthy = $this->recommendationService->isHealthy();
        $stats = $this->recommendationService->getStats();
        
        return response()->json([
            'healthy' => $isHealthy,
            'stats' => $stats
        ]);
    }
}


# ============= 4. ROUTES SETUP =============

"""
File: routes/api.php
"""

Route::middleware('auth:sanctum')->group(function () {
    // Get recommendations for current user
    Route::get('/recommendations', [RecommendationController::class, 'index']);
    
    // Get cold-start recommendations
    Route::get('/recommendations/new', [RecommendationController::class, 'newUserRecommendations']);
    
    // Record purchase
    Route::post('/purchases', [RecommendationController::class, 'recordPurchase']);
    
    // Health check
    Route::get('/recommendations/health', [RecommendationController::class, 'health']);
});


# ============= 5. ENV CONFIGURATION =============

"""
File: .env
"""

RECOMMENDATION_API_URL=http://localhost:8000
RECOMMENDATION_API_CACHE_MINUTES=60


# ============= 6. DEPLOYMENT SETUP =============

# Step 1: Install dependencies
pip install fastapi uvicorn scikit-learn pandas numpy

# Step 2: Create systemd service (on server)
# File: /etc/systemd/system/recommendation-api.service

[Unit]
Description=Recommendation System API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/home/www-data/recommendation-system
ExecStart=/usr/bin/python3 -m uvicorn fastapi_recommendation_api:app --host 0.0.0.0 --port 8000 --workers 4
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target

# Enable and start:
# sudo systemctl daemon-reload
# sudo systemctl enable recommendation-api
# sudo systemctl start recommendation-api


# Step 3: Nginx reverse proxy
# File: /etc/nginx/sites-available/recommendation-api

upstream recommendation_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name recommendation-api.your-domain.com;
    
    location / {
        proxy_pass http://recommendation_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}


# ============= 7. DATABASE MIGRATIONS =============

"""
Create migrations to sync existing data

File: database/migrations/2024_01_01_000000_sync_recommendations.php
"""

<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;
use App\Services\RecommendationService;
use App\Models\Product;
use App\Models\Purchase;

return new class extends Migration
{
    public function up()
    {
        $recommendationService = app(RecommendationService::class);
        
        // Add all existing products
        $products = Product::all();
        $productsData = $products->map(function ($product) {
            return [
                'product_id' => (string)$product->id,
                'name' => $product->name,
                'category' => $product->category,
                'price' => (float)$product->price,
                'features' => [
                    'rating' => $product->average_rating,
                    'popularity' => $product->view_count / 1000,
                    'newness' => $product->created_at->diffInMonths() > 3 ? 0.2 : 0.8
                ]
            ];
        })->toArray();
        
        $recommendationService->addProductsBatch($productsData);
        
        // Add all existing purchases
        $purchases = Purchase::all();
        $purchasesData = $purchases->map(function ($purchase) {
            return [
                'customer_id' => (string)$purchase->customer_id,
                'product_id' => (string)$purchase->product_id,
                'rating' => (float)$purchase->rating,
                'timestamp' => $purchase->created_at->timestamp
            ];
        })->toArray();
        
        $recommendationService->recordPurchasesBatch($purchasesData);
    }
    
    public function down()
    {
        // Optionally clear recommendation system
    }
};

# Run: php artisan migrate


# ============= 8. FRONTEND USAGE (BLADE TEMPLATE) =============

"""
File: resources/views/recommendations/index.blade.php
"""

<div class="recommendations-section">
    <h2>Recommended For You</h2>
    
    @php
        $recommendations = $recommendations ?? [];
    @endphp
    
    @if(empty($recommendations))
        <p>No recommendations available yet. Start shopping to get personalized recommendations!</p>
    @else
        <div class="products-grid">
            @foreach($recommendations as $rec)
                <div class="product-card">
                    <h3>{{ $rec['product_name'] }}</h3>
                    <p class="category">{{ $rec['category'] }}</p>
                    <p class="price">${{ number_format($rec['price'], 2) }}</p>
                    <p class="confidence">
                        Confidence: {{ round($rec['score'] * 100) }}%
                    </p>
                    <button class="btn-add-to-cart" data-product-id="{{ $rec['product_id'] }}">
                        Add to Cart
                    </button>
                </div>
            @endforeach
        </div>
    @endif
</div>

<script>
// Fetch recommendations via AJAX
fetch('/api/recommendations?limit=8')
    .then(response => response.json())
    .then(data => {
        // Update recommendations on page
        console.log('Recommendations:', data.data);
    });
</script>


# ============= 9. TESTING =============

"""
Feature test: tests/Feature/RecommendationTest.php
"""

<?php

namespace Tests\Feature;

use Tests\TestCase;
use App\Models\Customer;
use App\Models\Product;
use App\Models\Purchase;
use App\Services\RecommendationService;

class RecommendationTest extends TestCase
{
    protected $recommendationService;
    
    public function setUp(): void
    {
        parent::setUp();
        $this->recommendationService = app(RecommendationService::class);
    }
    
    public function test_api_is_healthy()
    {
        $this->assertTrue($this->recommendationService->isHealthy());
    }
    
    public function test_can_get_hybrid_recommendations()
    {
        $customer = Customer::factory()->create();
        
        $recommendations = $this->recommendationService->getHybridRecommendations(
            (string)$customer->id,
            5
        );
        
        $this->assertIsArray($recommendations);
    }
    
    public function test_can_record_purchase()
    {
        $customer = Customer::factory()->create();
        
        $result = $this->recommendationService->recordPurchase(
            (string)$customer->id,
            '1',
            4.5
        );
        
        $this->assertTrue($result);
    }
}
