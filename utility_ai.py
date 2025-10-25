from typing import Dict, Any, Tuple, List
import random

class UtilityAI:
    def __init__(self, agent_state):
        self.agent_state = agent_state
    
    def calculate_gather_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for gathering resources - prioritize resource collection"""
        nearby = world_state.get('nearby_resources', {})
        danger = world_state.get('cell', {}).get('danger_level', 0)
        
        # Check if resources are available
        if not nearby:
            return 0.05  # Very low utility when no resources
        
        total_resources = sum(nearby.values())
        if total_resources == 0:
            return 0.05  # Very low utility when resources are depleted
        
        # High utility for resource gathering
        base_utility = 1.5  # High base utility
        
        # Resource abundance bonus - strongly encourage gathering when resources are plentiful
        resource_bonus = min(3.0, total_resources / 5)  # Bonus up to 3x for abundant resources
        
        # Penalty for low resources - encourage moving on
        if total_resources < 10:
            resource_bonus *= 0.5  # 50% penalty for low resources
        
        # Danger factor
        danger_factor = 1.0 - danger * 0.3
        
        # CRITICAL: Reduce gather utility when hunger is low (survival priority)
        current_hunger = self.agent_state.hunger
        hunger_factor = 1.0
        if current_hunger <= 2:
            hunger_factor = 0.1  # Heavily reduce gathering when about to die
        elif current_hunger <= 4:
            hunger_factor = 0.5  # Reduce gathering when hunger is getting low
        
        return base_utility * resource_bonus * danger_factor * hunger_factor
    
    def calculate_explore_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for exploration and territory expansion"""
        # Enhanced exploration utility with territory focus
        territory = len(self.agent_state.territory_cells) if hasattr(self.agent_state, 'territory_cells') else self.agent_state.territory_size
        
        # Strong bonus for territory expansion
        territory_bonus = max(0.5, 2.0 - territory / 5)  # High bonus when territory is small
        
        # Curiosity from personality
        curiosity = self._get_personality_trait('explorer', default=0.7)
        
        # Time-based urgency - more urgent early game
        time_progress = world_state.get('time_progress', 0)
        urgency = 2.0 if time_progress < 0.2 else 1.2
        
        # Resource depletion bonus - strongly encourage exploration when resources are low
        nearby_resources = world_state.get('nearby_resources', {})
        total_resources = sum(nearby_resources.values()) if nearby_resources else 0
        
        if total_resources < 5:  # Resources are depleted
            resource_bonus = 5.0  # Very high bonus to encourage moving on
        elif total_resources < 10:  # Resources are low
            resource_bonus = 3.0  # High bonus to encourage exploration
        else:
            resource_bonus = 1.0 + len(nearby_resources) * 0.3  # Normal bonus for resource-rich areas
        
        # Add oscillation penalty - reduce utility if we're moving back to recently visited positions
        visited_positions = getattr(self.agent_state, 'visited_positions', [])
        territory_cells = getattr(self.agent_state, 'territory_cells', [])
        
        if len(visited_positions) > 1:
            oscillation_penalty = 0.5  # Reduce utility by 50% if we're oscillating
        else:
            oscillation_penalty = 1.0
        
        # Add conquered territory penalty - heavily penalize moving into already conquered areas
        conquered_penalty = 0.1  # 90% penalty for moving into conquered territory
        
        # Danger factor (less penalty)
        danger = world_state.get('cell', {}).get('danger_level', 0)
        danger_factor = 1.0 - danger * 0.2
        
        # Hunger urgency - when hunger is low, exploration becomes more urgent to find food
        current_hunger = self.agent_state.hunger
        hunger_urgency = 1.0
        if current_hunger <= 2:
            hunger_urgency = 3.0  # Triple exploration urgency when about to die
        elif current_hunger <= 4:
            hunger_urgency = 2.0  # Double exploration urgency when hunger is low
        
        return curiosity * territory_bonus * urgency * resource_bonus * danger_factor * oscillation_penalty * conquered_penalty * hunger_urgency
    
    def calculate_trade_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for trading with other agents"""
        agents = world_state.get('agents', {})
        my_pos = self.agent_state.position
        
        max_utility = 0
        for agent_id, agent_data in agents.items():
            if agent_id == self.agent_state.agent_id:
                continue
            
            distance = self._manhattan_distance(my_pos, agent_data.position)
            if distance == 1:  # Adjacent
                trust = self.agent_state.trust_bands.get(agent_id, "neutral")
                trust_score = {"ally": 1.0, "friend": 0.8, "neutral": 0.5}.get(trust, 0.2)
                
                # Check if they have what we need
                for need, amount in self.agent_state.resource_needs.items():
                    if amount > 0 and agent_data.inventory.get(need, 0) > 0:
                        utility = amount * trust_score
                        max_utility = max(max_utility, utility)
        
        return max_utility
    
    def calculate_tech_upgrade_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for technology upgrades"""
        current_tech = self.agent_state.tech_level
        inventory = self.agent_state.inventory
        
        upgrades = {
            "wood_tools": ("stone_tools", "stone", 3),
            "stone_tools": ("iron_tools", "iron", 5),
            "iron_tools": ("diamond_tools", "diamond", 8)
        }
        
        if current_tech in upgrades:
            next_tech, resource, cost = upgrades[current_tech]
            if inventory.get(resource, 0) >= cost:
                return 0.8  # High utility when we can afford it
        return 0.0
    
    def calculate_shelter_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for building/upgrading shelter"""
        danger = world_state.get('cell', {}).get('danger_level', 0)
        has_shelter = self.agent_state.shelter_area > 0
        resources = sum(self.agent_state.inventory.values())
        
        if not has_shelter and resources > 20:
            return 0.7 + danger * 0.3
        elif has_shelter and resources > 50:
            return 0.3  # Upgrade shelter
        return 0.0
    
    def calculate_social_utility(self, world_state: Dict[str, Any]) -> float:
        """Utility for social actions (messaging, collaboration)"""
        nearby_agents = world_state.get('agents', {})
        
        # Higher utility when agents are nearby
        adjacent_count = sum(1 for agent in nearby_agents.values() 
                            if self._manhattan_distance(self.agent_state.position, agent.position) <= 2)
        
        # Social personality trait
        social_trait = self._get_personality_trait('trader', default=0.5)
        
        return social_trait * adjacent_count * 0.6
    
    def calculate_message_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for sending messages"""
        nearby_agents = world_state.get('agents', {})
        
        # Count nearby agents within communication range
        nearby_count = sum(1 for agent in nearby_agents.values() 
                          if self._manhattan_distance(self.agent_state.position, agent.position) <= 10)
        
        if nearby_count == 0:
            return 0.0
        
        # Social trait bonus
        social_trait = self._get_personality_trait('trader', default=0.5)
        
        return social_trait * nearby_count * 0.3
    
    def calculate_eat_utility(self, world_state: Dict[str, Any]) -> float:
        """Calculate utility for eating hunger points"""
        # Get hunger points available at current location
        current_pos = self.agent_state.position
        x, y = current_pos
        hunger_available = world_state.get('hunger_points', 0)
        
        # Current hunger level
        current_hunger = self.agent_state.hunger
        
        # DEBUG: Print hunger information
        print(f"    [EAT DEBUG] Hunger: {current_hunger}, Available: {hunger_available}")
        
        # If no hunger available, utility is 0
        if hunger_available <= 0:
            print(f"    [EAT DEBUG] No hunger available, returning 0.0")
            return 0.0
        
        # Calculate time remaining
        ticks_remaining = world_state.get('ticks_remaining', 100)
        
        # Survival priority - very high if about to die
        if current_hunger <= 1:
            return 50.0  # Maximum priority - immediate death prevention
        elif current_hunger <= 2:
            return 20.0  # Very high priority - critical survival
        elif current_hunger <= 3:
            return 10.0  # High priority - preventive eating
        
        # Strategic eating based on time remaining
        # If we have less hunger than ticks remaining, we need to eat
        hunger_needed = ticks_remaining - current_hunger
        if hunger_needed > 0:
            return max(5.0, hunger_needed * 0.5)  # Scale utility based on hunger deficit
        
        # If we have enough hunger for remaining time, low priority
        final_utility = 1.0
        print(f"    [EAT DEBUG] Final utility: {final_utility}")
        return final_utility
    
    def get_best_action(self, world_state: Dict[str, Any]) -> Tuple[str, float, Dict[str, float]]:
        """Calculate utilities and return best action with controlled movement"""
        # Get available move directions
        available_directions = self._get_available_directions(world_state)
        
        print(f"    [UTILITY DEBUG] Calculating eat utility...")
        eat_utility = self.calculate_eat_utility(world_state)
        print(f"    [UTILITY DEBUG] Eat utility result: {eat_utility}")
        
        utilities = {
            "eat": eat_utility,
            "gather": self.calculate_gather_utility(world_state),
            "progress_tech": self.calculate_tech_upgrade_utility(world_state),
            "build_shelter": self.calculate_shelter_utility(world_state),
            "idle": 0.1  # Low utility for doing nothing
        }
        
        # Add movement utilities for each available direction with slight randomization
        for direction in available_directions:
            base_utility = self.calculate_explore_utility(world_state)
            # Add small random factor to break ties and encourage exploration
            random_factor = random.uniform(0.9, 1.1)
            utilities[f"move_{direction}"] = base_utility * random_factor
        
        # If no valid movement directions, set movement utilities to 0
        if not available_directions:
            utilities["move_west"] = 0.0
            utilities["move_east"] = 0.0
            utilities["move_north"] = 0.0
            utilities["move_south"] = 0.0
        
        max_utility = max(utilities.values())
        best_action = max(utilities, key=utilities.get)
        
        # Return action + confidence + all utilities
        confidence = max_utility
        return best_action, confidence, utilities
    
    def _get_available_directions(self, world_state: Dict[str, Any]) -> List[str]:
        """Get available directions for movement - avoid recently visited positions"""
        current_pos = self.agent_state.position
        x, y = current_pos
        
        # Get map size from world state
        map_size = world_state.get('map_size', 10)
        
        # Get recently visited positions to avoid oscillation
        visited_positions = getattr(self.agent_state, 'visited_positions', [])
        recent_visits = visited_positions[-3:] if len(visited_positions) > 3 else visited_positions
        
        # Calculate all possible directions
        possible_directions = []
        if x > 0:
            possible_directions.append(("west", (x-1, y)))
        if x < map_size - 1:
            possible_directions.append(("east", (x+1, y)))
        if y > 0:
            possible_directions.append(("north", (x, y-1)))
        if y < map_size - 1:
            possible_directions.append(("south", (x, y+1)))
        
        # Filter out recently visited positions and conquered territory to prevent oscillation
        territory_cells = getattr(self.agent_state, 'territory_cells', [])
        available_directions = []
        for direction, new_pos in possible_directions:
            # Don't move into recently visited positions OR conquered territory
            if new_pos not in recent_visits and new_pos not in territory_cells:
                available_directions.append(direction)
        
        # If all directions lead to visited/conquered positions, allow all directions (but with penalty)
        if not available_directions:
            available_directions = [d for d, _ in possible_directions]
        
        # Return max 2 directions, prioritizing unexplored areas
        return available_directions[:2]
    
    def _get_personality_trait(self, trait_name: str, default: float = 0.5) -> float:
        """Get personality trait value from agent state"""
        # This would integrate with the personality system
        # For now, return default values
        personality_traits = getattr(self.agent_state, 'personality_traits', {})
        return personality_traits.get(trait_name, default)
    
    def _manhattan_distance(self, pos1: Tuple[int, int], pos2: Tuple[int, int]) -> int:
        """Calculate Manhattan distance between two positions"""
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])
    
    def is_novel_situation(self, world_state: Dict[str, Any]) -> bool:
        """Determine if this is a novel/complex situation requiring LLM"""
        # Check for novel situations that utility AI can't handle well
        
        # 1. Multiple agents nearby with conflicting interests
        nearby_agents = world_state.get('agents', {})
        nearby_count = sum(1 for agent in nearby_agents.values() 
                          if self._manhattan_distance(self.agent_state.position, agent.position) <= 2)
        
        if nearby_count >= 3:
            return True
        
        # 2. Low resources and high danger
        danger = world_state.get('cell', {}).get('danger_level', 0)
        resources = sum(self.agent_state.inventory.values())
        
        if danger > 0.7 and resources < 10:
            return True
        
        # 3. Time pressure (late game)
        time_progress = world_state.get('time_progress', 0)
        if time_progress > 0.8:
            return True
        
        return False