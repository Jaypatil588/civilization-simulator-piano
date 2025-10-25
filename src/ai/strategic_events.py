"""
Strategic Event Detection System.
Detects when agents need to call LLM for replanning due to significant events.
"""

from typing import Dict, List, Any, Set
from dataclasses import dataclass, field
from enum import Enum


class EventType(Enum):
    """Types of strategic events that trigger replanning"""
    COMBAT_STARTED = "combat_started"
    COMBAT_WON = "combat_won"
    COMBAT_LOST = "combat_lost"
    HEALTH_CRITICAL = "health_critical"
    FACTION_FORMED = "faction_formed"
    FACTION_JOINED = "faction_joined"
    RESOURCE_DEPLETED = "resource_depleted"
    RESOURCE_ABUNDANT = "resource_abundant"
    TECH_UPGRADED = "tech_upgraded"
    SHELTER_BUILT = "shelter_built"
    GOAL_COMPLETED = "goal_completed"
    PLAN_FAILED = "plan_failed"
    NEARBY_THREAT = "nearby_threat"
    NEARBY_OPPORTUNITY = "nearby_opportunity"


@dataclass
class StrategicEvent:
    """Represents a significant event that may require replanning"""
    event_type: EventType
    agent_id: str
    tick: int
    details: Dict[str, Any] = field(default_factory=dict)
    importance: float = 1.0  # 0.0 to 1.0, higher = more important


