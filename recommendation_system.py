"""
Production-Ready ML Recommendation System
Supports: Collaborative Filtering, Content-Based, Hybrid, and Cold-Start solutions
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
import pickle
import json
from pathlib import Path


@dataclass
class Product:
    """Product metadata"""
    product_id: str
    name: str
    category: str
    price: float
    features: Dict[str, float]  # vectorized features


@dataclass
class PurchaseRecord:
    """Customer purchase record"""
    customer_id: str
    product_id: str
    rating: float  # 1-5 (implicit: 1 if not rated)
    timestamp: int


class RecommendationSystem:
    """Multi-algorithm recommendation engine"""
    
    def __init__(self, min_rating: float = 1.0):
        self.products: Dict[str, Product] = {}
        self.purchases: List[PurchaseRecord] = []
        self.customer_item_matrix = None
        self.similarity_matrix = None
        self.min_rating = min_rating
        self.scaler = StandardScaler()
        
    def add_product(self, product: Product):
        """Add product to catalog"""
        self.products[product.product_id] = product
        
    def add_purchase(self, purchase: PurchaseRecord):
        """Add customer purchase"""
        self.purchases.append(purchase)
        
    def build_customer_item_matrix(self) -> pd.DataFrame:
        """Build sparse customer-item rating matrix"""
        data = {
            'customer_id': [p.customer_id for p in self.purchases],
            'product_id': [p.product_id for p in self.purchases],
            'rating': [p.rating for p in self.purchases]
        }
        df = pd.DataFrame(data)
        self.customer_item_matrix = df.pivot_table(
            index='customer_id',
            columns='product_id',
            values='rating',
            fill_value=0
        )
        return self.customer_item_matrix
    
    def _cosine_similarity_items(self) -> np.ndarray:
        """Compute item-to-item similarity using content features"""
        product_ids = list(self.products.keys())
        features = []
        
        for pid in product_ids:
            product = self.products[pid]
            feature_vec = list(product.features.values())
            features.append(feature_vec)
        
        features = np.array(features)
        features = self.scaler.fit_transform(features)
        return cosine_similarity(features)
    
    # ============= ALGORITHM 1: COLLABORATIVE FILTERING (User-Based) =============
    def collaborative_filtering_user_based(
        self, 
        customer_id: str, 
        n_recommendations: int = 5,
        n_similar_users: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Find similar customers, recommend products they liked
        Best for: Dense user data, cold-start with implicit feedback
        """
        if self.customer_item_matrix is None:
            self.build_customer_item_matrix()
        
        if customer_id not in self.customer_item_matrix.index:
            return []
        
        # Get customer's rating vector
        customer_vector = self.customer_item_matrix.loc[customer_id].values.reshape(1, -1)
        
        # Compute similarity with all customers
        user_similarity = cosine_similarity(
            customer_vector,
            self.customer_item_matrix.values
        ).flatten()
        
        # Find top similar users (excluding self)
        similar_indices = np.argsort(-user_similarity)[1:n_similar_users + 1]
        similar_customers = self.customer_item_matrix.index[similar_indices].tolist()
        
        # Get products similar users rated highly
        recommendations = {}
        for sim_customer in similar_customers:
            sim_ratings = self.customer_item_matrix.loc[sim_customer]
            
            for product_id, rating in sim_ratings.items():
                # Skip products already rated by target customer
                if self.customer_item_matrix.loc[customer_id, product_id] > 0:
                    continue
                
                if rating >= self.min_rating:
                    if product_id not in recommendations:
                        recommendations[product_id] = []
                    recommendations[product_id].append(rating)
        
        # Aggregate scores
        scores = {
            pid: (np.mean(ratings), len(ratings))
            for pid, ratings in recommendations.items()
        }
        
        # Sort by average rating and popularity
        ranked = sorted(
            scores.items(),
            key=lambda x: (x[1][0], x[1][1]),
            reverse=True
        )
        
        return [(pid, score[0]) for pid, score in ranked[:n_recommendations]]
    
    # ============= ALGORITHM 2: COLLABORATIVE FILTERING (SVD/Matrix Factorization) =============
    def collaborative_filtering_svd(
        self,
        customer_id: str,
        n_recommendations: int = 5,
        n_factors: int = 20
    ) -> List[Tuple[str, float]]:
        """
        Matrix factorization using SVD
        Best for: Sparse data, scalability, capturing latent patterns
        """
        if self.customer_item_matrix is None:
            self.build_customer_item_matrix()
        
        if customer_id not in self.customer_item_matrix.index:
            return []
        
        # Apply SVD
        svd = TruncatedSVD(n_components=min(n_factors, self.customer_item_matrix.shape[1] - 1))
        user_factors = svd.fit_transform(self.customer_item_matrix.values)
        item_factors = svd.components_.T
        
        # Get customer's latent vector
        customer_idx = self.customer_item_matrix.index.get_loc(customer_id)
        customer_latent = user_factors[customer_idx]
        
        # Predict ratings
        predictions = customer_latent @ item_factors.T
        
        # Get products customer hasn't rated
        customer_ratings = self.customer_item_matrix.loc[customer_id]
        unrated_products = customer_ratings[customer_ratings == 0].index.tolist()
        
        # Score unrated products
        scores = [
            (pid, float(predictions[self.customer_item_matrix.columns.get_loc(pid)]))
            for pid in unrated_products
        ]
        
        return sorted(scores, key=lambda x: x[1], reverse=True)[:n_recommendations]
    
    # ============= ALGORITHM 3: CONTENT-BASED FILTERING =============
    def content_based_filtering(
        self,
        customer_id: str,
        n_recommendations: int = 5
    ) -> List[Tuple[str, float]]:
        """
        Recommend products similar to what customer already bought
        Best for: New products, explicit features, interpretability
        """
        # Get products customer has rated
        purchased_products = []
        for purchase in self.purchases:
            if purchase.customer_id == customer_id and purchase.rating >= self.min_rating:
                purchased_products.append(purchase.product_id)
        
        if not purchased_products:
            return []
        
        # Compute item-to-item similarity
        product_ids = list(self.products.keys())
        similarity = self._cosine_similarity_items()
        product_id_to_idx = {pid: idx for idx, pid in enumerate(product_ids)}
        
        # Calculate recommendation scores
        scores = {}
        for product_id in product_ids:
            # Skip if already purchased
            if product_id in purchased_products:
                continue
            
            product_idx = product_id_to_idx[product_id]
            similar_scores = []
            
            for purchased_pid in purchased_products:
                purchased_idx = product_id_to_idx[purchased_pid]
                sim = similarity[product_idx, purchased_idx]
                similar_scores.append(sim)
            
            if similar_scores:
                scores[product_id] = np.mean(similar_scores)
        
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return ranked[:n_recommendations]
    
    # ============= ALGORITHM 4: HYBRID (Weighted Ensemble) =============
    def hybrid_recommendation(
        self,
        customer_id: str,
        n_recommendations: int = 5,
        weights: Optional[Dict[str, float]] = None
    ) -> List[Tuple[str, float]]:
        """
        Combine multiple algorithms with weighted ensemble
        Best for: Robust, balanced recommendations
        Default weights: SVD(0.4), Content(0.35), User-Based(0.25)
        """
        if weights is None:
            weights = {
                'svd': 0.4,
                'content': 0.35,
                'user_based': 0.25
            }
        
        # Get recommendations from each algorithm
        svd_recs = dict(self.collaborative_filtering_svd(customer_id, n_recommendations * 2))
        content_recs = dict(self.content_based_filtering(customer_id, n_recommendations * 2))
        user_recs = dict(self.collaborative_filtering_user_based(customer_id, n_recommendations * 2))
        
        # Normalize scores to [0, 1]
        def normalize_scores(recs_dict):
            if not recs_dict:
                return {}
            min_score = min(recs_dict.values())
            max_score = max(recs_dict.values())
            range_val = max_score - min_score if max_score > min_score else 1
            return {k: (v - min_score) / range_val for k, v in recs_dict.items()}
        
        svd_norm = normalize_scores(svd_recs)
        content_norm = normalize_scores(content_recs)
        user_norm = normalize_scores(user_recs)
        
        # Aggregate
        all_products = set(svd_norm.keys()) | set(content_norm.keys()) | set(user_norm.keys())
        ensemble_scores = {}
        
        for product_id in all_products:
            score = (
                weights['svd'] * svd_norm.get(product_id, 0) +
                weights['content'] * content_norm.get(product_id, 0) +
                weights['user_based'] * user_norm.get(product_id, 0)
            )
            ensemble_scores[product_id] = score
        
        ranked = sorted(ensemble_scores.items(), key=lambda x: x[1], reverse=True)
        return ranked[:n_recommendations]
    
    # ============= COLD-START: NEW USERS =============
    def cold_start_recommendation(
        self,
        category_preference: Optional[str] = None,
        n_recommendations: int = 5
    ) -> List[Tuple[str, float]]:
        """
        Recommend popular/highly-rated products for new users
        Can be filtered by category
        """
        # Group by category and compute average rating
        category_scores = {}
        for purchase in self.purchases:
            product = self.products.get(purchase.product_id)
            if not product:
                continue
            
            cat = product.category
            if cat not in category_scores:
                category_scores[cat] = {'ratings': [], 'count': 0}
            
            category_scores[cat]['ratings'].append(purchase.rating)
            category_scores[cat]['count'] += 1
        
        # Compute average rating per product
        product_scores = {}
        for purchase in self.purchases:
            product = self.products.get(purchase.product_id)
            if not product:
                continue
            
            if category_preference and product.category != category_preference:
                continue
            
            if purchase.product_id not in product_scores:
                product_scores[purchase.product_id] = {'ratings': [], 'count': 0}
            
            product_scores[purchase.product_id]['ratings'].append(purchase.rating)
            product_scores[purchase.product_id]['count'] += 1
        
        # Score: avg_rating * log(1 + purchase_count) for popularity
        scored = []
        for pid, data in product_scores.items():
            avg_rating = np.mean(data['ratings'])
            popularity = np.log1p(data['count'])
            score = avg_rating * popularity
            scored.append((pid, score))
        
        return sorted(scored, key=lambda x: x[1], reverse=True)[:n_recommendations]
    
    def save(self, filepath: str):
        """Serialize model"""
        data = {
            'products': {k: {
                'name': v.name,
                'category': v.category,
                'price': v.price,
                'features': v.features
            } for k, v in self.products.items()},
            'purchases': [(p.customer_id, p.product_id, p.rating, p.timestamp) 
                          for p in self.purchases]
        }
        with open(filepath, 'w') as f:
            json.dump(data, f)
    
    def load(self, filepath: str):
        """Deserialize model"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        for pid, pdata in data['products'].items():
            self.add_product(Product(
                product_id=pid,
                name=pdata['name'],
                category=pdata['category'],
                price=pdata['price'],
                features=pdata['features']
            ))
        
        for customer_id, product_id, rating, timestamp in data['purchases']:
            self.add_purchase(PurchaseRecord(
                customer_id=customer_id,
                product_id=product_id,
                rating=rating,
                timestamp=timestamp
            ))


# ============= EXAMPLE USAGE =============
if __name__ == "__main__":
    # Initialize system
    system = RecommendationSystem()
    
    # Add sample products
    products_data = [
        Product("P001", "Laptop", "Electronics", 999, {"performance": 0.9, "portability": 0.7, "price": 0.3}),
        Product("P002", "Mouse", "Electronics", 25, {"performance": 0.6, "portability": 0.95, "price": 0.9}),
        Product("P003", "Keyboard", "Electronics", 75, {"performance": 0.8, "portability": 0.6, "price": 0.7}),
        Product("P004", "Monitor", "Electronics", 300, {"performance": 0.95, "portability": 0.2, "price": 0.5}),
        Product("P005", "Book: ML Basics", "Books", 40, {"complexity": 0.5, "depth": 0.7, "price": 0.8}),
        Product("P006", "Book: Deep Learning", "Books", 60, {"complexity": 0.9, "depth": 0.95, "price": 0.6}),
        Product("P007", "USB-C Hub", "Accessories", 45, {"functionality": 0.8, "portability": 0.9, "price": 0.75}),
        Product("P008", "Wireless Charger", "Accessories", 35, {"functionality": 0.7, "portability": 0.9, "price": 0.8}),
    ]
    
    for product in products_data:
        system.add_product(product)
    
    # Add sample purchase history
    purchases_data = [
        # Customer 1: Tech enthusiast
        PurchaseRecord("C001", "P001", 5, 1000),
        PurchaseRecord("C001", "P004", 5, 1001),
        PurchaseRecord("C001", "P002", 4, 1002),
        PurchaseRecord("C001", "P003", 4, 1003),
        
        # Customer 2: Book reader
        PurchaseRecord("C002", "P005", 4, 1000),
        PurchaseRecord("C002", "P006", 5, 1001),
        
        # Customer 3: Casual buyer
        PurchaseRecord("C003", "P001", 3, 1000),
        PurchaseRecord("C003", "P005", 4, 1001),
        PurchaseRecord("C003", "P007", 5, 1002),
        
        # Customer 4: Accessories focused
        PurchaseRecord("C004", "P007", 5, 1000),
        PurchaseRecord("C004", "P008", 4, 1001),
        PurchaseRecord("C004", "P002", 3, 1002),
        
        # Customer 5: Mixed preferences
        PurchaseRecord("C005", "P001", 4, 1000),
        PurchaseRecord("C005", "P005", 3, 1001),
        PurchaseRecord("C005", "P008", 4, 1002),
    ]
    
    for purchase in purchases_data:
        system.add_purchase(purchase)
    
    system.build_customer_item_matrix()
    
    # Generate recommendations for a customer
    customer_id = "C001"
    print(f"\n{'='*70}")
    print(f"RECOMMENDATIONS FOR CUSTOMER: {customer_id}")
    print(f"{'='*70}\n")
    
    print("1. USER-BASED COLLABORATIVE FILTERING:")
    recs = system.collaborative_filtering_user_based(customer_id)
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    print("\n2. SVD-BASED COLLABORATIVE FILTERING:")
    recs = system.collaborative_filtering_svd(customer_id)
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    print("\n3. CONTENT-BASED FILTERING:")
    recs = system.content_based_filtering(customer_id)
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    print("\n4. HYBRID RECOMMENDATION (ENSEMBLE):")
    recs = system.hybrid_recommendation(customer_id)
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    print("\n5. COLD-START (For new users):")
    recs = system.cold_start_recommendation()
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    print("\n6. COLD-START BY CATEGORY (Electronics only):")
    recs = system.cold_start_recommendation(category_preference="Electronics")
    for product_id, score in recs:
        print(f"   {system.products[product_id].name} - Score: {score:.3f}")
    
    # Save model
    system.save("recommendation_model.json")
    print("\n✓ Model saved to: recommendation_model.json")
