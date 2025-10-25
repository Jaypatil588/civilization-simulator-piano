"""
Batch Action Planner - Get 10 ticks of actions for all agents in a single API call
This dramatically speeds up the simulation by reducing API calls from 10 per tick to 1 per 10 ticks
"""

import asyncio
import json
from typing import List, Dict, Any
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

client = None
try:
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        client = OpenAI(api_key=api_key, timeout=60.0, max_retries=2)
        print("[BatchPlanner] OpenAI client initialized")
except Exception as e:
    print(f"[BatchPlanner] Warning: {e}")


async def get_batch_actions_for_all_agents(agents: List[Any], world_state: Dict[str, Any], current_tick: int, num_ticks: int = 10) -> Dict[str, List[str]]:
    """
    Get 10 ticks worth of actions for ALL agents in a SINGLE API call.
    
    Returns: {agent_id: [action1, action2, ..., action10]}
    """
    if not client:
        # Fallback: return idle actions
        return {agent.agent_id: ["idle"] * num_ticks for agent in agents}
    
    try:
        # Build comprehensive context for ALL agents
        agent_contexts = []
        for agent in agents:
            if not agent.state.alive:
                continue
            
            # Calculate power level
            from combat_system import CombatSystem
            power = CombatSystem.calculate_attack_damage(agent.state.tech_level) + agent.state.shelter_protection * 0.2
                
            context = f"""
Agent: {agent.agent_id}
Position: {agent.state.position}
Health: {agent.state.health:.0f}/100
Tech: {agent.state.tech_level} (Attack: {CombatSystem.calculate_attack_damage(agent.state.tech_level):.1f})
Shelter: {agent.state.shelter_material} {agent.state.shelter_area} cells (Protection: {agent.state.shelter_protection:.1f})
Power Level: {power:.1f}
Inventory: {agent.state.inventory}
Traits: {agent.state.traits} (Aggression: {agent.state.aggression_level:.2f})
Faction: {agent.state.faction}
Goal: {agent.state.current_goal}
Nearby Resources: {agent.state.nearby_resources}
Nearby Agents: {agent.state.nearby_agents}
"""
            agent_contexts.append(context)
        
        # Create massive batch prompt for ALL agents
        prompt = f"""You are a strategic planner for a Minecraft survival simulation. Plan the next {num_ticks} actions for ALL {len(agent_contexts)} agents simultaneously.

GAME RULES:
- Agents can only gather 1 resource per tick
- Movement: up to 5 units per tick  
- Trading: only with adjacent agents (distance = 1)
- Tech upgrades: wood→stone(3 stone), stone→iron(5 iron), iron→diamond(8 diamond)
- Shelter: minimum 4x4 (16 cells), costs 2 wood/cell or 1 stone/cell
- Combat: adjacency required, winner takes loser's inventory
- Attack damage: base 1.0 * tool multiplier (wood=1x, stone=1.5x, iron=2x, diamond=3x)
- Shelter protection: area * material multiplier (wood=1x, stone=2x)
- Factions: agents can collaborate for mutual benefit

AVAILABLE ACTIONS:
explore, gather, progress_tech, build_shelter [material] [area], trade [agent] [give] [amt] [want] [amt], message [agent] [text], attack [agent], collaborate [agent], recruit [agent], share_resources, request_resources [resource] [amount], build, idle

STRATEGIC CONSIDERATIONS:
- Attack when you have higher power AND target has valuable resources
- Build shelter BEFORE attacking to survive counter-attacks
- Collaborate with peaceful nearby agents for protection
- Aggressive agents should attack when power ratio > 1.5
- Peaceful agents should focus on shelter and factions
- Resource-rich agents are prime targets - build defenses!

AGENTS:
{chr(10).join(agent_contexts)}

Return a JSON object where each key is an agent name and value is an array of {num_ticks} actions.
Example format:
{{
  "One": ["explore", "gather", "gather", "build_shelter wood 16", "gather", "progress_tech", "gather", "collaborate Two", "gather", "build"],
  "Two": ["gather", "explore", "gather", "trade One wood 2 stone 1", "gather", "build_shelter stone 16", "gather", "attack Three", "recruit Four", "explore"],
  "Three": ["gather", "gather", "build_shelter wood 25", "gather", "gather", "progress_tech", "gather", "explore", "gather", "gather"]
}}

Strategic tips for each agent based on their traits:
- AGGRESSIVE agents: Build shelter early, then attack weaker targets with valuable resources
- PEACEFUL agents: Form factions with nearby peaceful agents, build strong shelters, SHARE RESOURCES
- STRATEGIC agents: Balance resource gathering, tech upgrades, and shelter building
- Agents should assess nearby agent power levels before attacking
- Collaborate when both agents benefit (close distance, complementary resources)
- Recruit to faction after forming one to build strength in numbers
- Faction members can share_resources to pool and redistribute evenly
- Faction members can request_resources [resource] [amount] from faction pool/members

Return ONLY the JSON object, no other text:"""
        
        # Make single API call for ALL agents
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model="gpt-4o",  # Use most capable model for batch planning
            messages=[
                {"role": "system", "content": "You are a strategic game AI that outputs only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2000  # Larger token limit for all agents
        )
        
        # Parse response
        response_text = response.choices[0].message.content.strip()
        
        # Extract JSON
        if "```" in response_text:
            start = response_text.find("{")
            end = response_text.rfind("}") + 1
            response_text = response_text[start:end]
        
        batch_actions = json.loads(response_text)
        
        # Validate and sanitize actions
        valid_actions = {"explore", "gather", "progress_tech", "attack", "build", "trade", "message", "build_shelter", "collaborate", "recruit", "share_resources", "request_resources", "idle"}
        sanitized_batch = {}
        
        for agent in agents:
            if agent.agent_id in batch_actions:
                actions = batch_actions[agent.agent_id]
                
                # Sanitize each action
                sanitized = []
                for action_str in actions:
                    action_name = action_str.split()[0].lower() if action_str else "idle"
                    if action_name in valid_actions:
                        sanitized.append(action_str)
                    else:
                        sanitized.append("idle")
                
                # Ensure exactly num_ticks actions
                while len(sanitized) < num_ticks:
                    sanitized.append("gather")
                sanitized = sanitized[:num_ticks]
                
                sanitized_batch[agent.agent_id] = sanitized
            else:
                # Agent not in response, default to gather
                sanitized_batch[agent.agent_id] = ["gather"] * num_ticks
        
        print(f"[BatchPlanner] Planned {num_ticks} ticks for {len(sanitized_batch)} agents in 1 API call!")
        return sanitized_batch
        
    except Exception as e:
        print(f"[BatchPlanner] Error: {e}")
        print("[BatchPlanner] Falling back to default actions")
        # Fallback: diverse default actions
        default = ["explore", "gather", "gather", "explore", "gather", "build", "gather", "explore", "gather", "progress_tech"]
        return {agent.agent_id: default[:num_ticks] for agent in agents if agent.state.alive}

