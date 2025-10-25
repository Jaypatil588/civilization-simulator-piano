"""
PIANO Simulation Runner
Complete implementation of Project Sid's PIANO architecture
WITH HYBRID ARCHITECTURE (Utility AI + Strategic LLM)
AND COMBAT/FACTION SYSTEM
"""

import asyncio
import time
import random
import argparse
import logging
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from collections import deque
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from src.world.map_generator import ProceduralMapGenerator, ResourceType
from src.core.piano_architecture import PIANOAgent, Message
from src.visualization.piano_visualization import PIANOVisualization
from src.utils.combat_system import CombatSystem, FactionManager
from src.agents.reputation_system import ReputationTracker, InteractionType
from src.world.economy_manager import EconomyManager

COMMUNICATION_RANGE = 10


class PIANOSimulation:
    """
    Main simulation manager for PIANO agents.
    Handles tick loop, message passing, and world state updates.
    """
    
    def __init__(self, num_agents: int = 1, max_ticks: int = 100, map_size: int = 10):
        self.num_agents = num_agents
        self.max_ticks = max_ticks
        self.map_size = map_size
        self.current_tick = 0
        
        # Setup action logging
        self._setup_logging()
        
        print("="*80)
        print("PIANO SIMULATION - Project Sid Architecture (Hybrid)")
        print("="*80)
        print(f"Agents: {num_agents}")
        print(f"Max Ticks: {max_ticks}")
        print(f"Map Size: {map_size}x{map_size}")
        print(f"Tick Rate: 1 tick per second")
        print("="*80)
        
        # Generate map
        print("\n[Sim] Generating procedural fantasy map...")
        self.map_generator = ProceduralMapGenerator(width=map_size, height=map_size)
        self.map_data = self.map_generator.generate()
        
        # Shared social/economic systems
        self.reputation_tracker = ReputationTracker()
        self.economy_manager = EconomyManager()
        self.communication_range = COMMUNICATION_RANGE
        self.failed_messages: deque = deque(maxlen=200)
        
        # Initialize agents
        print(f"\n[Sim] Initializing {num_agents} PIANO agents...")
        self.agents: List[PIANOAgent] = []
        self._initialize_agents()
        
        # Initialize visualization
        print("\n[Sim] Initializing visualization...")
        self.viz = PIANOVisualization(map_size=map_size)
        self.viz.set_map(self.map_generator)
        
        # Message queue (global communication channel)
        self.message_queue: List[Message] = []
        
        # Combat and faction systems
        self.combat_system = CombatSystem()
        self.faction_manager = FactionManager()
        
        print("\n[Sim] Initialization complete!")
        print("="*80)
    
    def _setup_logging(self):
        """Setup logging to file for debugging"""
        log_filename = "simulation.log"
        
        # Create logger
        self.logger = logging.getLogger('PIANOSimulation')
        self.logger.setLevel(logging.INFO)
        
        # File handler
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter('%(asctime)s - TICK %(tick)s - %(agent)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        
        print(f"[Sim] Logging actions to: {log_filename}")
        
        # Log initial info
        self.logger.info("Simulation started", extra={'tick': 0, 'agent': 'SYSTEM'})
    
    def _log_action(self, agent_id: str, action: str, params: Dict[str, Any], result: Dict[str, Any]):
        """Log an agent's action to file"""
        success = "SUCCESS" if result.get("success") else "FAILED"
        message = result.get("message", "")
        
        log_msg = f"Action: {action:15s} | Params: {str(params):40s} | {success:7s} | {message}"
        self.logger.info(log_msg, extra={'tick': self.current_tick, 'agent': agent_id})
    
    async def _initialize_agent_strategy(self, agent: PIANOAgent):
        """Use LLM to set initial strategy based on agent traits"""
        from openai import OpenAI
        import os
        
        # Get API key from .env file
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key or api_key.startswith("sk-your-"):
            try:
                with open('.env', 'r') as f:
                    for line in f:
                        if line.startswith('OPENAI_API_KEY='):
                            api_key = line.split('=', 1)[1].strip()
                            break
            except FileNotFoundError:
                pass
        
        client = OpenAI(api_key=api_key)
        
        traits_str = ", ".join(agent.state.traits)
        aggression = agent.state.aggression_level
        
        prompt = f"""You are {agent.agent_id}, a new agent in a survival simulation.

Your personality traits: {traits_str}
Your aggression level: {aggression:.2f} (0=peaceful, 1=aggressive)

Based on your personality, what should be your initial strategy and priorities?
Consider:
- Should you focus on gathering, building, or exploring first?
- Will you seek allies or go solo?
- How aggressive or defensive will you be?

Provide a brief 2-3 sentence strategy."""

        try:
            response = await asyncio.to_thread(
                client.chat.completions.create,
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a strategic AI agent setting your initial goals."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=150
            )
            
            strategy = response.choices[0].message.content.strip()
            
            # Set as initial goal
            agent.state.current_goal = strategy
            
            # Log to file
            self.logger.info(f"Initial Strategy: {strategy}", extra={'tick': 0, 'agent': agent.agent_id})
            
            print(f"  [{agent.agent_id}] Strategy: {strategy[:60]}...")
            
        except Exception as e:
            print(f"  [{agent.agent_id}] Failed to generate strategy: {e}")
            agent.state.current_goal = "Gather resources and establish a base"
    
    def _initialize_agents(self):
        """Initialize PIANO agents at random spawn positions"""
        agent_names = ["One"]
        
        for i in range(self.num_agents):
            # Find a good spawn position (not water, decent resources)
            for _ in range(100):  # Try up to 100 times
                x = random.randint(1, self.map_size - 2)
                y = random.randint(1, self.map_size - 2)
                
                cell = self.map_generator.get_cell(x, y)
                if cell and not cell.is_water and cell.elevation > 0.3:
                    break
            
            agent_id = agent_names[i] if i < len(agent_names) else f"Agent_{i+1}"
            agent = PIANOAgent(agent_id=agent_id, position=(x, y))
            
            # Set initial inventory
            agent.state.inventory = {
                "wood": 5,
                "stone": 3,
                "food": 10
            }
            
            # Initialize territory - agent controls its starting position
            agent.state.territory_cells = [(x, y)]
            agent.state.territory_size = 1
            
            # Assign random traits and aggression level
            possible_traits = ["aggressive", "peaceful", "strategic", "builder", "explorer", "trader"]
            agent.state.traits = random.sample(possible_traits, k=random.randint(2, 3))
            agent.state.aggression_level = random.uniform(0.2, 0.9)
            
            # Set aggression based on traits
            if "aggressive" in agent.state.traits:
                agent.state.aggression_level = min(1.0, agent.state.aggression_level + 0.3)
            if "peaceful" in agent.state.traits:
                agent.state.aggression_level = max(0.0, agent.state.aggression_level - 0.3)
            
            self.agents.append(agent)
            traits_str = ", ".join(agent.state.traits)
            print(f"  [{agent_id}] spawned at ({x}, {y}) - Traits: {traits_str} (Aggression: {agent.state.aggression_level:.2f})")
            
            # Attach shared systems
            agent.state.system_handles["reputation"] = self.reputation_tracker
            agent.state.system_handles["economy"] = self.economy_manager
            self.economy_manager.register_agent(agent.agent_id)
            self.economy_manager.update_agent(agent.state)
        
        # Initialize agent strategies with LLM
        print("\n[Sim] Initializing agent strategies based on traits...")
        asyncio.run(self._initialize_all_strategies())
    
    async def _initialize_all_strategies(self):
        """Initialize strategies for all agents concurrently"""
        tasks = [self._initialize_agent_strategy(agent) for agent in self.agents]
        await asyncio.gather(*tasks, return_exceptions=True)
        print("[Sim] Agent strategies initialized!")
    
    def get_world_state(self) -> Dict[str, Any]:
        """Get current world state snapshot"""
        return {
            "tick": self.current_tick,
            "map": self.map_data,
            "agents": {agent.agent_id: agent.state for agent in self.agents},
            "message_queue": self.message_queue
        }
    
    def _get_nearby_agents_map(self) -> Dict[str, List[PIANOAgent]]:
        """Get a map of nearby agents for each agent"""
        nearby_map = {}
        
        for agent in self.agents:
            if not agent.state.alive:
                continue
            
            x, y = agent.state.position
            nearby = []
            
            for other in self.agents:
                if other.agent_id != agent.agent_id and other.state.alive:
                    ox, oy = other.state.position
                    distance = abs(ox - x) + abs(oy - y)
                    if distance <= 10:  # Within 10 cells
                        nearby.append(other)
            
            nearby_map[agent.agent_id] = nearby
        
        return nearby_map
    
    def _get_world_state(self, agent: PIANOAgent) -> Dict[str, Any]:
        """Get world state for an agent"""
        x, y = agent.state.position
        
        # Get current cell resources for utility AI decision making
        current_resources = self.map_generator.get_current_cell_resources(x, y)
        
        # Get hunger points at current location
        hunger_points = self.map_generator.get_hunger_points(x, y)
        
        # Get map cell info
        map_cell = self.map_data.get((x, y), {})
        
        return {
            "tick": self.current_tick,
            "max_ticks": self.max_ticks,
            "ticks_remaining": self.max_ticks - self.current_tick,
            "time_progress": self.current_tick / self.max_ticks,
            "position": (x, y),
            "nearby_resources": current_resources,
            "hunger_points": hunger_points,
            "map": self.map_data,
            "cell": map_cell,
            "economy": {
                "needs": agent.state.resource_needs,
                "profile": agent.state.economic_profile,
                "market": self.economy_manager.get_market_snapshot()
            },
            "trust_bands": dict(agent.state.trust_bands),
            "agents": {a.agent_id: a.state for a in self.agents if a.state.alive}
        }
    
    def update_perceptions(self):
        """Update each agent's perception of the world"""
        for agent in self.agents:
            if not agent.state.alive:
                continue
            
            x, y = agent.state.position
            
            # Observe nearby agents
            nearby_agents = []
            for other in self.agents:
                if other.agent_id != agent.agent_id and other.state.alive:
                    ox, oy = other.state.position
                    distance = abs(ox - x) + abs(oy - y)
                    if distance <= 10:  # Within 10 cells
                        nearby_agents.append(other.agent_id)
            
            # Observe current cell resources
            current_resources = self.map_generator.get_current_cell_resources(x, y)
            
            # Create observations
            observations = []
            observations.append(f"I am at position ({x}, {y})")
            
            cell = self.map_generator.get_cell(x, y)
            if cell:
                observations.append(f"Terrain: {cell.biome.value}, elevation: {cell.elevation:.2f}")
                observations.append(f"Danger level: {cell.danger_level:.2f}")
            
            if current_resources:
                top_resources = sorted(current_resources.items(), key=lambda x: x[1], reverse=True)[:3]
                resources_str = ", ".join([f"{k.value}: {v}" for k, v in top_resources])
                observations.append(f"Current cell resources: {resources_str}")
            
            # Find nearest POI
            nearest_poi = self.map_generator.get_nearest_poi(x, y)
            if nearest_poi:
                px, py = nearest_poi.position
                distance = abs(px - x) + abs(py - y)
                if distance <= 15:
                    observations.append(f"{nearest_poi.name} is {distance} cells away")
            
            # Update agent perception
            agent.perceive(observations, nearby_agents, current_resources)
    
    def process_messages(self):
        """Deliver messages between agents"""
        delivered = 0
        for message in self.message_queue:
            sender = next((a for a in self.agents if a.agent_id == message.sender_id and a.state.alive), None)
            # Find recipient
            recipient = next((a for a in self.agents if a.agent_id == message.recipient_id), None)
            if not sender or not recipient or not recipient.state.alive:
                continue
            
            x1, y1 = sender.state.position
            x2, y2 = recipient.state.position
            distance = abs(x2 - x1) + abs(y2 - y1)
            message.distance_at_send = distance
            
            allowed_range = min(message.max_range, self.communication_range)
            if distance <= allowed_range:
                recipient.receive_message(message)
                delivered += 1
                print(f"[Msg] {message.sender_id} → {message.recipient_id} ({distance}): {message.content}")
                
                # Add to visualization
                self.viz.add_message(message)
            else:
                failure_info = {
                    "sender": message.sender_id,
                    "recipient": message.recipient_id,
                    "distance": distance,
                    "allowed": allowed_range,
                    "content": message.content,
                    "intent": message.intent.value,
                    "tick": self.current_tick
                }
                message.message_metadata["delivery_status"] = "out_of_range"
                message.message_metadata["failure"] = failure_info
                self.failed_messages.append(failure_info)
                sender.state.short_term_memory.append(
                    f"Message to {message.recipient_id} failed (distance {distance}, limit {allowed_range})"
                )
        
        # Clear processed messages
        self.message_queue.clear()
        if delivered:
            print(f"[Msg] Delivered {delivered} messages this tick")
    
    def collect_outgoing_messages(self):
        """Collect outgoing messages from all agents"""
        for agent in self.agents:
            if not agent.state.alive:
                continue
            
            messages = agent.get_outgoing_messages()
            for message in messages:
                message.message_metadata.setdefault("origin_tick", self.current_tick)
                message.message_metadata.setdefault("origin_position", agent.state.position)
            self.message_queue.extend(messages)
    
    def _sync_trust(self, agent_a: PIANOAgent, agent_b: PIANOAgent):
        """Sync trust scores and bands to agent states"""
        score = self.reputation_tracker.get_trust_score(agent_a.agent_id, agent_b.agent_id)
        band = self.reputation_tracker.get_trust_band(agent_a.agent_id, agent_b.agent_id)
        
        agent_a.state.relationships[agent_b.agent_id] = score
        agent_b.state.relationships[agent_a.agent_id] = score
        agent_a.state.trust_bands[agent_b.agent_id] = band
        agent_b.state.trust_bands[agent_a.agent_id] = band
        agent_a.state.last_trust_update[agent_b.agent_id] = time.time()
        agent_b.state.last_trust_update[agent_a.agent_id] = time.time()
    
    def execute_actions(self):
        """Execute the pre-planned actions from cache"""
        action_summary = {}
        
        for agent in self.agents:
            if not agent.state.alive:
                continue
            
            # Get pre-planned action from cache
            action_str = self.get_action_from_cache(agent)
            action, params = self.parse_action_string(action_str)
            
            # Execute action
            result = self._execute_agent_action(agent, action, params)
            
            # Update agent with result
            agent.update_action_result(action, result)
            
            # Update agent's goal in state (for visualization)
            if not agent.state.current_goal:
                # Generate a simple goal based on action
                goal_map = {
                    "explore": "Exploring the map to discover new resources",
                    "gather": f"Gathering resources from {agent.state.position}",
                    "progress_tech": f"Upgrading tech to {agent.state.tech_level}",
                    "build_shelter": f"Building shelter (Area: {agent.state.shelter_area})",
                    "trade": "Trading resources with nearby agents",
                    "message": "Communicating with other agents",
                    "build": "Constructing buildings to expand territory",
                    "attack": "Engaging in combat with nearby agents",
                    "collaborate": "Forming faction for mutual protection",
                    "recruit": "Recruiting members to faction",
                    "share_resources": f"Sharing resources with {agent.state.faction}",
                    "request_resources": f"Requesting resources from {agent.state.faction}"
                }
                agent.state.current_goal = goal_map.get(action, "Surviving and thriving")
            
            # Log successful actions for display
            if result.get("success"):
                action_key = action
                if action_key not in action_summary:
                    action_summary[action_key] = []
                action_summary[action_key].append({
                    "agent": agent.agent_id,
                    "message": result.get("message", "")
                })
        
        # Display action summary
        if action_summary:
            print(f"\n[Actions] Tick {self.current_tick} Summary:")
            for action_type, actions in action_summary.items():
                print(f"  {action_type}: {len(actions)} agents")
                for action_info in actions[:3]:  # Show first 3 of each type
                    print(f"    - {action_info['agent']}: {action_info['message']}")
                if len(actions) > 3:
                    print(f"    ... and {len(actions) - 3} more")
    
    def _log_resource_change(self, agent: PIANOAgent, action_type: str, details: Dict[str, Any]):
        """Log every resource change for detailed tracking"""
        log_entry = {
            "tick": self.current_tick,
            "agent": agent.agent_id,
            "action": action_type,
            "details": details,
            "inventory_snapshot": agent.state.inventory.copy()
        }
        agent.state.resource_log.append(log_entry)
    
    def _update_attack_damage(self, agent: PIANOAgent):
        """Update agent attack damage based on tech level"""
        agent.state.attack_damage = self.combat_system.calculate_attack_damage(agent.state.tech_level)
    
    def _execute_agent_action(self, agent: PIANOAgent, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single agent action"""
        result = {"action": action, "success": False, "message": ""}
        
        if action in ["explore", "move_north", "move_south", "move_east", "move_west"]:
            # Use controlled movement - all 4 directions, 1 unit max
            x, y = agent.state.position
            
            if action == "explore":
                # Choose from available directions
                available_directions = self._get_available_directions(x, y)
                if not available_directions:
                    result["message"] = "No valid directions to move"
                    return result
                direction = random.choice(available_directions)
            else:
                # Extract direction from action name
                direction = action.replace("move_", "")
            
            new_x, new_y = self._move_in_direction(x, y, direction)
            
            # Check if move is valid
            if new_x == x and new_y == y:
                result["message"] = f"Cannot move {direction} - at boundary"
            else:
                # Check if target cell is controlled by another agent
                target_agent = self._get_agent_at_position(new_x, new_y)
                if target_agent and target_agent.agent_id != agent.agent_id:
                    result["message"] = f"Cannot move into {target_agent.agent_id}'s territory - must attack to claim"
                    return result
                
                # Check if target cell is already conquered by this agent
                if (new_x, new_y) in agent.state.territory_cells:
                    result["message"] = f"Cannot move into already conquered territory at ({new_x}, {new_y})"
                    return result
                
                # Move agent and conquer territory
                agent.state.position = (new_x, new_y)
                
                # Track visited positions to prevent oscillation
                if not hasattr(agent.state, 'visited_positions'):
                    agent.state.visited_positions = []
                agent.state.visited_positions.append((new_x, new_y))
                # Keep only last 10 positions to prevent memory buildup
                if len(agent.state.visited_positions) > 10:
                    agent.state.visited_positions = agent.state.visited_positions[-10:]
                
                # Add new cell to territory if not already controlled
                if (new_x, new_y) not in agent.state.territory_cells:
                    agent.state.territory_cells.append((new_x, new_y))
                    agent.state.territory_size += 1
                
                # Log resource change
                self._log_resource_change(agent, "movement", {"direction": direction, "distance": 1, "territory_gained": 1})
                
                result["success"] = True
                result["message"] = f"Moved {direction} to ({new_x}, {new_y}) - Territory: {agent.state.territory_size}"
        
        elif action == "gather":
            # Gather 10 resources at current location per tick
            x, y = agent.state.position
            cell = self.map_generator.get_cell(x, y)
            
            if cell and cell.resources:
                total_gathered = 0
                gathered_resources = {}
                
                # Gather up to 10 resources total
                for resource_type, amount in cell.resources.items():
                    if amount > 0 and total_gathered < 10:
                        resource_name = resource_type.value
                        gather_amount = min(10 - total_gathered, amount)
                        
                        old_amount = agent.state.inventory.get(resource_name, 0)
                        agent.state.inventory[resource_name] = old_amount + gather_amount
                        gathered_resources[resource_name] = gather_amount
                        total_gathered += gather_amount
                        
                        # Update cell resources
                        cell.resources[resource_type] = amount - gather_amount
                
                if total_gathered > 0:
                    # Log resource change
                    self._log_resource_change(agent, "gather", {
                        "resources": gathered_resources,
                        "total": total_gathered,
                        "location": (x, y)
                    })
                    
                    result["success"] = True
                    result["message"] = f"Gathered {total_gathered} resources: {gathered_resources}"
                else:
                    result["message"] = "No resources to gather"
            else:
                result["message"] = "No resources here"
        
        elif action == "eat":
            # Consume hunger points from current cell
            x, y = agent.state.position
            hunger_consumed = self.map_generator.consume_hunger_points(x, y)
            
            if hunger_consumed > 0:
                agent.state.hunger += hunger_consumed
                
                # Log hunger change
                self._log_resource_change(agent, "eat", {
                    "hunger_consumed": hunger_consumed,
                    "new_hunger": agent.state.hunger,
                    "location": (x, y)
                })
                
                result["success"] = True
                result["message"] = f"Consumed {hunger_consumed} hunger point(s). Hunger: {agent.state.hunger}"
            else:
                result["message"] = "No hunger points available at this location"
        
        elif action == "progress_tech":
            # Check if can upgrade (scaled down: 1 resource/tick max)
            current_tech = agent.state.tech_level
            
            if current_tech == "wood_tools":
                if agent.state.inventory.get("stone", 0) >= 3:
                    agent.state.tech_level = "stone_tools"
                    agent.state.inventory["stone"] -= 3
                    self._log_resource_change(agent, "tech_upgrade", {"from": "wood", "to": "stone", "cost": 3})
                    result["success"] = True
                    result["message"] = "Upgraded to stone tools!"
                else:
                    result["message"] = "Need 3 stone to upgrade"
            
            elif current_tech == "stone_tools":
                if agent.state.inventory.get("iron", 0) >= 5:
                    agent.state.tech_level = "iron_tools"
                    agent.state.inventory["iron"] -= 5
                    self._log_resource_change(agent, "tech_upgrade", {"from": "stone", "to": "iron", "cost": 5})
                    result["success"] = True
                    result["message"] = "Upgraded to iron tools!"
                else:
                    result["message"] = "Need 5 iron to upgrade"
            
            elif current_tech == "iron_tools":
                if agent.state.inventory.get("diamond", 0) >= 8:
                    agent.state.tech_level = "diamond_tools"
                    agent.state.inventory["diamond"] -= 8
                    self._log_resource_change(agent, "tech_upgrade", {"from": "iron", "to": "diamond", "cost": 8})
                    result["success"] = True
                    result["message"] = "Upgraded to diamond tools!"
                else:
                    result["message"] = "Need 8 diamonds to upgrade"
            
            # Update attack damage based on tech
            self._update_attack_damage(agent)
        
        elif action == "message":
            # Messaging handled by TalkingModule
            result["success"] = True
            result["message"] = "Message sent"
        
        elif action == "build":
            # Build something (increase territory)
            if agent.state.inventory.get("wood", 0) >= 2:
                agent.state.inventory["wood"] -= 2
                agent.state.territory_size += 3
                self._log_resource_change(agent, "build", {"cost": 2, "territory_gained": 3})
                result["success"] = True
                result["message"] = "Built structure, territory increased"
            else:
                result["message"] = "Need 2 wood to build"
        
        elif action == "build_shelter":
            # Build enclosed polygon shelter (agent must be inside to get protection)
            material = params.get("material", "wood")
            area = params.get("area", 16)  # Default 4x4
            
            if area < 16:
                result["message"] = "Shelter must be at least 4x4 (16 cells)"
            else:
                # Calculate cost based on material
                if material == "wood":
                    cost_per_cell = 2  # 2 wood per cell
                    resource_type = "wood"
                elif material == "stone":
                    cost_per_cell = 1  # 1 stone per cell
                    resource_type = "stone"
                else:
                    result["message"] = "Material must be 'wood' or 'stone'"
                    return result
                
                total_cost = cost_per_cell * area
                
                if agent.state.inventory.get(resource_type, 0) >= total_cost:
                    # Build shelter as enclosed polygon centered on agent
                    x, y = agent.state.position
                    size = int(area ** 0.5)  # Square root for side length
                    half_size = size // 2
                    
                    # Calculate shelter position (top-left corner)
                    shelter_x = x - half_size
                    shelter_y = y - half_size
                    
                    # Create enclosed polygon (rectangle)
                    agent.state.shelter_bounds = [
                        (shelter_x, shelter_y),  # Top-left
                        (shelter_x + size, shelter_y),  # Top-right
                        (shelter_x + size, shelter_y + size),  # Bottom-right
                        (shelter_x, shelter_y + size)  # Bottom-left
                    ]
                    
                    # Set shelter properties
                    agent.state.inventory[resource_type] -= total_cost
                    agent.state.shelter_area = area
                    agent.state.shelter_material = material
                    agent.state.shelter_position = (shelter_x, shelter_y)
                    agent.state.shelter_protection = self.combat_system.calculate_shelter_protection(area, material)
                    
                    self._log_resource_change(agent, "shelter_built", {
                        "material": material,
                        "area": area,
                        "size": f"{size}x{size}",
                        "cost": total_cost,
                        "position": (shelter_x, shelter_y),
                        "protection": agent.state.shelter_protection
                    })
                    
                    result["success"] = True
                    result["message"] = f"Built {material} shelter ({size}x{size}) at ({shelter_x},{shelter_y})! Protection: {agent.state.shelter_protection:.1f}"
                else:
                    result["message"] = f"Need {total_cost} {resource_type} to build"
        
        elif action == "trade":
            # Trade with adjacent agent
            target_id = params.get("target", "")
            give_resource = params.get("give_resource", "")
            give_amount = params.get("give_amount", 0)
            want_resource = params.get("want_resource", "")
            want_amount = params.get("want_amount", 0)
            
            # Find target agent
            target_agent = next((a for a in self.agents if a.agent_id == target_id), None)
            
            if not target_agent:
                result["message"] = f"Agent {target_id} not found"
            else:
                # Check adjacency (must be within 1 unit)
                x1, y1 = agent.state.position
                x2, y2 = target_agent.state.position
                distance = abs(x2 - x1) + abs(y2 - y1)
                
                if distance > 1:
                    result["message"] = f"{target_id} is {distance} units away - must be adjacent (distance=1) to trade"
                elif agent.state.inventory.get(give_resource, 0) < give_amount:
                    result["message"] = f"Don't have {give_amount} {give_resource}"
                elif target_agent.state.inventory.get(want_resource, 0) < want_amount:
                    result["message"] = f"{target_id} doesn't have {want_amount} {want_resource}"
                else:
                    # Execute trade
                    agent.state.inventory[give_resource] -= give_amount
                    agent.state.inventory[want_resource] = agent.state.inventory.get(want_resource, 0) + want_amount
                    target_agent.state.inventory[want_resource] -= want_amount
                    target_agent.state.inventory[give_resource] = target_agent.state.inventory.get(give_resource, 0) + give_amount
                    
                    self._log_resource_change(agent, "trade", {
                        "partner": target_id,
                        "gave": f"{give_amount} {give_resource}",
                        "received": f"{want_amount} {want_resource}"
                    })
                    self._log_resource_change(target_agent, "trade", {
                        "partner": agent.agent_id,
                        "gave": f"{want_amount} {want_resource}",
                        "received": f"{give_amount} {give_resource}"
                    })
                    
                    self.reputation_tracker.record_interaction(agent.agent_id, target_agent.agent_id, InteractionType.TRADED_FAIRLY, {
                        "give": {give_resource: give_amount},
                        "receive": {want_resource: want_amount}
                    })
                    self.reputation_tracker.record_interaction(target_agent.agent_id, agent.agent_id, InteractionType.TRADED_FAIRLY, {
                        "give": {want_resource: want_amount},
                        "receive": {give_resource: give_amount}
                    })
                    self._sync_trust(agent, target_agent)
                    
                    result["success"] = True
                    result["message"] = f"Traded {give_amount} {give_resource} for {want_amount} {want_resource} with {target_id}"
        
        elif action == "attack":
            # Attack another agent
            target_id = params.get("target", "")
            target_agent = next((a for a in self.agents if a.agent_id == target_id), None)
            
            if not target_agent:
                result["message"] = f"Agent {target_id} not found"
            elif not target_agent.state.alive:
                result["message"] = f"{target_id} is already dead"
            else:
                # Check adjacency
                x1, y1 = agent.state.position
                x2, y2 = target_agent.state.position
                distance = abs(x2 - x1) + abs(y2 - y1)
                
                if distance > 1:
                    result["message"] = f"{target_id} is {distance} units away - must be adjacent to attack"
                else:
                    # Check if should attack
                    should_attack, reason = self.combat_system.should_attack(agent, target_agent)
                    
                    if not should_attack:
                        result["message"] = f"Attack declined: {reason}"
                    else:
                        # Execute combat!
                        combat_result = self.combat_system.calculate_combat_outcome(agent, target_agent)
                        
                        # Apply damage
                        agent.state.health -= combat_result["attacker_damage_taken"]
                        target_agent.state.health -= combat_result["defender_damage_taken"]
                        
                        # Check deaths
                        if agent.state.health <= 0:
                            agent.state.alive = False
                            agent.state.health = 0
                        
                        if target_agent.state.health <= 0:
                            target_agent.state.alive = False
                            target_agent.state.health = 0
                            
                            # Transfer inventory to winner
                            for resource, amount in target_agent.state.inventory.items():
                                agent.state.inventory[resource] = agent.state.inventory.get(resource, 0) + amount
                            target_agent.state.inventory = {}
                        
                        self._log_resource_change(agent, "combat", {
                            "target": target_id,
                            "winner": combat_result["winner"],
                            "rounds": combat_result["rounds"],
                            "attacker_hp_lost": combat_result["attacker_damage_taken"],
                            "defender_hp_lost": combat_result["defender_damage_taken"]
                        })
                        
                        self.reputation_tracker.record_interaction(agent.agent_id, target_agent.agent_id, InteractionType.ATTACKED, {
                            "winner": combat_result["winner"],
                            "rounds": combat_result["rounds"]
                        })
                        self.reputation_tracker.record_interaction(target_agent.agent_id, agent.agent_id, InteractionType.DEFENDED, {
                            "winner": combat_result["winner"],
                            "rounds": combat_result["rounds"]
                        })
                        self._sync_trust(agent, target_agent)
                        
                        result["success"] = True
                        if combat_result["winner"] == agent.agent_id:
                            result["message"] = f"Defeated {target_id}! Gained {sum(target_agent.state.inventory.values())} resources"
                        else:
                            result["message"] = f"Lost combat to {target_id}"
        
        elif action == "collaborate":
            # Form a faction with another agent
            target_id = params.get("target", "")
            target_agent = next((a for a in self.agents if a.agent_id == target_id and a.state.alive), None)
            
            if not target_agent:
                result["message"] = f"Agent {target_id} not found or dead"
            else:
                # Check if should collaborate
                should_collab, reason = self.combat_system.should_collaborate(agent, target_agent)
                
                if not should_collab:
                    result["message"] = f"Collaboration declined: {reason}"
                else:
                    # Create faction
                    faction_name = self.faction_manager.create_faction(agent, target_agent)
                    
                    self.reputation_tracker.record_interaction(agent.agent_id, target_agent.agent_id, InteractionType.FORMED_ALLIANCE, {
                        "faction": faction_name
                    })
                    self.reputation_tracker.record_interaction(target_agent.agent_id, agent.agent_id, InteractionType.FORMED_ALLIANCE, {
                        "faction": faction_name
                    })
                    self._sync_trust(agent, target_agent)
                    
                    result["success"] = True
                    result["message"] = f"Formed faction '{faction_name}' with {target_id}!"
        
        elif action == "recruit":
            # Recruit agent to faction
            target_id = params.get("target", "")
            target_agent = next((a for a in self.agents if a.agent_id == target_id and a.state.alive), None)
            
            if agent.state.faction == "None":
                result["message"] = "Not in a faction - cannot recruit"
            elif not target_agent:
                result["message"] = f"Agent {target_id} not found or dead"
            elif target_agent.state.faction != "None":
                result["message"] = f"{target_id} is already in faction {target_agent.state.faction}"
            else:
                # Add to faction
                success = self.faction_manager.add_member(agent.state.faction, target_agent)
                
                if success:
                    # Update leader's member list if agent is leader
                    if agent.agent_id == agent.state.faction_leader:
                        agent.state.faction_members.append(target_id)
                    
                    result["success"] = True
                    result["message"] = f"Recruited {target_id} to {agent.state.faction}!"
                else:
                    result["message"] = "Failed to recruit"
        
        elif action == "share_resources":
            # Share resources equally among faction members
            if agent.state.faction == "None":
                result["message"] = "Not in a faction - cannot share resources"
            else:
                self.faction_manager.share_resources(agent.state.faction, self.agents)
                result["success"] = True
                result["message"] = f"Shared resources with {agent.state.faction} members!"
                
                member_ids = self.faction_manager.get_faction_members(agent.state.faction)
                for member_id in member_ids:
                    if member_id == agent.agent_id:
                        continue
                    member_agent = next((a for a in self.agents if a.agent_id == member_id and a.state.alive), None)
                    if not member_agent:
                        continue
                    self.reputation_tracker.record_interaction(agent.agent_id, member_agent.agent_id, InteractionType.GAVE_RESOURCES, {
                        "faction": agent.state.faction
                    })
                    self._sync_trust(agent, member_agent)
        
        elif action == "request_resources":
            # Request resources from faction
            resource_type = params.get("resource", "wood")
            amount = params.get("amount", 1)
            
            if agent.state.faction == "None":
                result["message"] = "Not in a faction - cannot request resources"
            else:
                success, provider_id = self.faction_manager.request_resources(agent, resource_type, amount, self.agents)
                if success:
                    result["success"] = True
                    result["message"] = f"Received {amount} {resource_type} from faction!"
                    
                    if provider_id and provider_id != "faction_pool":
                        provider = next((a for a in self.agents if a.agent_id == provider_id), None)
                        if provider:
                            self.reputation_tracker.record_interaction(provider.agent_id, agent.agent_id, InteractionType.HELPED, {
                                "resource": resource_type,
                                "amount": amount
                            })
                            self._sync_trust(provider, agent)
                else:
                    result["message"] = f"Faction doesn't have {amount} {resource_type}"
        
        elif action == "idle":
            result["success"] = True
            result["message"] = "Idle"
        
        return result
    
    def _get_available_directions(self, x: int, y: int) -> List[str]:
        """Get available directions for movement (all 4 directions)"""
        directions = []
        
        # Check each direction and add if valid
        if x > 0:  # Can move west
            directions.append("west")
        if x < self.map_size - 1:  # Can move east
            directions.append("east")
        if y > 0:  # Can move north
            directions.append("north")
        if y < self.map_size - 1:  # Can move south
            directions.append("south")
        
        # Return all available directions
        return directions
    
    def _move_in_direction(self, x: int, y: int, direction: str) -> Tuple[int, int]:
        """Move 1 unit in the specified direction"""
        if direction == "north":
            return (x, y - 1)
        elif direction == "south":
            return (x, y + 1)
        elif direction == "east":
            return (x + 1, y)
        elif direction == "west":
            return (x - 1, y)
        else:
            return (x, y)  # No movement if invalid direction
    
    def _get_agent_at_position(self, x: int, y: int) -> Optional[PIANOAgent]:
        """Get the agent that controls the given position"""
        for agent in self.agents:
            if (x, y) in agent.state.territory_cells:
                return agent
        return None
    
    async def run_tick(self):
        """Execute one simulation tick using hybrid architecture (utility AI + strategic LLM)"""
        self.current_tick += 1
        tick_start = time.time()
        
        print(f"\n{'='*60}")
        print(f"TICK {self.current_tick}")
        
        # Check if any agents need strategic planning
        strategic_agents = [a for a in self.agents if a.scheduler.is_strategic_tick() and a.state.alive]
        if strategic_agents:
            print(f"[Strategy] {len(strategic_agents)} agents replanning strategy (LLM call)...")
        
        print(f"{'='*60}")
        
        # Update perceptions (fast, no API calls)
        self.update_perceptions()
        
        # Process hunger consumption and death
        for agent in self.agents:
            if agent.state.alive:
                # Consume 1 hunger point per tick
                agent.state.hunger -= 1
                
                # Check if agent dies from hunger
                if agent.state.hunger <= 0:
                    agent.state.alive = False
                    agent.state.hunger = 0
                    print(f"[Death] {agent.agent_id} died from hunger!")
        
        # Refresh economy ledgers before decision making
        for agent in self.agents:
            if agent.state.alive:
                self.economy_manager.update_agent(agent.state)
        
        # Process messages from previous tick
        self.process_messages()
        
        # Get nearby agents for each agent
        nearby_agents_map = self._get_nearby_agents_map()
        
        # Update each agent (runs modules based on schedule + utility AI)
        action_tasks = []
        agent_list = []
        
        for agent in self.agents:
            if agent.state.alive:
                nearby = nearby_agents_map.get(agent.agent_id, [])
                action_tasks.append(agent.update(self._get_world_state(agent), nearby))
                agent_list.append(agent)
        
        # Run agent updates concurrently
        if action_tasks:
            action_decisions = await asyncio.gather(*action_tasks, return_exceptions=True)
            
            # Execute actions from utility AI
            for agent, decision in zip(agent_list, action_decisions):
                if isinstance(decision, Exception):
                    print(f"[Error] Agent {agent.agent_id} update failed: {decision}")
                    continue
                
                action = decision.get("action", "idle")
                params = decision.get("params", {})
                
                # Execute the action
                result = self._execute_agent_action(agent, action, params)
                agent.update_action_result(action, result)
                
                # Log the action
                self._log_action(agent.agent_id, action, params, result)
                
                # Detect strategic events
                nearby = nearby_agents_map.get(agent.agent_id, [])
                events = agent.event_detector.detect_events(
                    agent.agent_id,
                    agent.state,
                    result,
                    self.current_tick,
                    nearby
                )
                
                # If critical event detected, force replan
                if agent.event_detector.should_trigger_replan(agent.agent_id, importance_threshold=0.8):
                    agent.scheduler.force_replan()
        
        # Collect outgoing messages
        self.collect_outgoing_messages()
        
        # Update economy market dynamics
        self.economy_manager.tick()
        
        # Update visualization with agent reasoning
        for agent in self.agents:
            if hasattr(agent.state, 'last_reasoning') and agent.state.last_reasoning:
                reasoning = agent.state.last_reasoning
                self.viz.add_agent_reasoning(
                    reasoning['tick'],
                    reasoning['agent_id'],
                    reasoning['position'],
                    reasoning['utilities'],
                    reasoning['best_action'],
                    reasoning['confidence'],
                    reasoning['hunger'],
                    reasoning['cell_hunger']
                )
        
        if not self.viz.update(self.agents, self.current_tick):
            return False  # User wants to quit
        
        # Tick timing (1 tick per second for better observation)
        elapsed = time.time() - tick_start
        wait_time = max(0, 1.0 - elapsed)  # 1.0s per tick
        
        if wait_time > 0:
            await asyncio.sleep(wait_time)
        
        print(f"[Tick] Completed in {elapsed:.2f}s")
        
        return True
    
    async def run(self):
        """Run the complete simulation"""
        print("\n[Sim] Starting PIANO simulation...")
        print("[Sim] Press SPACE to pause, Q to quit")
        
        running = True
        
        while running and self.current_tick < self.max_ticks:
            if not self.viz.is_paused():
                running = await self.run_tick()
            else:
                # Still update viz when paused
                if not self.viz.update(self.agents, self.current_tick):
                    running = False
                await asyncio.sleep(0.1)
        
        print("\n[Sim] Simulation complete!")
        self._print_final_summary()
        
        # Keep window open
        print("\n[Sim] Press Q to close...")
        while running:
            if not self.viz.update(self.agents, self.current_tick):
                break
            await asyncio.sleep(0.1)
        
        self.viz.cleanup()
    
    def _print_final_summary(self):
        """Print final simulation statistics"""
        print("\n" + "="*80)
        print("FINAL SUMMARY")
        print("="*80)
        
        alive_agents = [a for a in self.agents if a.state.alive]
        dead_agents = [a for a in self.agents if not a.state.alive]
        
        print(f"Total Ticks: {self.current_tick}")
        print(f"Agents Alive: {len(alive_agents)}/{self.num_agents}")
        print(f"Total Messages: {len(self.viz.message_history)}")
        if self.failed_messages:
            recent_failures = list(self.failed_messages)[-5:]
            print(f"Message Failures (last {len(recent_failures)}):")
            for failure in recent_failures:
                print(f"  {failure['sender']}→{failure['recipient']} at {failure['distance']} (limit {failure['allowed']}) intent={failure['intent']}")
        
        print("\nTOP AGENTS:")
        sorted_agents = sorted(self.agents, 
                              key=lambda a: a.state.territory_size + sum(a.state.inventory.values()) + a.state.shelter_protection, 
                              reverse=True)
        
        for i, agent in enumerate(sorted_agents[:5], 1):
            status = "ALIVE" if agent.state.alive else "DEAD"
            score = agent.state.territory_size + sum(agent.state.inventory.values())
            print(f"\n{i}. {agent.agent_id} [{status}] - Score: {score}")
            print(f"   Tech: {agent.state.tech_level}, Shelter: {agent.state.shelter_material} ({agent.state.shelter_area} cells, {agent.state.shelter_protection:.0f} protection)")
            print(f"   Territory: {agent.state.territory_size}, Total Resources: {sum(agent.state.inventory.values())}")
            print(f"   Hunger: {agent.state.hunger}, Inventory: {agent.state.inventory}")
            print(f"   Goal: {agent.state.current_goal}")  # Full goal, not truncated
            if agent.state.current_plan:
                print(f"   Plan: {agent.state.current_plan[0] if agent.state.current_plan else 'None'}")
            if agent.state.reflections:
                print(f"   Latest Reflection: {agent.state.reflections[-1][:100]}...")
        
        # Resource tracking summary
        print("\n" + "="*80)
        print("RESOURCE TRACKING")
        print("="*80)
        for agent in sorted_agents[:3]:
            print(f"\n{agent.agent_id} Resource Log (last 5 events):")
            for log in agent.state.resource_log[-5:]:
                print(f"  Tick {log['tick']}: {log['action']} - {log['details']}")
        
        economy_report = self.economy_manager.generate_economy_report()
        print("\n" + "="*80)
        print("ECONOMY SNAPSHOT")
        print("="*80)
        print(f"Market Prices: {economy_report['market_snapshot']['prices']}")
        for agent_id, ledger in list(economy_report["agent_ledgers"].items())[:5]:
            print(f"  {agent_id} needs: {ledger['needs']} | surplus: {ledger['surplus']} | deficit: {ledger['deficit']}")
        if len(economy_report["agent_ledgers"]) > 5:
            print(f"  ... {len(economy_report['agent_ledgers']) - 5} more agents")
        
        print("\n" + "="*80)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Run PIANO Simulation")
    parser.add_argument("--agents", "-a", type=int, default=1, help="Number of agents")
    parser.add_argument("--ticks", "-t", type=int, default=100, help="Maximum ticks")
    parser.add_argument("--map-size", "-m", type=int, default=10, help="Map size")
    args = parser.parse_args()
    
    # Create and run simulation
    sim = PIANOSimulation(
        num_agents=args.agents,
        max_ticks=args.ticks,
        map_size=args.map_size
    )
    
    # Run async
    asyncio.run(sim.run())


if __name__ == "__main__":
    main()
