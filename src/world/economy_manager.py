"""
Economy Manager for PIANO Simulation
Phase 1 scaffolding for complex resource economy with consumption, supply, and demand tracking.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, Any, List, Tuple


@dataclass
class AgentEconomyLedger:
    """Economic snapshot for a single agent"""
    agent_id: str
    inventory: Dict[str, int] = field(default_factory=dict)
    resource_needs: Dict[str, int] = field(default_factory=dict)
    production_capacity: Dict[str, int] = field(default_factory=dict)
    trade_surplus: Dict[str, int] = field(default_factory=dict)
    trade_deficit: Dict[str, int] = field(default_factory=dict)
    last_update: float = field(default_factory=time.time)


class EconomyManager:
    """Tracks resource supply/demand and projects trade opportunities"""
    
    CORE_RESOURCES = ("food", "wood", "stone", "iron", "diamond", "luxury", "knowledge")
    BUSINESS_TYPES = ("mining", "manufacturing", "services", "trade", "research", "entertainment")
    SERVICE_TYPES = ("protection", "labor", "entertainment", "transportation", "consultation")
    
    def __init__(self):
        self.agent_ledgers: Dict[str, AgentEconomyLedger] = {}
        self.global_supply: Dict[str, int] = {res: 0 for res in self.CORE_RESOURCES}
        self.global_demand: Dict[str, int] = {res: 0 for res in self.CORE_RESOURCES}
        self.market_prices: Dict[str, float] = {res: 1.0 for res in self.CORE_RESOURCES}
        
        # Enhanced consumption patterns
        self.base_consumption: Dict[str, int] = {
            "food": 2,
            "wood": 1,
            "stone": 1,
            "iron": 0,
            "diamond": 0,
            "luxury": 0,
            "knowledge": 0,
        }
        
        # Business and service costs
        self.maintenance_costs: Dict[str, int] = {
            "shelter": 1,
            "infrastructure": 1,
            "business": 2,
        }
        
        # Economic indicators
        self.gdp = 0.0
        self.inflation_rate = 0.0
        self.unemployment_rate = 0.0
        self.trade_volume = 0.0
        
        # Market dynamics
        self.market_volatility = {res: 0.1 for res in self.CORE_RESOURCES}
        self.speculation_levels = {res: 0.0 for res in self.CORE_RESOURCES}
        
        self.last_tick = time.time()
    
    def register_agent(self, agent_id: str):
        """Ensure agent ledger exists"""
        if agent_id not in self.agent_ledgers:
            self.agent_ledgers[agent_id] = AgentEconomyLedger(agent_id=agent_id)
    
    def update_agent(self, agent_state: Any):
        """
        Update ledger data using current agent state.
        Also refresh agent_state economic fields for quick access.
        """
        self.register_agent(agent_state.agent_id)
        ledger = self.agent_ledgers[agent_state.agent_id]
        
        ledger.inventory = dict(agent_state.inventory)
        ledger.resource_needs = self._evaluate_needs(agent_state)
        ledger.production_capacity = dict(agent_state.production_assignments or {})
        ledger.trade_surplus, ledger.trade_deficit = self._compute_trade_position(agent_state, ledger.resource_needs)
        ledger.last_update = time.time()
        
        # Update aggregate supply/demand tallies
        for resource in self.CORE_RESOURCES:
            surplus = ledger.trade_surplus.get(resource, 0)
            deficit = ledger.trade_deficit.get(resource, 0)
            self.global_supply[resource] += surplus
            self.global_demand[resource] += deficit
        
        # Push snapshot to agent state for planners
        agent_state.resource_needs = ledger.resource_needs
        agent_state.economic_profile = {
            "market_prices": dict(self.market_prices),
            "base_consumption": dict(self.base_consumption),
            "maintenance": dict(self.maintenance_costs),
            "trade_surplus": dict(ledger.trade_surplus),
            "trade_deficit": dict(ledger.trade_deficit),
        }
    
    def _evaluate_needs(self, agent_state: Any) -> Dict[str, int]:
        """
        Calculate immediate resource needs based on inventory, consumption and shelter upkeep.
        """
        needs: Dict[str, int] = {}
        
        for resource, baseline in self.base_consumption.items():
            have = agent_state.inventory.get(resource, 0)
            deficit = max(0, baseline - have)
            needs[resource] = deficit
        
        # Shelter maintenance consumes wood or stone depending on material
        shelter_material = agent_state.shelter_material
        upkeep_resource = "stone" if shelter_material == "stone" else "wood"
        upkeep_cost = self.maintenance_costs["shelter"]
        available = agent_state.inventory.get(upkeep_resource, 0)
        if available < upkeep_cost:
            needs[upkeep_resource] = needs.get(upkeep_resource, 0) + (upkeep_cost - available)
        
        return needs
    
    def _compute_trade_position(self, agent_state: Any, needs: Dict[str, int]) -> Tuple[Dict[str, int], Dict[str, int]]:
        """Determine surplus and deficit resources for trade negotiation"""
        surplus: Dict[str, int] = {}
        deficit: Dict[str, int] = {}
        
        for resource in self.CORE_RESOURCES:
            amount = agent_state.inventory.get(resource, 0)
            required = max(self.base_consumption.get(resource, 0), needs.get(resource, 0))
            net = amount - required
            if net > 0:
                surplus[resource] = net
            elif net < 0:
                deficit[resource] = abs(net)
        
        return surplus, deficit
    
    def tick(self):
        """Advance economy tick, adjust prices using aggregate supply/demand"""
        now = time.time()
        # Avoid spamming adjustments multiple times per second
        if now - self.last_tick < 0.5:
            return
        
        for resource in self.CORE_RESOURCES:
            supply = max(1, self.global_supply.get(resource, 0))
            demand = max(1, self.global_demand.get(resource, 0))
            price = self.market_prices[resource]
            
            pressure = demand / supply
            if pressure > 1.1:
                price *= min(1.0 + (pressure - 1.0) * 0.2, 1.25)
            elif pressure < 0.9:
                price *= max(0.8, 1.0 - (1.0 - pressure) * 0.2)
            
            self.market_prices[resource] = round(max(0.2, min(price, 5.0)), 2)
            # Reset supply/demand for next cycle
            self.global_supply[resource] = 0
            self.global_demand[resource] = 0
        
        # Update economic indicators
        self.update_economic_indicators()
        
        self.last_tick = now
    
    def get_market_snapshot(self) -> Dict[str, Any]:
        """Return current market metrics"""
        return {
            "prices": dict(self.market_prices),
            "supply": dict(self.global_supply),
            "demand": dict(self.global_demand),
            "agents": len(self.agent_ledgers),
        }
    
    def get_agent_report(self, agent_id: str) -> Dict[str, Any]:
        """Return agent-specific economic data"""
        ledger = self.agent_ledgers.get(agent_id)
        if not ledger:
            return {}
        
        return {
            "inventory": dict(ledger.inventory),
            "needs": dict(ledger.resource_needs),
            "surplus": dict(ledger.trade_surplus),
            "deficit": dict(ledger.trade_deficit),
            "production": dict(ledger.production_capacity),
            "last_update": ledger.last_update,
        }
    
    def generate_economy_report(self) -> Dict[str, Any]:
        """Summarize the economy for logging or visualization"""
        return {
            "market_snapshot": self.get_market_snapshot(),
            "economic_indicators": {
                "gdp": self.gdp,
                "inflation_rate": self.inflation_rate,
                "unemployment_rate": self.unemployment_rate,
                "trade_volume": self.trade_volume,
            },
            "agent_ledgers": {
                agent_id: {
                    "needs": list(ledger.resource_needs.items()),
                    "surplus": list(ledger.trade_surplus.items()),
                    "deficit": list(ledger.trade_deficit.items()),
                }
                for agent_id, ledger in self.agent_ledgers.items()
            }
        }
    
    def calculate_market_opportunity(self, agent_id: str, resource: str) -> float:
        """Calculate market opportunity score for a resource"""
        if resource not in self.CORE_RESOURCES:
            return 0.0
        
        # Get agent's current position
        ledger = self.agent_ledgers.get(agent_id)
        if not ledger:
            return 0.0
        
        # Calculate opportunity based on supply/demand imbalance
        supply = self.global_supply.get(resource, 0)
        demand = self.global_demand.get(resource, 0)
        
        if supply == 0 and demand > 0:
            return 1.0  # High opportunity - no supply, high demand
        elif supply > 0 and demand > 0:
            ratio = demand / supply
            return min(1.0, ratio - 1.0)  # Opportunity based on demand/supply ratio
        else:
            return 0.0  # No opportunity
    
    def get_business_opportunities(self, agent_id: str) -> List[Dict[str, Any]]:
        """Get business opportunities for an agent"""
        opportunities = []
        
        # Check each business type
        for business_type in self.BUSINESS_TYPES:
            opportunity_score = self._calculate_business_opportunity(agent_id, business_type)
            if opportunity_score > 0.3:  # Only show viable opportunities
                opportunities.append({
                    "type": business_type,
                    "score": opportunity_score,
                    "required_resources": self._get_business_requirements(business_type),
                    "potential_profit": self._estimate_business_profit(business_type),
                })
        
        return sorted(opportunities, key=lambda x: x["score"], reverse=True)
    
    def _calculate_business_opportunity(self, agent_id: str, business_type: str) -> float:
        """Calculate opportunity score for a specific business type"""
        # This would analyze market conditions, competition, and agent capabilities
        # For now, return a simple heuristic
        base_score = 0.5
        
        # Adjust based on market conditions
        if business_type == "mining":
            # High opportunity if basic resources are in demand
            demand_score = sum(self.global_demand.values()) / len(self.CORE_RESOURCES)
            base_score += demand_score * 0.3
        elif business_type == "services":
            # High opportunity if there are many agents but few service providers
            agent_count = len(self.agent_ledgers)
            base_score += min(0.3, agent_count * 0.05)
        
        return min(1.0, base_score)
    
    def _get_business_requirements(self, business_type: str) -> Dict[str, int]:
        """Get resource requirements for starting a business"""
        requirements = {
            "mining": {"wood": 5, "stone": 3, "iron": 2},
            "manufacturing": {"wood": 3, "stone": 5, "iron": 3},
            "services": {"wood": 2, "stone": 1},
            "trade": {"wood": 1, "stone": 1},
            "research": {"wood": 2, "stone": 1, "knowledge": 1},
            "entertainment": {"wood": 3, "stone": 2},
        }
        return requirements.get(business_type, {})
    
    def _estimate_business_profit(self, business_type: str) -> float:
        """Estimate potential profit for a business type"""
        # Simple profit estimation based on market prices
        profit_multipliers = {
            "mining": 1.2,
            "manufacturing": 1.5,
            "services": 1.8,
            "trade": 1.3,
            "research": 2.0,
            "entertainment": 1.6,
        }
        return profit_multipliers.get(business_type, 1.0)
    
    def update_economic_indicators(self):
        """Update economic indicators based on current state"""
        # Calculate GDP (sum of all agent wealth)
        total_wealth = 0.0
        for ledger in self.agent_ledgers.values():
            agent_wealth = sum(ledger.inventory.values())
            total_wealth += agent_wealth
        
        self.gdp = total_wealth
        
        # Calculate inflation (price level changes)
        if hasattr(self, '_previous_prices'):
            total_price_change = 0.0
            for resource in self.CORE_RESOURCES:
                if resource in self._previous_prices:
                    price_change = (self.market_prices[resource] - self._previous_prices[resource]) / self._previous_prices[resource]
                    total_price_change += price_change
            self.inflation_rate = total_price_change / len(self.CORE_RESOURCES)
        
        # Store current prices for next calculation
        self._previous_prices = dict(self.market_prices)
        
        # Calculate unemployment (simplified - agents without work)
        # This would need integration with the business system
        self.unemployment_rate = 0.1  # Placeholder
        
        # Calculate trade volume
        self.trade_volume = sum(self.global_supply.values()) + sum(self.global_demand.values())
