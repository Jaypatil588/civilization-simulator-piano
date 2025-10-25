"""
Controlled action system for single agent with limited movement.
Only allows movement in 2 directions, 1 unit at a time.
"""

from typing import Dict, Any, Tuple, List
import random

class ControlledActions:
    def __init__(self, agent_state):
        self.agent_state = agent_state
        self.last_direction = None
        self.available_directions = ["north", "south", "east", "west"]
    
    def get_available_directions(self) -> List[str]:
        """Get 2 available directions from current position"""
        current_pos = self.agent_state.position
        x, y = current_pos
        
        # Filter out directions that would go out of bounds (assuming 10x10 map)
        valid_directions = []
        
        if x > 0:  # Can go west
            valid_directions.append("west")
        if x < 9:  # Can go east
            valid_directions.append("east")
        if y > 0:  # Can go north
            valid_directions.append("north")
        if y < 9:  # Can go south
            valid_directions.append("south")
        
        # If we have a last direction, prefer it and one other
        if self.last_direction and self.last_direction in valid_directions:
            preferred = [self.last_direction]
            others = [d for d in valid_directions if d != self.last_direction]
            if others:
                preferred.append(random.choice(others))
            return preferred
        else:
            # Choose 2 random directions
            return random.sample(valid_directions, min(2, len(valid_directions)))
    
    def execute_move(self, direction: str, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a move in the specified direction (1 unit only)"""
        current_pos = self.agent_state.position
        x, y = current_pos
        
        # Calculate new position
        if direction == "north" and y > 0:
            new_pos = (x, y - 1)
        elif direction == "south" and y < 9:
            new_pos = (x, y + 1)
        elif direction == "east" and x < 9:
            new_pos = (x + 1, y)
        elif direction == "west" and x > 0:
            new_pos = (x - 1, y)
        else:
            return {"success": False, "message": f"Cannot move {direction} - out of bounds"}
        
        # Update position
        self.agent_state.position = new_pos
        self.last_direction = direction
        
        # Add to visited positions
        if new_pos not in self.agent_state.visited_positions:
            self.agent_state.visited_positions.append(new_pos)
        
        # Update territory size
        self.agent_state.territory_size = len(self.agent_state.visited_positions)
        
        return {
            "success": True, 
            "message": f"Moved {direction} to {new_pos}",
            "new_position": new_pos,
            "direction": direction
        }
    
    def get_action_options(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Get available action options for the agent"""
        available_directions = self.get_available_directions()
        
        return {
            "move_options": available_directions,
            "current_position": self.agent_state.position,
            "territory_size": self.agent_state.territory_size,
            "visited_positions": len(self.agent_state.visited_positions)
        }
