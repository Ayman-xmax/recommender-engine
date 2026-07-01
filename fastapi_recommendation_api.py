"""
FastAPI REST API for Recommendation System
Production-ready endpoint for serving recommendations
Integrate with Laravel backend via HTTP
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
import uvicorn
from recommendation_system import (
    RecommendationSystem, Product, PurchaseRecord
)
import json
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor


# ============= PYDANTIC MODELS =============
class ProductRequest(BaseModel):
    product_id: str
    name: str
    category: str
    price: float
    features: Dict[str, float]


class PurchaseRequest(BaseModel):
    customer_id: str
    product_id: str
    rating: float = 1.0
    timestamp: Optional[int] = None


class RecommendationResponse(BaseModel):
    product_id: str
    product_name: str
    score: float
    category: str
    price: float


class RecommendationsListResponse(BaseModel):
    customer_id: str
    algorithm: str
    recommendations: List[RecommendationResponse]
    timestamp: str


# ============= FASTAPI APP =============
app = FastAPI(
    title="Product Recommendation API",
    description="ML-powered recommendation engine for e-commerce",
    version="1.0.0"
)

# CORS configuration for Laravel frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure based on your domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global recommendation system instance
recommendation_system = RecommendationSystem()
executor = ThreadPoolExecutor(max_workers=4)

# In-memory cache for frequent queries (implement Redis for production)
recommendation_cache = {}


# ============= ENDPOINTS =============

@app.get("/health")
async def health_check():
    """System health check"""
    return {
        "status": "healthy",
        "products": len(recommendation_system.products),
        "purchases": len(recommendation_system.purchases)
    }


@app.post("/products/add")
async def add_product(product: ProductRequest):
    """Add a new product to the catalog"""
    try:
        prod = Product(
            product_id=product.product_id,
            name=product.name,
            category=product.category,
            price=product.price,
            features=product.features
        )
        recommendation_system.add_product(prod)
        return {"status": "success", "product_id": product.product_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/products/batch")
async def add_products_batch(products: List[ProductRequest]):
    """Bulk add products"""
    try:
        for product in products:
            prod = Product(
                product_id=product.product_id,
                name=product.name,
                category=product.category,
                price=product.price,
                features=product.features
            )
            recommendation_system.add_product(prod)
        return {"status": "success", "count": len(products)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/purchases/add")
async def add_purchase(purchase: PurchaseRequest):
    """Record a customer purchase"""
    try:
        timestamp = purchase.timestamp or int(datetime.now().timestamp())
        rec = PurchaseRecord(
            customer_id=purchase.customer_id,
            product_id=purchase.product_id,
            rating=purchase.rating,
            timestamp=timestamp
        )
        recommendation_system.add_purchase(rec)
        
        # Invalidate cache for this customer
        if purchase.customer_id in recommendation_cache:
            del recommendation_cache[purchase.customer_id]
        
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/purchases/batch")
async def add_purchases_batch(purchases: List[PurchaseRequest]):
    """Bulk add purchases"""
    try:
        for purchase in purchases:
            timestamp = purchase.timestamp or int(datetime.now().timestamp())
            rec = PurchaseRecord(
                customer_id=purchase.customer_id,
                product_id=purchase.product_id,
                rating=purchase.rating,
                timestamp=timestamp
            )
            recommendation_system.add_purchase(rec)
            
            # Invalidate cache
            if purchase.customer_id in recommendation_cache:
                del recommendation_cache[purchase.customer_id]
        
        return {"status": "success", "count": len(purchases)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/build-matrix")
async def build_matrix():
    """Build/rebuild customer-item matrix (call after bulk operations)"""
    try:
        recommendation_system.build_customer_item_matrix()
        return {
            "status": "success",
            "customers": len(recommendation_system.customer_item_matrix.index),
            "products": len(recommendation_system.customer_item_matrix.columns)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommend/user-based/{customer_id}")
async def recommend_user_based(
    customer_id: str,
    n: int = Query(5, ge=1, le=20),
    use_cache: bool = True
):
    """User-based collaborative filtering recommendations"""
    try:
        cache_key = f"{customer_id}:user_based:{n}"
        if use_cache and cache_key in recommendation_cache:
            return recommendation_cache[cache_key]
        
        recs = recommendation_system.collaborative_filtering_user_based(
            customer_id, n_recommendations=n
        )
        
        response = RecommendationsListResponse(
            customer_id=customer_id,
            algorithm="user-based-collaborative-filtering",
            recommendations=[
                RecommendationResponse(
                    product_id=pid,
                    product_name=recommendation_system.products[pid].name,
                    score=float(score),
                    category=recommendation_system.products[pid].category,
                    price=recommendation_system.products[pid].price
                )
                for pid, score in recs
            ],
            timestamp=datetime.now().isoformat()
        )
        
        if use_cache:
            recommendation_cache[cache_key] = response
        
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommend/svd/{customer_id}")
async def recommend_svd(
    customer_id: str,
    n: int = Query(5, ge=1, le=20),
    factors: int = Query(20, ge=5, le=100),
    use_cache: bool = True
):
    """SVD-based collaborative filtering (matrix factorization)"""
    try:
        cache_key = f"{customer_id}:svd:{n}:{factors}"
        if use_cache and cache_key in recommendation_cache:
            return recommendation_cache[cache_key]
        
        recs = recommendation_system.collaborative_filtering_svd(
            customer_id, n_recommendations=n, n_factors=factors
        )
        
        response = RecommendationsListResponse(
            customer_id=customer_id,
            algorithm="svd-collaborative-filtering",
            recommendations=[
                RecommendationResponse(
                    product_id=pid,
                    product_name=recommendation_system.products[pid].name,
                    score=float(score),
                    category=recommendation_system.products[pid].category,
                    price=recommendation_system.products[pid].price
                )
                for pid, score in recs
            ],
            timestamp=datetime.now().isoformat()
        )
        
        if use_cache:
            recommendation_cache[cache_key] = response
        
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommend/content-based/{customer_id}")
async def recommend_content_based(
    customer_id: str,
    n: int = Query(5, ge=1, le=20),
    use_cache: bool = True
):
    """Content-based filtering (product similarity)"""
    try:
        cache_key = f"{customer_id}:content:{n}"
        if use_cache and cache_key in recommendation_cache:
            return recommendation_cache[cache_key]
        
        recs = recommendation_system.content_based_filtering(
            customer_id, n_recommendations=n
        )
        
        response = RecommendationsListResponse(
            customer_id=customer_id,
            algorithm="content-based-filtering",
            recommendations=[
                RecommendationResponse(
                    product_id=pid,
                    product_name=recommendation_system.products[pid].name,
                    score=float(score),
                    category=recommendation_system.products[pid].category,
                    price=recommendation_system.products[pid].price
                )
                for pid, score in recs
            ],
            timestamp=datetime.now().isoformat()
        )
        
        if use_cache:
            recommendation_cache[cache_key] = response
        
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommend/hybrid/{customer_id}")
async def recommend_hybrid(
    customer_id: str,
    n: int = Query(5, ge=1, le=20),
    use_cache: bool = True
):
    """Hybrid recommendation (ensemble of all algorithms)"""
    try:
        cache_key = f"{customer_id}:hybrid:{n}"
        if use_cache and cache_key in recommendation_cache:
            return recommendation_cache[cache_key]
        
        recs = recommendation_system.hybrid_recommendation(
            customer_id, n_recommendations=n
        )
        
        response = RecommendationsListResponse(
            customer_id=customer_id,
            algorithm="hybrid-ensemble",
            recommendations=[
                RecommendationResponse(
                    product_id=pid,
                    product_name=recommendation_system.products[pid].name,
                    score=float(score),
                    category=recommendation_system.products[pid].category,
                    price=recommendation_system.products[pid].price
                )
                for pid, score in recs
            ],
            timestamp=datetime.now().isoformat()
        )
        
        if use_cache:
            recommendation_cache[cache_key] = response
        
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/recommend/cold-start")
async def recommend_cold_start(
    n: int = Query(5, ge=1, le=20),
    category: Optional[str] = None,
    use_cache: bool = True
):
    """Cold-start recommendations (for new users without purchase history)"""
    try:
        cache_key = f"coldstart:{n}:{category}"
        if use_cache and cache_key in recommendation_cache:
            return recommendation_cache[cache_key]
        
        recs = recommendation_system.cold_start_recommendation(
            category_preference=category, n_recommendations=n
        )
        
        response = RecommendationsListResponse(
            customer_id="new_user",
            algorithm="cold-start-popular",
            recommendations=[
                RecommendationResponse(
                    product_id=pid,
                    product_name=recommendation_system.products[pid].name,
                    score=float(score),
                    category=recommendation_system.products[pid].category,
                    price=recommendation_system.products[pid].price
                )
                for pid, score in recs
            ],
            timestamp=datetime.now().isoformat()
        )
        
        if use_cache:
            recommendation_cache[cache_key] = response
        
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get system statistics"""
    return {
        "total_products": len(recommendation_system.products),
        "total_purchases": len(recommendation_system.purchases),
        "total_customers": len(set(p.customer_id for p in recommendation_system.purchases)),
        "categories": list(set(p.category for p in recommendation_system.products.values())),
        "cache_size": len(recommendation_cache)
    }


@app.post("/model/save")
async def save_model(filepath: str = "recommendation_model.json"):
    """Save trained model to disk"""
    try:
        recommendation_system.save(filepath)
        return {"status": "success", "filepath": filepath}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/model/load")
async def load_model(filepath: str = "recommendation_model.json"):
    """Load trained model from disk"""
    try:
        recommendation_system.load(filepath)
        return {"status": "success", "filepath": filepath}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/cache/clear")
async def clear_cache():
    """Clear recommendation cache"""
    global recommendation_cache
    count = len(recommendation_cache)
    recommendation_cache = {}
    return {"status": "success", "cleared": count}


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        workers=4
    )
