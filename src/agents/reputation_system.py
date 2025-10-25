"""
Reputation and Trust System for PIANO Simulation
Tracks agent-to-agent trust scores and interaction history
"""

from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from collections import deque
import time
from enum import Enum


class InteractionType(Enum):
    """Types of interactions that affect reputation"""
    # Basic Actions - Requesting
    REQUESTED_RESOURCE = "requested_resource"
    REQUESTED_HELP = "requested_help"
    REQUESTED_MEETING = "requested_meeting"
    REQUESTED_PROTECTION = "requested_protection"
    
    # Basic Actions - Responding
    GAVE_FOOD = "gave_food"
    GAVE_RESOURCES = "gave_resources"
    GAVE_HELP = "gave_help"
    ACCEPTED_REQUEST = "accepted_request"
    REJECTED_REQUEST = "rejected_request"
    
    # Social Actions
    GREETED = "greeted"
    APOLOGIZED = "apologized"
    COMPLAINED = "complained"
    JOKED = "joked"
    PROPOSED_MARRIAGE = "proposed_marriage"
    ACCEPTED_MARRIAGE = "accepted_marriage"
    
    # Hostile Actions
    THREAT_MADE = "threat_made"
    INSULT_GIVEN = "insult_given"
    YELLED_AT = "yelled_at"
    
    # Political & Strategic Actions - Diplomacy
    FORMED_ALLIANCE = "formed_alliance"
    INVITED_MEETING = "invited_meeting"
    DECLINED_MEETING = "declined_meeting"
    HOSTED_MEETING = "hosted_meeting"
    ATTENDED_MEETING = "attended_meeting"
    SENT_REPRESENTATIVE = "sent_representative"
    GAVE_SPEECH = "gave_speech"
    
    # Political & Strategic Actions - Subterfuge
    SHARED_SECRET = "shared_secret"
    SPREAD_RUMOR = "spread_rumor"
    SPREAD_PROPAGANDA = "spread_propaganda"
    LIED_TO = "lied_to"
    EXPOSED_SECRET = "exposed_secret"
    ACCUSED = "accused"
    
    # Political & Strategic Actions - Declarations
    MADE_ANNOUNCEMENT = "made_announcement"
    DECLARED_WAR = "declared_war"
    DECLARED_INDEPENDENCE = "declared_independence"
    DECLARED_ENEMY = "declared_enemy"
    
    # Political & Strategic Actions - Negotiation
    NEGOTIATED_TRADE = "negotiated_trade"
    NEGOTIATED_BOUNTY = "negotiated_bounty"
    REQUESTED_EXTRADITION = "requested_extradition"
    REJECTED_EXTRADITION = "rejected_extradition"
    OFFERED_TRADE = "offered_trade"
    OFFERED_PRISONER_TRADE = "offered_prisoner_trade"
    
    # Legacy interactions
    BETRAYED = "betrayed"
    HELPED = "helped"
    TRADED_FAIRLY = "traded_fairly"
    BROKE_PROMISE = "broke_promise"
    KEPT_PROMISE = "kept_promise"
    ATTACKED = "attacked"
    DEFENDED = "defended"
    REFUSED_HELP = "refused_help"
    REQUESTED_AID = "requested_aid"
    REJECTED_AID = "rejected_aid"
    GAVE_AID = "gave_aid"
    REJECTED_ALLIANCE = "rejected_alliance"
    DECLARED_PEACE = "declared_peace"


@dataclass
class Interaction:
    """Record of a single interaction between agents"""
    timestamp: float
    interaction_type: InteractionType
    from_agent: str
    to_agent: str
    trust_delta: float
    details: Dict = field(default_factory=dict)


@dataclass
class AgentReputation:
    """Reputation data for a specific agent pair"""
    agent_a: str
    agent_b: str
    trust_score: float = 0.0  # -1.0 (enemy) to +1.0 (ally)
    interaction_history: deque = field(default_factory=lambda: deque(maxlen=10))
    
    # Special relationships
    is_married: bool = False
    marriage_tick: int = 0
    
    # Tracking
    total_interactions: int = 0
    last_interaction_time: float = 0.0


