"""
Business System for PIANO Simulation
Handles business creation, operation, and management
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
import time
import random


@dataclass
class Business:
    """Represents a business entity"""
    business_id: str
    owner_id: str
    business_type: str
    location: Tuple[int, int]
    name: str
    
    # Business state
    inventory: Dict[str, int] = field(default_factory=dict)
    employees: List[str] = field(default_factory=list)
    customers: List[str] = field(default_factory=list)
    
    # Financials
    revenue: float = 0.0
    expenses: float = 0.0
    profit: float = 0.0
    capital: float = 100.0  # Starting capital
    
    # Business metrics
    reputation: float = 0.5
    efficiency: float = 0.5
    market_share: float = 0.0
    
    # Operational
    is_active: bool = True
    created_tick: int = 0
    last_update: float = field(default_factory=time.time)


@dataclass
class BusinessOpportunity:
    """Represents a business opportunity"""
    business_type: str
    location: Tuple[int, int]
    market_demand: float
    competition_level: float
    required_capital: float
    estimated_profit: float
    risk_level: float


class BusinessSystem:
    """
    Manages business creation, operation, and competition
    """
    
    BUSINESS_TYPES = {
        "mining": {
            "description": "Extract resources from the ground",
            "required_resources": {"wood": 5, "stone": 3, "iron": 2},
            "output_resources": ["stone", "iron", "diamond"],
            "base_profit": 1.2,
            "risk": 0.3
        },
        "manufacturing": {
            "description": "Transform raw materials into finished goods",
            "required_resources": {"wood": 3, "stone": 5, "iron": 3},
            "output_resources": ["luxury", "knowledge"],
            "base_profit": 1.5,
            "risk": 0.4
        },
        "services": {
            "description": "Provide services to other agents",
            "required_resources": {"wood": 2, "stone": 1},
            "output_resources": ["knowledge"],
            "base_profit": 1.8,
            "risk": 0.2
        },
        "trade": {
            "description": "Buy and sell goods for profit",
            "required_resources": {"wood": 1, "stone": 1},
            "output_resources": ["food", "wood", "stone", "iron"],
            "base_profit": 1.3,
            "risk": 0.5
        },
        "research": {
            "description": "Develop new technologies and knowledge",
            "required_resources": {"wood": 2, "stone": 1, "knowledge": 1},
            "output_resources": ["knowledge"],
            "base_profit": 2.0,
            "risk": 0.6
        },
        "entertainment": {
            "description": "Provide entertainment and cultural activities",
            "required_resources": {"wood": 3, "stone": 2},
            "output_resources": ["luxury"],
            "base_profit": 1.6,
            "risk": 0.3
        }
    }
    
    def __init__(self):
        self.businesses: Dict[str, Business] = {}
        self.business_opportunities: List[BusinessOpportunity] = []
        self.market_competition: Dict[str, int] = {}  # business_type -> number of businesses
        self.last_update = time.time()
    
    def create_business(self, owner_id: str, business_type: str, location: Tuple[int, int], 
                       name: str = None) -> Optional[Business]:
        """Create a new business"""
        if business_type not in self.BUSINESS_TYPES:
            return None
        
        # Generate business ID
        business_id = f"{business_type}_{owner_id}_{int(time.time())}"
        
        # Create business name if not provided
        if name is None:
            name = f"{business_type.title()} Business"
        
        # Create business
        business = Business(
            business_id=business_id,
            owner_id=owner_id,
            business_type=business_type,
            location=location,
            name=name,
            created_tick=int(time.time())
        )
        
        # Add to system
        self.businesses[business_id] = business
        
        # Update competition tracking
        self.market_competition[business_type] = self.market_competition.get(business_type, 0) + 1
        
        return business
    
    def close_business(self, business_id: str) -> bool:
        """Close a business"""
        if business_id not in self.businesses:
            return False
        
        business = self.businesses[business_id]
        business.is_active = False
        
        # Update competition tracking
        self.market_competition[business.business_type] = max(0, self.market_competition.get(business.business_type, 1) - 1)
        
        return True
    
    def get_business_opportunities(self, location: Tuple[int, int], 
                                 market_demand: Dict[str, float] = None) -> List[BusinessOpportunity]:
        """Get business opportunities at a location"""
        opportunities = []
        
        for business_type, config in self.BUSINESS_TYPES.items():
            # Calculate market demand for this business type
            demand = self._calculate_market_demand(business_type, market_demand)
            
            # Calculate competition level
            competition = self.market_competition.get(business_type, 0)
            competition_level = min(1.0, competition / 5.0)  # Max competition at 5 businesses
            
            # Calculate required capital
            required_capital = sum(config["required_resources"].values()) * 10.0
            
            # Estimate profit potential
            estimated_profit = config["base_profit"] * demand * (1.0 - competition_level * 0.5)
            
            # Calculate risk level
            risk_level = config["risk"] + competition_level * 0.2
            
            opportunity = BusinessOpportunity(
                business_type=business_type,
                location=location,
                market_demand=demand,
                competition_level=competition_level,
                required_capital=required_capital,
                estimated_profit=estimated_profit,
                risk_level=risk_level
            )
            
            opportunities.append(opportunity)
        
        return sorted(opportunities, key=lambda x: x.estimated_profit, reverse=True)
    
    def _calculate_market_demand(self, business_type: str, market_demand: Dict[str, float] = None) -> float:
        """Calculate market demand for a business type"""
        if market_demand is None:
            return 0.5  # Default demand
        
        config = self.BUSINESS_TYPES.get(business_type, {})
        output_resources = config.get("output_resources", [])
        
        if not output_resources:
            return 0.5
        
        # Average demand for output resources
        total_demand = sum(market_demand.get(resource, 0.5) for resource in output_resources)
        return total_demand / len(output_resources)
    
    def update_business(self, business_id: str, market_conditions: Dict[str, Any] = None) -> bool:
        """Update a business's performance"""
        if business_id not in self.businesses:
            return False
        
        business = self.businesses[business_id]
        if not business.is_active:
            return False
        
        # Get business configuration
        config = self.BUSINESS_TYPES.get(business.business_type, {})
        
        # Calculate revenue based on market conditions
        base_revenue = config.get("base_profit", 1.0) * 10.0
        market_multiplier = market_conditions.get("demand_multiplier", 1.0) if market_conditions else 1.0
        competition_penalty = self.market_competition.get(business.business_type, 1) * 0.1
        
        revenue = base_revenue * market_multiplier * (1.0 - competition_penalty)
        
        # Calculate expenses
        base_expenses = sum(config.get("required_resources", {}).values()) * 2.0
        efficiency_factor = business.efficiency
        expenses = base_expenses * (2.0 - efficiency_factor)
        
        # Update business metrics
        business.revenue = revenue
        business.expenses = expenses
        business.profit = revenue - expenses
        business.capital += business.profit
        
        # Update reputation based on performance
        if business.profit > 0:
            business.reputation = min(1.0, business.reputation + 0.01)
        else:
            business.reputation = max(0.0, business.reputation - 0.02)
        
        # Update efficiency based on reputation
        business.efficiency = 0.3 + (business.reputation * 0.7)
        
        business.last_update = time.time()
        
        return True
    
    def get_businesses_by_owner(self, owner_id: str) -> List[Business]:
        """Get all businesses owned by an agent"""
        return [business for business in self.businesses.values() 
                if business.owner_id == owner_id and business.is_active]
    
    def get_businesses_by_type(self, business_type: str) -> List[Business]:
        """Get all businesses of a specific type"""
        return [business for business in self.businesses.values() 
                if business.business_type == business_type and business.is_active]
    
    def get_businesses_near_location(self, location: Tuple[int, int], radius: int = 10) -> List[Business]:
        """Get businesses near a location"""
        nearby_businesses = []
        for business in self.businesses.values():
            if not business.is_active:
                continue
            
            distance = ((business.location[0] - location[0]) ** 2 + 
                       (business.location[1] - location[1]) ** 2) ** 0.5
            
            if distance <= radius:
                nearby_businesses.append(business)
        
        return nearby_businesses
    
    def hire_employee(self, business_id: str, employee_id: str) -> bool:
        """Hire an employee for a business"""
        if business_id not in self.businesses:
            return False
        
        business = self.businesses[business_id]
        if employee_id not in business.employees:
            business.employees.append(employee_id)
            return True
        
        return False
    
    def fire_employee(self, business_id: str, employee_id: str) -> bool:
        """Fire an employee from a business"""
        if business_id not in self.businesses:
            return False
        
        business = self.businesses[business_id]
        if employee_id in business.employees:
            business.employees.remove(employee_id)
            return True
        
        return False
    
    def add_customer(self, business_id: str, customer_id: str) -> bool:
        """Add a customer to a business"""
        if business_id not in self.businesses:
            return False
        
        business = self.businesses[business_id]
        if customer_id not in business.customers:
            business.customers.append(customer_id)
            return True
        
        return False
    
    def get_business_performance(self, business_id: str) -> Dict[str, Any]:
        """Get performance metrics for a business"""
        if business_id not in self.businesses:
            return {}
        
        business = self.businesses[business_id]
        
        return {
            "business_id": business.business_id,
            "owner_id": business.owner_id,
            "business_type": business.business_type,
            "name": business.name,
            "location": business.location,
            "revenue": business.revenue,
            "expenses": business.expenses,
            "profit": business.profit,
            "capital": business.capital,
            "reputation": business.reputation,
            "efficiency": business.efficiency,
            "market_share": business.market_share,
            "employee_count": len(business.employees),
            "customer_count": len(business.customers),
            "is_active": business.is_active,
            "created_tick": business.created_tick
        }
    
    def get_market_analysis(self) -> Dict[str, Any]:
        """Get market analysis for all business types"""
        analysis = {}
        
        for business_type in self.BUSINESS_TYPES.keys():
            businesses = self.get_businesses_by_type(business_type)
            total_revenue = sum(business.revenue for business in businesses)
            total_profit = sum(business.profit for business in businesses)
            avg_reputation = sum(business.reputation for business in businesses) / max(1, len(businesses))
            
            analysis[business_type] = {
                "business_count": len(businesses),
                "total_revenue": total_revenue,
                "total_profit": total_profit,
                "average_reputation": avg_reputation,
                "market_competition": self.market_competition.get(business_type, 0),
                "market_share": len(businesses) / max(1, sum(self.market_competition.values()))
            }
        
        return analysis
    
    def update_all_businesses(self, market_conditions: Dict[str, Any] = None):
        """Update all active businesses"""
        for business_id in self.businesses.keys():
            self.update_business(business_id, market_conditions)
    
    def tick(self):
        """Advance business system tick"""
        current_time = time.time()
        if current_time - self.last_update < 1.0:  # Update every second
            return
        
        # Update all businesses
        self.update_all_businesses()
        
        # Update market competition tracking
        self._update_market_competition()
        
        self.last_update = current_time
    
    def _update_market_competition(self):
        """Update market competition tracking"""
        competition = {}
        for business in self.businesses.values():
            if business.is_active:
                competition[business.business_type] = competition.get(business.business_type, 0) + 1
        
        self.market_competition = competition
