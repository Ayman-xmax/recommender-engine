"""
Data models for the recommendation engine
Simple dataclasses - no external dependencies beyond what's needed
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional
from datetime import datetime


@dataclass
class Product:
    """Product metadata"""
    product_id: str
    name: str
    category: str
    price: float
    features: Dict[str, float] = field(default_factory=dict)
    description: str = ""
    image_url: str = ""
    in_stock: bool = True
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @staticmethod
    def from_dict(data: dict) -> 'Product':
        return Product(**data)


@dataclass
class Purchase:
    """Customer purchase record"""
    customer_id: str
    product_id: str
    rating: float = 1.0
    timestamp: int = None
    quantity: int = 1
    purchase_price: float = 0.0
    notes: str = ""
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = int(datetime.now().timestamp())
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @staticmethod
    def from_dict(data: dict) -> 'Purchase':
        return Purchase(**data)


@dataclass
class Recommendation:
    """Recommendation result"""
    product_id: str
    product_name: str
    score: float
    category: str
    price: float
    reason: str = ""  # Why it was recommended
    confidence: float = 0.0  # 0-1 scale
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @staticmethod
    def from_dict(data: dict) -> 'Recommendation':
        return Recommendation(**data)


@dataclass
class RecommendationResult:
    """Result container for multiple recommendations"""
    customer_id: str
    algorithm: str
    recommendations: List[Recommendation] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    total_time_ms: float = 0.0
    
    def to_dict(self) -> dict:
        return {
            'customer_id': self.customer_id,
            'algorithm': self.algorithm,
            'recommendations': [r.to_dict() for r in self.recommendations],
            'timestamp': self.timestamp,
            'total_time_ms': self.total_time_ms
        }
    
    def to_json(self) -> str:
        import json
        return json.dumps(self.to_dict(), default=str)
