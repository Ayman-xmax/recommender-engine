"""
RecommendationEngine - Core recommendation logic
Framework and database agnostic
Can be used standalone or integrated into any project
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
import json
import time
from pathlib import Path

from .data_models import Product, Purchase, Recommendation, RecommendationResult


class RecommendationEngine:
    """
    Multi-algorithm recommendation engine
    
    Usage:
        engine = RecommendationEngine()
        engine.add_product(Product(...))
        engine.record_purchase(Purchase(...))
        recommendations = engine.recommend(customer_id, algorithm='hybrid')
    """
    
    def __init__(self, min_rating: float = 1.0):
        """
        Initialize the recommendation engine
        
        Args:
            min_rating: Minimum rating threshold for recommendations (default: 1.0)
        """
        self.products: Dict[str, Product] = {}
        self.purchases: List[Purchase] = []
        self.customer_item_matrix: Optional[pd.DataFrame] = None
        self.min_rating = min_rating
        self.scaler = StandardScaler()
        self._matrix_built = False
        self._similarity_cache = {}
    
    # ============= PRODUCT MANAGEMENT =============
    
    def add_product(self, product: Product) -> None:
        """Add or update a product"""
        self.products[product.product_id] = product
    
    def add_products_batch(self, products: List[Product]) -> None:
        """Add multiple products at once"""
        for product in products:
            self.add_product(product)
    
    def get_product(self, product_id: str) -> Optional[Product]:
        """Get product by ID"""
        return self.products.get(product_id)
    
    def remove_product(self, product_id: str) -> bool:
        """Remove a product"""
        if product_id in self.products:
            del self.products[product_id]
            self._matrix_built = False
            return True
        return False
    
    def get_products_by_category(self, category: str) -> List[Product]:
        """Get all products in a category"""
        return [p for p in self.products.values() if p.category == category]
    
    # ============= PURCHASE MANAGEMENT =============
    
    def record_purchase(self, purchase: Purchase) -> None:
        """Record a customer purchase"""
        self.purchases.append(purchase)
        self._matrix_built = False
    
    def record_purchases_batch(self, purchases: List[Purchase]) -> None:
        """Record multiple purchases"""
        self.purchases.extend(purchases)
        self._matrix_built = False
    
    def get_customer_purchases(self, customer_id: str) -> List[Purchase]:
        """Get all purchases by a customer"""
        return [p for p in self.purchases if p.customer_id == customer_id]
    
    def get_product_purchases(self, product_id: str) -> List[Purchase]:
        """Get all purchases of a product"""
        return [p for p in self.purchases if p.product_id == product_id]
    
    # ============= MATRIX BUILDING =============
    
    def build_matrix(self) -> pd.DataFrame:
        """Build customer-item rating matrix"""
        data = {
            'customer_id': [p.customer_id for p in self.purchases],
            'product_id': [p.product_id for p in self.purchases],
            'rating': [p.rating for p in self.purchases]
        }
        
        if not data['customer_id']:  # No purchases yet
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        self.customer_item_matrix = df.pivot_table(
            index='customer_id',
            columns='product_id',
            values='rating',
            fill_value=0
        )
        self._matrix_built = True
        return self.customer_item_matrix
    
    def ensure_matrix_built(self) -> None:
        """Build matrix if not already built"""
        if not self._matrix_built or self.customer_item_matrix is None:
            self.build_matrix()
    
    # ============= ALGORITHM 1: HYBRID (Recommended) =============
    
    def recommend(
        self,
        customer_id: str,
        count: int = 5,
        algorithm: str = 'hybrid',
        **kwargs
    ) -> RecommendationResult:
        """
        Get recommendations for a customer
        
        Args:
            customer_id: Customer ID
            count: Number of recommendations
            algorithm: 'hybrid' (default), 'svd', 'user_based', 'content_based', 'cold_start'
            **kwargs: Algorithm-specific parameters
        
        Returns:
            RecommendationResult object
        """
        start_time = time.time()
        
        # Route to appropriate algorithm
        if algorithm == 'hybrid':
            recs = self._recommend_hybrid(customer_id, count, **kwargs)
        elif algorithm == 'svd':
            recs = self._recommend_svd(customer_id, count, **kwargs)
        elif algorithm == 'user_based':
            recs = self._recommend_user_based(customer_id, count, **kwargs)
        elif algorithm == 'content_based':
            recs = self._recommend_content_based(customer_id, count, **kwargs)
        elif algorithm == 'cold_start':
            recs = self._recommend_cold_start(count, **kwargs)
        else:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        
        elapsed_ms = (time.time() - start_time) * 1000
        
        return RecommendationResult(
            customer_id=customer_id,
            algorithm=algorithm,
            recommendations=recs,
            total_time_ms=elapsed_ms
        )
    
    def _recommend_hybrid(
        self,
        customer_id: str,
        count: int = 5,
        weights: Optional[Dict[str, float]] = None,
        **kwargs
    ) -> List[Recommendation]:
        """Hybrid: ensemble of multiple algorithms"""
        if weights is None:
            weights = {'svd': 0.4, 'content': 0.35, 'user_based': 0.25}
        
        # Get recommendations from each
        svd_recs = dict(
            (r.product_id, r.score)
            for r in self._recommend_svd(customer_id, count * 2, **kwargs)
        )
        content_recs = dict(
            (r.product_id, r.score)
            for r in self._recommend_content_based(customer_id, count * 2, **kwargs)
        )
        user_recs = dict(
            (r.product_id, r.score)
            for r in self._recommend_user_based(customer_id, count * 2, **kwargs)
        )
        
        # Normalize scores
        def normalize(recs_dict):
            if not recs_dict:
                return {}
            min_score = min(recs_dict.values())
            max_score = max(recs_dict.values())
            range_val = max_score - min_score if max_score > min_score else 1
            return {k: (v - min_score) / range_val for k, v in recs_dict.items()}
        
        svd_norm = normalize(svd_recs)
        content_norm = normalize(content_recs)
        user_norm = normalize(user_recs)
        
        # Ensemble
        all_products = set(svd_norm.keys()) | set(content_norm.keys()) | set(user_norm.keys())
        ensemble_scores = {}
        
        for pid in all_products:
            score = (
                weights['svd'] * svd_norm.get(pid, 0) +
                weights['content'] * content_norm.get(pid, 0) +
                weights['user_based'] * user_norm.get(pid, 0)
            )
            ensemble_scores[pid] = score
        
        ranked = sorted(ensemble_scores.items(), key=lambda x: x[1], reverse=True)
        
        return [
            Recommendation(
                product_id=pid,
                product_name=self.products[pid].name,
                score=float(score),
                category=self.products[pid].category,
                price=self.products[pid].price,
                reason="Hybrid recommendation",
                confidence=float(score)
            )
            for pid, score in ranked[:count]
        ]
    
    def _recommend_user_based(
        self,
        customer_id: str,
        count: int = 5,
        n_similar: int = 10,
        **kwargs
    ) -> List[Recommendation]:
        """User-based collaborative filtering"""
        self.ensure_matrix_built()
        
        if self.customer_item_matrix is None or customer_id not in self.customer_item_matrix.index:
            return []
        
        # Get customer vector
        customer_vector = self.customer_item_matrix.loc[customer_id].values.reshape(1, -1)
        
        # Find similar customers
        similarity = cosine_similarity(customer_vector, self.customer_item_matrix.values).flatten()
        similar_indices = np.argsort(-similarity)[1:n_similar + 1]
        similar_customers = self.customer_item_matrix.index[similar_indices].tolist()
        
        # Aggregate recommendations
        recommendations = {}
        for sim_customer in similar_customers:
            sim_ratings = self.customer_item_matrix.loc[sim_customer]
            
            for product_id, rating in sim_ratings.items():
                # Skip already purchased
                if self.customer_item_matrix.loc[customer_id, product_id] > 0:
                    continue
                
                if rating >= self.min_rating:
                    if product_id not in recommendations:
                        recommendations[product_id] = []
                    recommendations[product_id].append(rating)
        
        scores = {
            pid: np.mean(ratings)
            for pid, ratings in recommendations.items()
        }
        
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        return [
            Recommendation(
                product_id=pid,
                product_name=self.products[pid].name,
                score=float(score),
                category=self.products[pid].category,
                price=self.products[pid].price,
                reason="Similar users also liked this",
                confidence=float(score)
            )
            for pid, score in ranked[:count]
        ]
    
    def _recommend_svd(
        self,
        customer_id: str,
        count: int = 5,
        n_factors: int = 20,
        **kwargs
    ) -> List[Recommendation]:
        """SVD-based collaborative filtering"""
        self.ensure_matrix_built()
        
        if self.customer_item_matrix is None or customer_id not in self.customer_item_matrix.index:
            return []
        
        # SVD
        max_components = min(n_factors, self.customer_item_matrix.shape[1] - 1)
        if max_components < 1:
            return []
        
        svd = TruncatedSVD(n_components=max_components)
        user_factors = svd.fit_transform(self.customer_item_matrix.values)
        item_factors = svd.components_.T
        
        # Get customer latent vector
        customer_idx = self.customer_item_matrix.index.get_loc(customer_id)
        customer_latent = user_factors[customer_idx]
        
        # Predict
        predictions = customer_latent @ item_factors.T
        
        # Get unrated products
        customer_ratings = self.customer_item_matrix.loc[customer_id]
        unrated = customer_ratings[customer_ratings == 0].index.tolist()
        
        scores = [
            (pid, float(predictions[self.customer_item_matrix.columns.get_loc(pid)]))
            for pid in unrated
        ]
        
        ranked = sorted(scores, key=lambda x: x[1], reverse=True)
        
        return [
            Recommendation(
                product_id=pid,
                product_name=self.products[pid].name,
                score=score,
                category=self.products[pid].category,
                price=self.products[pid].price,
                reason="Predicted by collaborative patterns",
                confidence=min(abs(score), 1.0)
            )
            for pid, score in ranked[:count]
        ]
    
    def _recommend_content_based(
        self,
        customer_id: str,
        count: int = 5,
        **kwargs
    ) -> List[Recommendation]:
        """Content-based filtering"""
        # Get customer's purchased products
        purchased = []
        for purchase in self.purchases:
            if purchase.customer_id == customer_id and purchase.rating >= self.min_rating:
                purchased.append(purchase.product_id)
        
        if not purchased:
            return []
        
        # Item-item similarity
        product_ids = list(self.products.keys())
        features = []
        
        for pid in product_ids:
            product = self.products[pid]
            feature_vec = list(product.features.values())
            features.append(feature_vec if feature_vec else [0])
        
        if not features:
            return []
        
        features = np.array(features)
        features = self.scaler.fit_transform(features)
        similarity = cosine_similarity(features)
        
        # Score products
        pid_to_idx = {pid: idx for idx, pid in enumerate(product_ids)}
        scores = {}
        
        for product_id in product_ids:
            if product_id in purchased:
                continue
            
            product_idx = pid_to_idx[product_id]
            similar_scores = []
            
            for purchased_pid in purchased:
                purchased_idx = pid_to_idx[purchased_pid]
                sim = similarity[product_idx, purchased_idx]
                similar_scores.append(sim)
            
            if similar_scores:
                scores[product_id] = np.mean(similar_scores)
        
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        return [
            Recommendation(
                product_id=pid,
                product_name=self.products[pid].name,
                score=float(score),
                category=self.products[pid].category,
                price=self.products[pid].price,
                reason="Similar to products you like",
                confidence=float(score)
            )
            for pid, score in ranked[:count]
        ]
    
    def _recommend_cold_start(
        self,
        count: int = 5,
        category: Optional[str] = None,
        **kwargs
    ) -> List[Recommendation]:
        """Cold-start for new users"""
        # Popular products
        product_scores = {}
        for purchase in self.purchases:
            pid = purchase.product_id
            
            if pid not in product_scores:
                product_scores[pid] = {'ratings': [], 'count': 0}
            
            product_scores[pid]['ratings'].append(purchase.rating)
            product_scores[pid]['count'] += 1
        
        scored = []
        for pid, data in product_scores.items():
            product = self.products[pid]
            
            if category and product.category != category:
                continue
            
            avg_rating = np.mean(data['ratings']) if data['ratings'] else 0
            popularity = np.log1p(data['count'])
            score = avg_rating * popularity
            scored.append((pid, score))
        
        ranked = sorted(scored, key=lambda x: x[1], reverse=True)
        
        return [
            Recommendation(
                product_id=pid,
                product_name=self.products[pid].name,
                score=float(score),
                category=self.products[pid].category,
                price=self.products[pid].price,
                reason="Popular with other customers",
                confidence=min(score / 100, 1.0) if score > 0 else 0
            )
            for pid, score in ranked[:count]
        ]
    
    # ============= PERSISTENCE =============
    
    def save(self, filepath: str) -> None:
        """Save engine state to JSON file"""
        data = {
            'products': {
                k: v.to_dict()
                for k, v in self.products.items()
            },
            'purchases': [
                p.to_dict()
                for p in self.purchases
            ]
        }
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load(self, filepath: str) -> None:
        """Load engine state from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        self.products = {}
        for pid, pdata in data.get('products', {}).items():
            self.products[pid] = Product.from_dict(pdata)
        
        self.purchases = []
        for pdata in data.get('purchases', []):
            self.purchases.append(Purchase.from_dict(pdata))
        
        self._matrix_built = False
    
    # ============= STATISTICS =============
    
    def get_stats(self) -> Dict:
        """Get system statistics"""
        customers = set(p.customer_id for p in self.purchases)
        categories = set(p.category for p in self.products.values())
        
        return {
            'total_products': len(self.products),
            'total_purchases': len(self.purchases),
            'total_customers': len(customers),
            'categories': list(categories),
            'avg_purchases_per_customer': len(self.purchases) / len(customers) if customers else 0,
            'avg_rating': np.mean([p.rating for p in self.purchases]) if self.purchases else 0
        }
    
    def is_healthy(self) -> bool:
        """Check if engine has data"""
        return len(self.products) > 0 and len(self.purchases) > 0
