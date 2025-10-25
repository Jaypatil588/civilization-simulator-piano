"""
Combat and Faction System for PIANO Simulation
Implements attack, defense, and faction mechanics
"""

from typing import Dict, Any, Tuple, Optional
import random
from .shelter_utils import get_effective_protection


class CombatSystem:
    """Handles combat calculations and faction management"""
    
    # Tool damage multipliers
    TOOL_MULTIPLIERS = {
        "wood_tools": 1.0,
        "stone_tools": 1.5,
        "iron_tools": 2.0,
        "diamond_tools": 3.0
    }
    
    # Shelter material multipliers
    MATERIAL_MULTIPLIERS = {
        "none": 0.0,
        "wood": 1.0,
        "stone": 2.0
    }
    
    @staticmethod
    def calculate_attack_damage(attacker_tech: str, base_damage: float = 1.0) -> float:
        """Calculate attack damage based on tool quality"""
        multiplier = CombatSystem.TOOL_MULTIPLIERS.get(attacker_tech, 1.0)
        return base_damage * multiplier
    
    @staticmethod
    def calculate_shelter_protection(area: int, material: str) -> float:
        """Calculate total shelter protection value"""
        if area < 16:  # Minimum 4x4
            return 0.0
        
        multiplier = CombatSystem.MATERIAL_MULTIPLIERS.get(material, 0.0)
        return area * multiplier
    
    @staticmethod
    def calculate_combat_outcome(attacker, defender) -> Dict[str, Any]:
        """
        Calculate combat outcome between two agents.
        
        Returns: {
            "winner": agent_id,
            "loser": agent_id,
            "attacker_damage_taken": float,
            "defender_damage_taken": float,
            "attacker_survived": bool,
            "defender_survived": bool
        }
        """
        # Calculate attacker's damage output
        attacker_damage = CombatSystem.calculate_attack_damage(attacker.state.tech_level)
        
        # Calculate defender's protection
        defender_protection = defender.state.shelter_protection
        
        # Defender can counter-attack (reduced damage)
        defender_counter = CombatSystem.calculate_attack_damage(defender.state.tech_level) * 0.5
        
        # Combat rounds (simplified)
        attacker_hp = attacker.state.health
        defender_hp = defender.state.health
        
        rounds = 0
        max_rounds = 10
        
        while rounds < max_rounds and attacker_hp > 0 and defender_hp > 0:
            # Attacker hits defender
            damage_to_defender = max(0, attacker_damage - (defender_protection * 0.1))
            defender_hp -= damage_to_defender
            
            # Defender counter-attacks if still alive
            if defender_hp > 0:
                damage_to_attacker = defender_counter
                attacker_hp -= damage_to_attacker
            
            rounds += 1
        
        # Determine outcome
        attacker_survived = attacker_hp > 0
        defender_survived = defender_hp > 0
        
        if attacker_survived and not defender_survived:
            winner = attacker.agent_id
            loser = defender.agent_id
        elif defender_survived and not attacker_survived:
            winner = defender.agent_id
            loser = attacker.agent_id
        else:
            # Both alive or both dead - attacker loses (aggressor penalty)
            winner = defender.agent_id
            loser = attacker.agent_id
            attacker_survived = False
        
        return {
            "winner": winner,
            "loser": loser,
            "attacker_damage_taken": attacker.state.health - attacker_hp,
            "defender_damage_taken": defender.state.health - defender_hp,
            "attacker_survived": attacker_survived,
            "defender_survived": defender_survived,
            "rounds": rounds
        }
    
    @staticmethod
    def should_attack(attacker, defender) -> Tuple[bool, str]:
        """
        Decide if attacker should attack defender based on risk assessment.
        
        Returns: (should_attack: bool, reason: str)
        """
        # Check trait-based aggression
        is_aggressive = attacker.state.aggression_level > 0.6
        is_peaceful = attacker.state.aggression_level < 0.3
        
        if is_peaceful:
            return False, "Agent is peaceful by nature"
        
        # Calculate power difference
        attacker_power = (
            CombatSystem.calculate_attack_damage(attacker.state.tech_level) +
            attacker.state.health / 10
        )
        
        # Get effective protection (only if inside shelter)
        defender_protection = get_effective_protection(
            defender.state.position,
            defender.state.shelter_bounds,
            defender.state.shelter_protection
        )
        
        defender_power = (
            CombatSystem.calculate_attack_damage(defender.state.tech_level) +
            defender_protection * 0.2 +
            defender.state.health / 10
        )
        
        power_ratio = attacker_power / max(defender_power, 1.0)
        
        # Calculate potential resource gain
        defender_resources = sum(defender.state.inventory.values())
        
        # Risk assessment
        if power_ratio > 2.0:
            # Strong advantage
            return True, f"Strong advantage (power ratio: {power_ratio:.1f})"
        elif power_ratio > 1.3 and defender_resources > 20:
            # Moderate advantage with high reward
            return True, f"Good reward potential ({defender_resources} resources)"
        elif is_aggressive and power_ratio > 1.1:
            # Aggressive trait overrides caution
            return True, "Aggressive trait activated"
        elif power_ratio < 0.8:
            # Too risky
            return False, f"Too risky (power ratio: {power_ratio:.1f})"
        else:
            # Uncertain - avoid
            return False, "Risk/reward ratio unfavorable"
    
    @staticmethod
    def should_collaborate(agent1, agent2) -> Tuple[bool, str]:
        """
        Decide if two agents should collaborate into a faction.
        
        Returns: (should_collaborate: bool, reason: str)
        """
        # Already in same faction
        if agent1.state.faction != "None" and agent1.state.faction == agent2.state.faction:
            return False, "Already in same faction"
        
        # Check if both are peaceful or strategic
        both_peaceful = agent1.state.aggression_level < 0.5 and agent2.state.aggression_level < 0.5
        
        # Check distance
        x1, y1 = agent1.state.position
        x2, y2 = agent2.state.position
        distance = abs(x2 - x1) + abs(y2 - y1)
        
        if distance > 10:
            return False, "Too far apart"
        
        # Check mutual benefit
        total_resources = (
            sum(agent1.state.inventory.values()) +
            sum(agent2.state.inventory.values())
        )
        
        if both_peaceful and total_resources > 30:
            return True, "Mutual protection and resource sharing beneficial"
        elif total_resources > 50:
            return True, "Strong resource pool for faction"
        
        return False, "No clear benefit to collaboration"