class StrategyEventDetector:
    """
    Monitors agent actions and world state to detect strategic events.
    Determines when agents should call LLM for replanning.
    """
    
    def __init__(self):
        self.events: List[StrategicEvent] = []
        self.agent_last_state: Dict[str, Dict[str, Any]] = {}
        self.replan_thresholds = {
            "health_critical": 30.0,
            "resource_abundant": 50,
            "nearby_threat_distance": 5
        }
    
    def detect_events(self, agent_id: str, current_state: Any, 
                     action_result: Dict[str, Any], current_tick: int,
                     nearby_agents: List[Any]) -> List[StrategicEvent]:
        """
        Detect strategic events for an agent.
        Returns list of events that occurred this tick.
        """
        events = []
        
        # Store previous state for comparison
        prev_state = self.agent_last_state.get(agent_id, {})
        
        # Detect combat events
        if action_result.get("action") == "attack":
            if action_result.get("success"):
                events.append(StrategicEvent(
                    EventType.COMBAT_STARTED,
                    agent_id,
                    current_tick,
                    {"target": action_result.get("target")},
                    importance=0.9
                ))
        
        # Detect health changes
        prev_health = prev_state.get("health", current_state.health)
        if current_state.health < self.replan_thresholds["health_critical"] and prev_health >= self.replan_thresholds["health_critical"]:
            events.append(StrategicEvent(
                EventType.HEALTH_CRITICAL,
                agent_id,
                current_tick,
                {"health": current_state.health},
                importance=1.0  # Highest priority
            ))
        
        # Detect faction events
        prev_faction = prev_state.get("faction", "None")
        if current_state.faction != "None" and prev_faction == "None":
            events.append(StrategicEvent(
                EventType.FACTION_FORMED,
                agent_id,
                current_tick,
                {"faction": current_state.faction},
                importance=0.8
            ))
        
        # Detect tech upgrades
        prev_tech = prev_state.get("tech_level", "wood_tools")
        if current_state.tech_level != prev_tech:
            events.append(StrategicEvent(
                EventType.TECH_UPGRADED,
                agent_id,
                current_tick,
                {"from": prev_tech, "to": current_state.tech_level},
                importance=0.7
            ))
        
        # Detect shelter changes
        prev_shelter = prev_state.get("shelter_area", 0)
        if current_state.shelter_area > prev_shelter:
            events.append(StrategicEvent(
                EventType.SHELTER_BUILT,
                agent_id,
                current_tick,
                {"area": current_state.shelter_area, "material": current_state.shelter_material},
                importance=0.6
            ))
        
        # Detect resource changes
        current_resources = sum(current_state.inventory.values())
        prev_resources = prev_state.get("total_resources", 0)
        
        if current_resources > self.replan_thresholds["resource_abundant"] and prev_resources < self.replan_thresholds["resource_abundant"]:
            events.append(StrategicEvent(
                EventType.RESOURCE_ABUNDANT,
                agent_id,
                current_tick,
                {"total": current_resources},
                importance=0.5
            ))
        elif current_resources < 5 and prev_resources >= 10:
            events.append(StrategicEvent(
                EventType.RESOURCE_DEPLETED,
                agent_id,
                current_tick,
                {"total": current_resources},
                importance=0.7
            ))
        
        # Detect nearby threats
        threat_events = self._detect_nearby_threats(agent_id, current_state, nearby_agents, current_tick)
        events.extend(threat_events)
        
        # Detect plan failures
        if action_result.get("action") != "idle" and not action_result.get("success"):
            events.append(StrategicEvent(
                EventType.PLAN_FAILED,
                agent_id,
                current_tick,
                {"action": action_result.get("action"), "reason": action_result.get("message")},
                importance=0.4
            ))
        
        # Update stored state
        self.agent_last_state[agent_id] = {
            "health": current_state.health,
            "faction": current_state.faction,
            "tech_level": current_state.tech_level,
            "shelter_area": current_state.shelter_area,
            "total_resources": current_resources,
            "position": current_state.position
        }
        
        # Store events
        self.events.extend(events)
        
        return events
    
    def _detect_nearby_threats(self, agent_id: str, agent_state: Any, 
                               nearby_agents: List[Any], current_tick: int) -> List[StrategicEvent]:
        """Detect if there are threatening agents nearby"""
        events = []
        
        x1, y1 = agent_state.position
        my_power = self._calculate_power(agent_state)
        
        for other in nearby_agents:
            if other.agent_id == agent_id or not other.state.alive:
                continue
            
            # Skip faction members
            if agent_state.faction != "None" and agent_state.faction == other.state.faction:
                continue
            
            x2, y2 = other.state.position
            distance = abs(x2 - x1) + abs(y2 - y1)
            
            if distance <= self.replan_thresholds["nearby_threat_distance"]:
                their_power = self._calculate_power(other.state)
                
                # Threat if they're stronger or aggressive
                if their_power > my_power * 1.2 or other.state.aggression_level > 0.7:
                    events.append(StrategicEvent(
                        EventType.NEARBY_THREAT,
                        agent_id,
                        current_tick,
                        {
                            "threat_agent": other.agent_id,
                            "distance": distance,
                            "power_ratio": their_power / max(my_power, 1.0)
                        },
                        importance=0.8
                    ))
                # Opportunity if they're much weaker
                elif their_power < my_power * 0.5:
                    events.append(StrategicEvent(
                        EventType.NEARBY_OPPORTUNITY,
                        agent_id,
                        current_tick,
                        {
                            "target_agent": other.agent_id,
                            "distance": distance,
                            "potential_loot": sum(other.state.inventory.values())
                        },
                        importance=0.6
                    ))
        
        return events
    
    def should_trigger_replan(self, agent_id: str, importance_threshold: float = 0.7) -> bool:
        """
        Check if agent has events important enough to trigger LLM replanning.
        
        Args:
            agent_id: Agent to check
            importance_threshold: Minimum importance to trigger (0.0-1.0)
        
        Returns:
            True if agent should replan immediately
        """
        recent_events = [e for e in self.events[-20:] if e.agent_id == agent_id]
        
        # Check if any recent event is important enough
        for event in recent_events:
            if event.importance >= importance_threshold:
                return True
        
        return False
    
    def get_agent_events(self, agent_id: str, max_events: int = 10) -> List[StrategicEvent]:
        """Get recent events for an agent"""
        agent_events = [e for e in self.events if e.agent_id == agent_id]
        return agent_events[-max_events:]
    
    def get_event_summary(self, agent_id: str) -> str:
        """Get human-readable summary of recent events for an agent"""
        events = self.get_agent_events(agent_id, max_events=5)
        
        if not events:
            return "No significant events recently."
        
        summary_lines = []
        for event in events:
            event_str = self._format_event(event)
            summary_lines.append(event_str)
        
        return "\n".join(summary_lines)
    
    def _format_event(self, event: StrategicEvent) -> str:
        """Format a single event as human-readable string"""
        event_map = {
            EventType.COMBAT_STARTED: "Engaged in combat with {target}",
            EventType.HEALTH_CRITICAL: "Health is critical ({health:.0f} HP)",
            EventType.FACTION_FORMED: "Formed faction '{faction}'",
            EventType.TECH_UPGRADED: "Upgraded from {from} to {to}",
            EventType.SHELTER_BUILT: "Built {material} shelter ({area} cells)",
            EventType.RESOURCE_ABUNDANT: "Accumulated abundant resources ({total} total)",
            EventType.RESOURCE_DEPLETED: "Resources are depleted ({total} remaining)",
            EventType.NEARBY_THREAT: "Threat detected: {threat_agent} nearby (distance: {distance})",
            EventType.NEARBY_OPPORTUNITY: "Opportunity: weak agent {target_agent} nearby",
            EventType.PLAN_FAILED: "Action '{action}' failed: {reason}"
        }
        
        template = event_map.get(event.event_type, str(event.event_type))
        return template.format(**event.details)
    
    def clear_old_events(self, max_age_ticks: int = 200):
        """Remove events older than max_age_ticks"""
        if not self.events:
            return
        
        current_tick = self.events[-1].tick if self.events else 0
        self.events = [e for e in self.events if current_tick - e.tick < max_age_ticks]
    
    def _calculate_power(self, agent_state: Any) -> float:
        """Calculate agent's combat power"""
        tech_multipliers = {
            "wood_tools": 1.0,
            "stone_tools": 1.5,
            "iron_tools": 2.0,
            "diamond_tools": 3.0
        }
        attack = tech_multipliers.get(agent_state.tech_level, 1.0)
        defense = agent_state.shelter_protection
        health = agent_state.health
        
        return (attack * 10) + defense + (health / 10)

