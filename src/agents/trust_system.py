"""
Simple Trust System for PIANO Simulation
Builds on the existing reputation system to provide easy-to-use trust mechanics
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import time
from .reputation_system import ReputationTracker, InteractionType


@dataclass
class TrustLevel:
    """Trust level classification"""
    name: str
    min_score: float
    max_score: float
    color: str
    behavior_modifiers: Dict[str, float]


class SimpleTrustSystem:
    """
    Simple trust system that provides easy access to trust mechanics.
    Wraps the existing reputation system with simplified interfaces.
    """
    
    # Trust level definitions
    TRUST_LEVELS = [
        TrustLevel("nemesis", -1.0, -0.75, "red", {"attack_chance": 0.9, "cooperation_chance": 0.0}),
        TrustLevel("enemy", -0.75, -0.4, "orange", {"attack_chance": 0.7, "cooperation_chance": 0.1}),
        TrustLevel("wary", -0.4, -0.1, "yellow", {"attack_chance": 0.3, "cooperation_chance": 0.3}),
        TrustLevel("neutral", -0.1, 0.3, "white", {"attack_chance": 0.1, "cooperation_chance": 0.5}),
        TrustLevel("ally", 0.3, 0.6, "lightgreen", {"attack_chance": 0.0, "cooperation_chance": 0.8}),
        TrustLevel("trusted", 0.6, 1.0, "green", {"attack_chance": 0.0, "cooperation_chance": 0.95}),
    ]
    
    def __init__(self):
        self.reputation_tracker = ReputationTracker()
        self.trust_history: Dict[str, List[Tuple[float, float]]] = {}  # agent_id -> [(timestamp, trust_score)]
        self.last_update = time.time()
    
    def get_trust_score(self, agent_a: str, agent_b: str) -> float:
        """Get trust score between two agents"""
        return self.reputation_tracker.get_trust_score(agent_a, agent_b)
    
    def get_trust_level(self, agent_a: str, agent_b: str) -> TrustLevel:
        """Get trust level classification between two agents"""
        score = self.get_trust_score(agent_a, agent_b)
        for level in self.TRUST_LEVELS:
            if level.min_score <= score < level.max_score:
                return level
        return self.TRUST_LEVELS[3]  # Default to neutral
    
    def record_interaction(self, from_agent: str, to_agent: str, 
                          interaction_type: InteractionType, details: Dict = None) -> float:
        """Record an interaction and update trust scores"""
        new_score = self.reputation_tracker.record_interaction(from_agent, to_agent, interaction_type, details)
        
        # Record in trust history for both agents
        current_time = time.time()
        for agent in [from_agent, to_agent]:
            if agent not in self.trust_history:
                self.trust_history[agent] = []
            
            # Get the other agent's trust score from this agent's perspective
            other_agent = to_agent if agent == from_agent else from_agent
            trust_score = self.reputation_tracker.get_trust_score(agent, other_agent)
            
            self.trust_history[agent].append((current_time, trust_score))
            
            # Keep only last 50 entries per agent
            if len(self.trust_history[agent]) > 50:
                self.trust_history[agent] = self.trust_history[agent][-50:]
        
        return new_score
    
    def get_trusted_allies(self, agent_id: str, threshold: float = 0.3) -> List[str]:
        """Get list of agents this agent trusts above threshold"""
        return self.reputation_tracker.get_allies(agent_id, threshold)
    
    def get_distrusted_enemies(self, agent_id: str, threshold: float = -0.3) -> List[str]:
        """Get list of agents this agent distrusts below threshold"""
        return self.reputation_tracker.get_enemies(agent_id, threshold)
    
    def should_cooperate(self, agent_a: str, agent_b: str) -> bool:
        """Determine if agent_a should cooperate with agent_b based on trust"""
        trust_level = self.get_trust_level(agent_a, agent_b)
        import random
        return random.random() < trust_level.behavior_modifiers["cooperation_chance"]
    
    def should_attack(self, agent_a: str, agent_b: str) -> bool:
        """Determine if agent_a should attack agent_b based on trust"""
        trust_level = self.get_trust_level(agent_a, agent_b)
        import random
        return random.random() < trust_level.behavior_modifiers["attack_chance"]
    
    def get_trust_summary(self, agent_id: str) -> Dict[str, Dict[str, any]]:
        """Get comprehensive trust summary for an agent"""
        summary = {}
        all_agents = set()
        
        # Get all agents this agent has interacted with
        for key in self.reputation_tracker.reputations.keys():
            if agent_id in key:
                other_agent = key[0] if key[1] == agent_id else key[1]
                all_agents.add(other_agent)
        
        for other_agent in all_agents:
            trust_score = self.get_trust_score(agent_id, other_agent)
            trust_level = self.get_trust_level(agent_id, other_agent)
            
            summary[other_agent] = {
                "trust_score": trust_score,
                "trust_level": trust_level.name,
                "color": trust_level.color,
                "cooperation_chance": trust_level.behavior_modifiers["cooperation_chance"],
                "attack_chance": trust_level.behavior_modifiers["attack_chance"],
                "is_married": self.reputation_tracker.are_married(agent_id, other_agent),
                "total_interactions": self.reputation_tracker.get_reputation(agent_id, other_agent).total_interactions
            }
        
        return summary
    
    def get_trust_trend(self, agent_id: str, other_agent: str, time_window: float = 300.0) -> str:
        """Get trust trend over time (improving, declining, stable)"""
        if agent_id not in self.trust_history:
            return "unknown"
        
        current_time = time.time()
        recent_scores = [
            score for timestamp, score in self.trust_history[agent_id]
            if current_time - timestamp <= time_window and timestamp > 0
        ]
        
        if len(recent_scores) < 2:
            return "insufficient_data"
        
        # Calculate trend
        first_half = recent_scores[:len(recent_scores)//2]
        second_half = recent_scores[len(recent_scores)//2:]
        
        avg_first = sum(first_half) / len(first_half)
        avg_second = sum(second_half) / len(second_half)
        
        if avg_second - avg_first > 0.1:
            return "improving"
        elif avg_second - avg_first < -0.1:
            return "declining"
        else:
            return "stable"
    
    def decay_trust(self, decay_rate: float = 0.01):
        """Gradually decay trust scores toward neutral"""
        self.reputation_tracker.decay_trust(decay_rate)
    
    def get_trust_network(self, agent_id: str) -> Dict[str, List[str]]:
        """Get trust network - who trusts whom"""
        network = {
            "allies": self.get_trusted_allies(agent_id),
            "enemies": self.get_distrusted_enemies(agent_id),
            "neutral": []
        }
        
        # Find neutral relationships
        all_agents = set()
        for key in self.reputation_tracker.reputations.keys():
            if agent_id in key:
                other_agent = key[0] if key[1] == agent_id else key[1]
                all_agents.add(other_agent)
        
        for other_agent in all_agents:
            trust_score = self.get_trust_score(agent_id, other_agent)
            if -0.1 <= trust_score <= 0.3:  # Neutral range
                network["neutral"].append(other_agent)
        
        return network
    
    def can_communicate(self, agent_a: str, agent_b: str, max_range: int = 10) -> bool:
        """Check if agents can communicate based on distance (placeholder for now)"""
        # This would integrate with the world system to check actual distance
        # For now, assume they can communicate if they're within range
        return True  # Placeholder - would check actual world distance
    
    def get_communication_trust_modifier(self, agent_a: str, agent_b: str) -> float:
        """Get trust-based modifier for communication effectiveness"""
        trust_score = self.get_trust_score(agent_a, agent_b)
        
        # Trust affects how likely messages are to be believed
        if trust_score > 0.5:
            return 1.2  # 20% more likely to believe
        elif trust_score > 0.0:
            return 1.0  # Normal belief
        elif trust_score > -0.3:
            return 0.8  # 20% less likely to believe
        else:
            return 0.6  # 40% less likely to believe
    
    def update(self):
        """Update trust system (call periodically)"""
        current_time = time.time()
        if current_time - self.last_update > 60.0:  # Update every minute
            self.decay_trust()
            self.last_update = current_time