class FactionManager:
    """Manages faction creation, membership, and actions"""
    
    def __init__(self):
        self.factions = {}  # {faction_name: [member_ids]}
        self.faction_leaders = {}  # {faction_name: leader_id}
        self.faction_resources = {}  # {faction_name: {resource: amount}}
    
    def create_faction(self, leader, member, faction_name: str = None):
        """Create a new faction with leader and first member"""
        if not faction_name:
            faction_name = f"Faction_{leader.agent_id}"
        
        leader.state.faction = faction_name
        leader.state.faction_leader = leader.agent_id
        leader.state.faction_members = [member.agent_id]
        
        member.state.faction = faction_name
        member.state.faction_leader = leader.agent_id
        
        self.factions[faction_name] = [leader.agent_id, member.agent_id]
        self.faction_leaders[faction_name] = leader.agent_id
        self.faction_resources[faction_name] = {}
        
        return faction_name
    
    def add_member(self, faction_name: str, new_member):
        """Add a new member to existing faction"""
        if faction_name not in self.factions:
            return False
        
        new_member.state.faction = faction_name
        new_member.state.faction_leader = self.faction_leaders[faction_name]
        
        self.factions[faction_name].append(new_member.agent_id)
        
        return True
    
    def get_faction_members(self, faction_name: str) -> list:
        """Get all members of a faction"""
        return self.factions.get(faction_name, [])
    
    def share_resources(self, faction_name: str, agents: list):
        """
        Pool faction resources and distribute evenly among members.
        Called when agents want to share resources.
        """
        if faction_name not in self.factions:
            return
        
        member_ids = self.factions[faction_name]
        faction_members = [a for a in agents if a.agent_id in member_ids and a.state.alive]
        
        if len(faction_members) < 2:
            return
        
        # Pool all resources
        pooled = {}
        for agent in faction_members:
            for resource, amount in agent.state.inventory.items():
                pooled[resource] = pooled.get(resource, 0) + amount
        
        # Calculate equal share
        num_members = len(faction_members)
        shares = {}
        for resource, total in pooled.items():
            shares[resource] = total // num_members
        
        # Distribute evenly
        for agent in faction_members:
            agent.state.inventory = shares.copy()
        
        # Store remainder in faction pool
        remainder = {}
        for resource, total in pooled.items():
            remainder[resource] = total % num_members
        
        self.faction_resources[faction_name] = remainder
    
    def request_resources(self, requester, resource_type: str, amount: int, agents: list) -> Tuple[bool, Optional[str]]:
        """
        Request resources from faction pool or members.
        Returns (success flag, provider_id or 'faction_pool').
        """
        if requester.state.faction == "None":
            return False, None
        
        faction_name = requester.state.faction
        if faction_name not in self.factions:
            return False, None
        
        # Try faction pool first
        if self.faction_resources.get(faction_name, {}).get(resource_type, 0) >= amount:
            self.faction_resources[faction_name][resource_type] -= amount
            requester.state.inventory[resource_type] = requester.state.inventory.get(resource_type, 0) + amount
            return True, "faction_pool"
        
        # Try to get from other members
        member_ids = self.factions[faction_name]
        faction_members = [a for a in agents if a.agent_id in member_ids and a.state.alive and a.agent_id != requester.agent_id]
        
        for member in faction_members:
            if member.state.inventory.get(resource_type, 0) >= amount:
                # Transfer resources
                member.state.inventory[resource_type] -= amount
                requester.state.inventory[resource_type] = requester.state.inventory.get(resource_type, 0) + amount
                return True, member.agent_id
        
        return False, None
    
    def disband_faction(self, faction_name: str, agents: list):
        """Disband a faction and reset all members"""
        if faction_name not in self.factions:
            return
        
        member_ids = self.factions[faction_name]
        
        for agent in agents:
            if agent.agent_id in member_ids:
                agent.state.faction = "None"
                agent.state.faction_leader = ""
                agent.state.faction_members = []
        
        del self.factions[faction_name]
        if faction_name in self.faction_leaders:
            del self.faction_leaders[faction_name]
        if faction_name in self.faction_resources:
            del self.faction_resources[faction_name]