class ReputationTracker:
    """
    Manages trust scores and interaction history between all agents.
    Simple system that tracks last 10 interactions per agent pair.
    """
    
    # Trust deltas for different interactions
    TRUST_DELTAS = {
        # Basic Actions - Requesting
        InteractionType.REQUESTED_RESOURCE: +0.02,
        InteractionType.REQUESTED_HELP: +0.02,
        InteractionType.REQUESTED_MEETING: +0.05,
        InteractionType.REQUESTED_PROTECTION: +0.08,
        
        # Basic Actions - Responding
        InteractionType.GAVE_FOOD: +0.2,
        InteractionType.GAVE_RESOURCES: +0.15,
        InteractionType.GAVE_HELP: +0.2,
        InteractionType.ACCEPTED_REQUEST: +0.1,
        InteractionType.REJECTED_REQUEST: -0.1,
        
        # Social Actions
        InteractionType.GREETED: +0.05,
        InteractionType.APOLOGIZED: +0.1,
        InteractionType.COMPLAINED: -0.05,
        InteractionType.JOKED: +0.03,
        InteractionType.PROPOSED_MARRIAGE: +0.2,
        InteractionType.ACCEPTED_MARRIAGE: +0.5,
        
        # Hostile Actions
        InteractionType.THREAT_MADE: -0.15,
        InteractionType.INSULT_GIVEN: -0.1,
        InteractionType.YELLED_AT: -0.08,
        
        # Political & Strategic Actions - Diplomacy
        InteractionType.FORMED_ALLIANCE: +0.25,
        InteractionType.INVITED_MEETING: +0.05,
        InteractionType.DECLINED_MEETING: -0.05,
        InteractionType.HOSTED_MEETING: +0.07,
        InteractionType.ATTENDED_MEETING: +0.04,
        InteractionType.SENT_REPRESENTATIVE: +0.03,
        InteractionType.GAVE_SPEECH: +0.06,
        
        # Political & Strategic Actions - Subterfuge
        InteractionType.SHARED_SECRET: +0.12,
        InteractionType.SPREAD_RUMOR: -0.12,
        InteractionType.SPREAD_PROPAGANDA: -0.1,
        InteractionType.LIED_TO: -0.3,
        InteractionType.EXPOSED_SECRET: +0.05,
        InteractionType.ACCUSED: -0.15,
        
        # Political & Strategic Actions - Declarations
        InteractionType.MADE_ANNOUNCEMENT: +0.02,
        InteractionType.DECLARED_WAR: -0.45,
        InteractionType.DECLARED_INDEPENDENCE: -0.2,
        InteractionType.DECLARED_ENEMY: -0.3,
        
        # Political & Strategic Actions - Negotiation
        InteractionType.NEGOTIATED_TRADE: +0.1,
        InteractionType.NEGOTIATED_BOUNTY: +0.08,
        InteractionType.REQUESTED_EXTRADITION: -0.05,
        InteractionType.REJECTED_EXTRADITION: -0.12,
        InteractionType.OFFERED_TRADE: +0.08,
        InteractionType.OFFERED_PRISONER_TRADE: +0.15,
        
    }
    
    def __init__(self):
        # Key: (agent_a, agent_b) tuple (sorted alphabetically)
        self.reputations: Dict[Tuple[str, str], AgentReputation] = {}
        self.all_interactions: List[Interaction] = []
        self.band_thresholds = [
            (-1.0, -0.75, "nemesis"),
            (-0.75, -0.4, "enemy"),
            (-0.4, -0.1, "wary"),
            (-0.1, 0.3, "neutral"),
            (0.3, 0.6, "ally"),
            (0.6, 1.01, "trusted"),
        ]
    
    def _get_pair_key(self, agent_a: str, agent_b: str) -> Tuple[str, str]:
        """Get sorted tuple key for agent pair"""
        return tuple(sorted([agent_a, agent_b]))
    
    def get_reputation(self, agent_a: str, agent_b: str) -> AgentReputation:
        """Get or create reputation record for agent pair"""
        key = self._get_pair_key(agent_a, agent_b)
        if key not in self.reputations:
            self.reputations[key] = AgentReputation(agent_a=key[0], agent_b=key[1])
        return self.reputations[key]
    
    def get_trust_score(self, agent_a: str, agent_b: str) -> float:
        """Get trust score from agent_a's perspective toward agent_b"""
        rep = self.get_reputation(agent_a, agent_b)
        return rep.trust_score
    
    def record_interaction(self, from_agent: str, to_agent: str, 
                          interaction_type: InteractionType,
                          details: Dict = None) -> float:
        """
        Record an interaction and update trust score.
        Returns the new trust score.
        """
        if details is None:
            details = {}
        
        # Get trust delta for this interaction type
        trust_delta = self.TRUST_DELTAS.get(interaction_type, 0.0)
        
        # Create interaction record
        interaction = Interaction(
            timestamp=time.time(),
            interaction_type=interaction_type,
            from_agent=from_agent,
            to_agent=to_agent,
            trust_delta=trust_delta,
            details=details
        )
        
        # Update reputation
        rep = self.get_reputation(from_agent, to_agent)
        rep.trust_score = max(-1.0, min(1.0, rep.trust_score + trust_delta))
        rep.interaction_history.append(interaction)
        rep.total_interactions += 1
        rep.last_interaction_time = time.time()
        
        # Store in global history
        self.all_interactions.append(interaction)
        
        return rep.trust_score
    
    def get_trust_band_label(self, trust_score: float) -> str:
        """Get qualitative trust band for score"""
        for lower, upper, label in self.band_thresholds:
            if lower <= trust_score < upper:
                return label
        return "neutral"
    
    def get_trust_band(self, agent_a: str, agent_b: str) -> str:
        """Get trust band for two agents"""
        score = self.get_trust_score(agent_a, agent_b)
        return self.get_trust_band_label(score)
    
    def get_relationship_snapshot(self, agent_a: str) -> Dict[str, Dict[str, Any]]:
        """Get structured snapshot of all relationships for agent_a"""
        snapshot = {}
        for key, rep in self.reputations.items():
            if agent_a not in key:
                continue
            other = key[0] if key[1] == agent_a else key[1]
            snapshot[other] = {
                "trust": rep.trust_score,
                "band": self.get_trust_band_label(rep.trust_score),
                "interactions": list(rep.interaction_history),
                "total_interactions": rep.total_interactions,
                "last_interaction_time": rep.last_interaction_time,
                "is_married": rep.is_married,
            }
        return snapshot
    
    def set_married(self, agent_a: str, agent_b: str, current_tick: int):
        """Mark two agents as married (unbreakable bond)"""
        rep = self.get_reputation(agent_a, agent_b)
        rep.is_married = True
        rep.marriage_tick = current_tick
        # Marriage sets trust to maximum
        rep.trust_score = 1.0
    
    def are_married(self, agent_a: str, agent_b: str) -> bool:
        """Check if two agents are married"""
        rep = self.get_reputation(agent_a, agent_b)
        return rep.is_married
    
    def get_recent_interactions(self, agent_a: str, agent_b: str, 
                               count: int = 5) -> List[Interaction]:
        """Get N most recent interactions between two agents"""
        rep = self.get_reputation(agent_a, agent_b)
        history = list(rep.interaction_history)
        return history[-count:]
    
    def get_agent_reputation_summary(self, agent_id: str) -> Dict[str, float]:
        """
        Get trust scores with all other agents.
        Returns dict: {other_agent_id: trust_score}
        """
        summary = {}
        for key, rep in self.reputations.items():
            if agent_id in key:
                other_agent = key[0] if key[1] == agent_id else key[1]
                summary[other_agent] = rep.trust_score
        return summary
    
    def get_allies(self, agent_id: str, threshold: float = 0.4) -> List[str]:
        """Get list of agents this agent trusts (above threshold)"""
        summary = self.get_agent_reputation_summary(agent_id)
        return [agent for agent, trust in summary.items() if trust >= threshold]
    
    def get_enemies(self, agent_id: str, threshold: float = -0.3) -> List[str]:
        """Get list of agents this agent distrusts (below threshold)"""
        summary = self.get_agent_reputation_summary(agent_id)
        return [agent for agent, trust in summary.items() if trust <= threshold]
    
    def decay_trust(self, decay_rate: float = 0.01):
        """
        Gradually decay all trust scores toward neutral (0.0).
        Call periodically to make old interactions matter less.
        """
        for rep in self.reputations.values():
            if rep.is_married:
                continue  # Married agents maintain trust
            
            # Decay toward zero
            if rep.trust_score > 0:
                rep.trust_score = max(0.0, rep.trust_score - decay_rate)
            elif rep.trust_score < 0:
                rep.trust_score = min(0.0, rep.trust_score + decay_rate)
    
    def clear_old_interactions(self, max_age_seconds: float = 3600):
        """Remove very old interactions from global history"""
        current_time = time.time()
        self.all_interactions = [
            i for i in self.all_interactions 
            if current_time - i.timestamp < max_age_seconds
        ]
    
    def detect_lie(self, detector_agent: str, personality_flags: List[str]) -> float:
        """
        Calculate probability that an agent detects a lie.
        Returns: 0.0 to 1.0 probability
        """
        base_detection = 0.3  # 30% base chance
        
        # Personality modifiers
        if "journalist" in personality_flags:
            base_detection += 0.4  # 70% total
        if "paranoid" in personality_flags:
            base_detection += 0.2  # 50% base or 90% with journalist
        if "trusting" in personality_flags:
            base_detection -= 0.2  # 10% (very gullible)
        
        return max(0.0, min(1.0, base_detection))
