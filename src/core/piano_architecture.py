"""
PIANO (Parallel Information Aggregation via Neural Orchestration) Architecture

Based on Project Sid paper: "Many-agent simulations toward AI civilization"
Implements concurrent modules with a bottleneck Cognitive Controller.
"""

import asyncio
import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import deque
import json
from openai import OpenAI
import os
from dotenv import load_dotenv

from ..agents.reputation_system import InteractionType
from ..agents.trust_system import SimpleTrustSystem
from ..world.business_system import BusinessSystem
from .utility_ai import UtilityAI
from ..ai.memory_retrieval import MemoryRetrieval
from ..ai.local_llm import local_llm
from .config import Config

# Load environment variables from .env file
load_dotenv()

# OpenAI client (shared across all agents)
client = None
try:
    # First try to get API key from environment
    api_key = os.environ.get("OPENAI_API_KEY")
    
    # If not found or it's the placeholder, try reading from .env file directly
    if not api_key or api_key.startswith("sk-your-"):
        try:
            with open('.env', 'r') as f:
                for line in f:
                    if line.startswith('OPENAI_API_KEY='):
                        api_key = line.split('=', 1)[1].strip()
                        break
        except FileNotFoundError:
            pass
    
    if api_key and not api_key.startswith("sk-your-"):
        client = OpenAI(api_key=api_key, timeout=10.0, max_retries=1)
        print("[PIANO] OpenAI client initialized (optimized)")
    else:
        print("[PIANO] Warning: No valid OpenAI API key found")
except Exception as e:
    print(f"[PIANO] Warning: OpenAI initialization failed: {e}")


class ModuleState(Enum):
    """State of a PIANO module"""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class Memory:
    """Memory entry with timestamp and content"""
    timestamp: float
    content: str
    memory_type: str  # "observation", "action", "social", "goal"
    importance: float = 0.5  # 0.0 to 1.0


@dataclass
class MessageIntent(Enum):
    """Structured intents for inter-agent communication"""
    # Basic Actions - Requesting
    GENERAL = "general"
    REQUEST_RESOURCE = "request_resource"
    REQUEST_HELP = "request_help"
    REQUEST_MEETING = "request_meeting"
    REQUEST_PROTECTION = "request_protection"
    
    # Basic Actions - Responding
    OFFER_RESOURCE = "offer_resource"
    OFFER_HELP = "offer_help"
    ACCEPT_REQUEST = "accept_request"
    REJECT_REQUEST = "reject_request"
    GIVE_FOOD = "give_food"
    GIVE_RESOURCES = "give_resources"
    
    # Social Actions
    GREETING = "greeting"
    APOLOGY = "apology"
    COMPLAINT = "complaint"
    JOKE = "joke"
    PROPOSE_MARRIAGE = "propose_marriage"
    ACCEPT_MARRIAGE = "accept_marriage"
    
    # Hostile Actions
    THREAT = "threat"
    INSULT = "insult"
    YELL_AT = "yell_at"
    
    # Political & Strategic Actions - Diplomacy
    FORM_ALLIANCE = "form_alliance"
    INVITE_MEETING = "invite_meeting"
    DECLINE_MEETING = "decline_meeting"
    HOST_MEETING = "host_meeting"
    ATTEND_MEETING = "attend_meeting"
    SEND_REPRESENTATIVE = "send_representative"
    GIVE_SPEECH = "give_speech"
    
    # Political & Strategic Actions - Subterfuge
    SHARE_SECRET = "share_secret"
    SPREAD_RUMOR = "spread_rumor"
    SPREAD_PROPAGANDA = "spread_propaganda"
    LIE = "lie"
    EXPOSE_SECRET = "expose_secret"
    ACCUSE = "accuse"
    
    # Political & Strategic Actions - Declarations
    MAKE_ANNOUNCEMENT = "make_announcement"
    DECLARE_WAR = "declare_war"
    DECLARE_INDEPENDENCE = "declare_independence"
    DECLARE_ENEMY = "declare_enemy"
    
    # Political & Strategic Actions - Negotiation
    NEGOTIATE_TRADE = "negotiate_trade"
    NEGOTIATE_BOUNTY = "negotiate_bounty"
    REQUEST_EXTRADITION = "request_extradition"
    REJECT_EXTRADITION = "reject_extradition"
    OFFER_TRADE = "offer_trade"
    OFFER_PRISONER_TRADE = "offer_prisoner_trade"
    
    # Legacy/Additional
    DIPLOMATIC_PROPOSAL = "diplomatic_proposal"
    STRATEGIC_ALERT = "strategic_alert"


class MessageUrgency(Enum):
    """Urgency levels for message handling"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Message:
    """Message between agents with structured intent"""
    sender_id: str
    recipient_id: str
    content: str
    timestamp: float
    message_type: str  # "direct", "broadcast", "request", "response", "social", "hostile", "diplomatic", "strategic"
    
    # Structured communication data
    intent: MessageIntent = field(default_factory=lambda: MessageIntent.GENERAL)
    urgency: MessageUrgency = field(default_factory=lambda: MessageUrgency.NORMAL)
    topic: str = ""
    message_metadata: Dict[str, Any] = field(default_factory=dict)  # Request details, trade terms, etc.
    requires_response: bool = False
    conversation_id: str = ""  # Track multi-turn conversations
    response_to: str = ""  # Message ID this is responding to
    max_range: int = 10  # Maximum delivery range in blocks - ENFORCED
    distance_at_send: Optional[int] = None  # Sender-recipient distance when queued
    credibility: float = 0.5  # Sender-reported credibility (0-1)
    trust_hint: float = 0.0  # Suggested trust delta if action taken
    
    def __post_init__(self):
        """Ensure communication range is enforced"""
        if self.max_range > 10:
            self.max_range = 10  # Hard limit for communication range
    

@dataclass
class AgentState:
    """
    Shared state accessible by all modules.
    This is the "blackboard" that modules read from and write to.
    """
    # Identity
    agent_id: str
    position: Tuple[int, int]
    
    # Memory systems (different timescales)
    working_memory: List[str] = field(default_factory=list)  # Current context (5-10 items)
    short_term_memory: deque = field(default_factory=lambda: deque(maxlen=50))  # Recent events
    long_term_memory: List[Memory] = field(default_factory=list)  # Important memories
    
    # Perception
    observations: List[str] = field(default_factory=list)  # What agent sees now
    nearby_agents: List[str] = field(default_factory=list)
    nearby_resources: Dict[str, int] = field(default_factory=dict)
    
    # Social
    relationships: Dict[str, float] = field(default_factory=dict)  # agent_id -> sentiment (-1 to 1)
    social_goals: List[str] = field(default_factory=list)
    incoming_messages: List[Message] = field(default_factory=list)
    outgoing_messages: List[Message] = field(default_factory=list)
    active_conversations: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # agent_id -> conversation state
    diplomatic_agenda: List[str] = field(default_factory=list)
    communication_cooldowns: Dict[str, float] = field(default_factory=dict)
    
    # Goals and plans
    current_goal: str = ""
    subgoals: List[str] = field(default_factory=list)
    current_plan: List[str] = field(default_factory=list)
    
    # Actions
    last_action: str = ""
    last_action_result: Dict[str, Any] = field(default_factory=dict)
    action_history: List[Tuple[str, bool]] = field(default_factory=list)  # (action, success)
    
    # Inventory and status
    inventory: Dict[str, int] = field(default_factory=dict)
    resource_log: List[Dict[str, Any]] = field(default_factory=list)  # Track every resource change
    tech_level: str = "wood_tools"
    territory_size: int = 1
    territory_cells: List[Tuple[int, int]] = field(default_factory=list)  # List of cells agent controls
    alive: bool = True
    
    # Shelter and defense (updated system)
    shelter_area: int = 0  # Shelter area in grid cells (minimum 16 for 4x4)
    shelter_material: str = "none"  # "none", "wood", "stone"
    shelter_protection: float = 0.0  # material_multiplier * shelter_area
    shelter_position: Tuple[int, int] = (0, 0)  # Top-left corner of shelter
    shelter_bounds: List[Tuple[int, int]] = field(default_factory=list)  # Polygon vertices
    
    # Combat stats
    health: float = 100.0  # Health points
    attack_damage: float = 1.0  # Base damage * tool multiplier
    
    # Hunger system
    hunger: int = 5  # Starting hunger points, dies at 0
    
    # Agent reasoning for visualization
    last_reasoning: Dict[str, Any] = field(default_factory=dict)  # Last reasoning data for GUI
    
    # Personality traits (for decision making)
    traits: List[str] = field(default_factory=list)  # ["aggressive", "peaceful", "strategic", etc.]
    aggression_level: float = 0.5  # 0.0 = peaceful, 1.0 = very aggressive
    
    # Enhanced personality system (Phase 2)
    social_stance: str = "neutral"  # "peaceful", "aggressive", "isolationist"
    personality_flags: List[str] = field(default_factory=list)  # ["ambitious", "paranoid", "trusting", "chaotic", "honorable"]
    skill_interests: List[str] = field(default_factory=list)  # ["builder", "economist", "artist", "journalist"]
    confidence_level: float = 0.5  # Impacts willingness to take risks
    stress_level: float = 0.2  # Impacts perception bias and trust decay
    trust_bands: Dict[str, str] = field(default_factory=dict)  # agent_id -> band label
    last_trust_update: Dict[str, float] = field(default_factory=dict)  # agent_id -> timestamp
    
    # Marriage and special relationships
    married_to: str = ""  # agent_id of spouse (if married)
    marriage_tick: int = 0
    
    # Faction system
    faction: str = "None"  # Faction name or "None"
    faction_members: List[str] = field(default_factory=list)  # Other members if leader
    faction_leader: str = ""  # Leader's agent_id if in faction
    
    # Reflection and learning
    reflections: List[str] = field(default_factory=list)  # Self-assessment notes
    strategy_adjustments: List[str] = field(default_factory=list)  # What agent learned
    
    # Knowledge and rumor system
    knowledge_base: List[str] = field(default_factory=list)
    rumor_bank: List[str] = field(default_factory=list)
    intelligence_reports: Dict[str, Any] = field(default_factory=dict)
    
    # Economy and logistics
    resource_needs: Dict[str, int] = field(default_factory=dict)
    production_assignments: Dict[str, Any] = field(default_factory=dict)
    economic_profile: Dict[str, Any] = field(default_factory=dict)
    trade_intentions: List[Dict[str, Any]] = field(default_factory=list)
    
    # System handles (shared managers)
    system_handles: Dict[str, Any] = field(default_factory=dict)
    
    # Module outputs
    module_outputs: Dict[str, Any] = field(default_factory=dict)
    
    # Additional attributes for new systems
    visited_positions: List[Tuple[int, int]] = field(default_factory=list)
    personality_traits: Dict[str, float] = field(default_factory=dict)


class PIANOModule:
    """Base class for all PIANO modules"""
    
    def __init__(self, name: str, agent_state: AgentState):
        self.name = name
        self.agent_state = agent_state
        self.state = ModuleState.IDLE
        self.last_run = 0.0
        self.run_interval = 1.0  # How often to run (seconds)
        
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute module logic. Override in subclasses."""
        raise NotImplementedError
    
    def should_run(self, current_time: float) -> bool:
        """Check if module should run based on interval"""
        return (current_time - self.last_run) >= self.run_interval
    
    async def call_llm(self, prompt: str, system_message: str = None, model: str = None) -> str:
        """Call LLM (local or OpenAI) with optimized settings"""
        # Use local LLM by default if configured
        if Config.USE_LOCAL_LLM:
            try:
                return await local_llm.generate_async(
                    prompt=prompt,
                    system_message=system_message,
                    max_tokens=Config.MAX_LLM_TOKENS,
                    temperature=Config.LLM_TEMPERATURE
                )
            except Exception as e:
                print(f"[{self.name}] Local LLM call failed: {e}")
                # Fallback to OpenAI if local fails
                if client:
                    return await self._call_openai(prompt, system_message, model)
                return f"[Error: {str(e)}]"
        else:
            # Use OpenAI
            if client:
                return await self._call_openai(prompt, system_message, model)
            return "[LLM unavailable]"
    
    async def _call_openai(self, prompt: str, system_message: str = None, model: str = "gpt-4o-mini") -> str:
        """Fallback OpenAI call"""
        try:
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            response = await asyncio.to_thread(
                client.chat.completions.create,
                model=model,
                messages=messages,
                temperature=Config.LLM_TEMPERATURE,
                max_tokens=Config.MAX_LLM_TOKENS,
                timeout=Config.LLM_TIMEOUT
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"[{self.name}] OpenAI call failed: {e}")
            return f"[Error: {str(e)}]"


class MemoryModule(PIANOModule):
    """Manages working memory using embedding-based retrieval system"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Memory", agent_state)
        self.run_interval = 1.0
        self.memory_retrieval = MemoryRetrieval()  # Now handles network failures gracefully
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Manage memory systems with embedding-based retrieval"""
        self.state = ModuleState.RUNNING
        
        # Add new observations to memory
        if self.agent_state.observations:
            for obs in self.agent_state.observations[-3:]:
                memory_type = self._classify_observation(obs)
                self.memory_retrieval.add_memory(
                    content=obs,
                    importance=0.5,  # Base importance
                    memory_type=memory_type,
                    tick=world_state.get('tick', 0)
                )
        
        # Retrieve relevant memories for current situation
        current_context = self._build_context(world_state)
        relevant_memories = self.memory_retrieval.retrieve(
            query=current_context,
            current_tick=world_state.get('tick', 0),
            k=Config.MEMORY_RETRIEVAL_K
        )
        
        # Update agent state with retrieved memories
        self.agent_state.working_memory = [m['content'] for m in relevant_memories[:3]]
        
        # Store memory retrieval system in agent state
        self.agent_state.system_handles['memory_retrieval'] = self.memory_retrieval
        
        self.state = ModuleState.COMPLETED
        return {"memories_retrieved": len(relevant_memories)}
    
    def _classify_observation(self, obs: str) -> str:
        """Rule-based classification (NO LLM)"""
        obs_lower = obs.lower()
        if any(word in obs_lower for word in ["attack", "combat", "fight", "damage"]):
            return "combat"
        elif any(word in obs_lower for word in ["trade", "give", "receive"]):
            return "trade"
        elif any(word in obs_lower for word in ["message", "talk", "say", "alliance"]):
            return "social"
        elif any(word in obs_lower for word in ["explore", "discover", "move"]):
            return "exploration"
        else:
            return "gathering"
    
    def _build_context(self, world_state: Dict[str, Any]) -> str:
        """Build context string for memory retrieval"""
        context_parts = []
        
        # Current position and resources
        context_parts.append(f"Position: {self.agent_state.position}")
        context_parts.append(f"Inventory: {self.agent_state.inventory}")
        
        # Nearby agents
        if self.agent_state.nearby_agents:
            context_parts.append(f"Nearby agents: {', '.join(self.agent_state.nearby_agents)}")
        
        # Current goal
        if self.agent_state.current_goal:
            context_parts.append(f"Goal: {self.agent_state.current_goal}")
        
        return " ".join(context_parts)


class SocialAwarenessModule(PIANOModule):
    """Handles Theory of Mind - understanding others' intentions"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("SocialAwareness", agent_state)
        self.run_interval = 3.0  # Update every 3 seconds
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze social situation and update relationships"""
        self.state = ModuleState.RUNNING
        
        # Get nearby agents
        nearby = self.agent_state.nearby_agents
        
        if not nearby:
            self.state = ModuleState.COMPLETED
            return {"nearby_agents": 0}
        
        # Analyze recent interactions
        recent_interactions = []
        for msg in self.agent_state.incoming_messages[-5:]:
            if msg.sender_id in nearby:
                recent_interactions.append(f"{msg.sender_id}: {msg.content}")
        
        if recent_interactions:
            # Use LLM to assess sentiments
            interaction_text = "\n".join(recent_interactions)
            prompt = f"""You are {self.agent_state.agent_id}. Analyze these recent interactions:
{interaction_text}

For each person, rate their sentiment toward you from -1 (hostile) to +1 (friendly).
Format: Name: score
Keep it brief."""
            
            result = await self.call_llm(prompt, "You are a social psychologist analyzing interactions.", "gpt-4o-mini")
            
            # Parse and update relationships
            for line in result.split('\n'):
                if ':' in line:
                    parts = line.split(':')
                    if len(parts) == 2:
                        name = parts[0].strip()
                        try:
                            score = float(parts[1].strip())
                            self.agent_state.relationships[name] = max(-1, min(1, score))
                        except:
                            pass
        
        self.state = ModuleState.COMPLETED
        return {"relationships_tracked": len(self.agent_state.relationships)}


class GoalGenerationModule(PIANOModule):
    """Generates and updates agent goals based on context"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("GoalGeneration", agent_state)
        self.run_interval = 5.0  # Update every 5 seconds
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate new goals based on current situation"""
        self.state = ModuleState.RUNNING
        
        # Build context
        context_parts = []
        context_parts.append(f"Position: {self.agent_state.position}")
        context_parts.append(f"Inventory: {self.agent_state.inventory}")
        context_parts.append(f"Tech: {self.agent_state.tech_level}")
        context_parts.append(f"Territory: {self.agent_state.territory_size}")
        
        if self.agent_state.nearby_resources:
            context_parts.append(f"Nearby resources: {self.agent_state.nearby_resources}")
        
        if self.agent_state.nearby_agents:
            context_parts.append(f"Nearby agents: {', '.join(self.agent_state.nearby_agents)}")
        
        if self.agent_state.relationships:
            allies = [k for k, v in self.agent_state.relationships.items() if v > 0.3]
            enemies = [k for k, v in self.agent_state.relationships.items() if v < -0.3]
            if allies:
                context_parts.append(f"Allies: {', '.join(allies)}")
            if enemies:
                context_parts.append(f"Rivals: {', '.join(enemies)}")
        
        context = "\n".join(context_parts)
        
        prompt = f"""You are agent {self.agent_state.agent_id} in a survival simulation.

Current situation:
{context}

Current goal: {self.agent_state.current_goal or "None"}

What should be your PRIMARY goal right now? Consider:
- Survival needs (food, resources)
- Progression (better tools)
- Social opportunities (trade, alliances)
- Territory expansion
- Competition with rivals

State ONE clear, specific goal in one sentence."""
        
        new_goal = await self.call_llm(prompt, "You are a strategic planner for an autonomous agent.")
        
        if new_goal and len(new_goal) > 10:
            self.agent_state.current_goal = new_goal
            # Generate subgoals
            subgoal_prompt = f"To achieve '{new_goal}', list 2-3 immediate subgoals (bullet points):"
            subgoals = await self.call_llm(subgoal_prompt, model="gpt-4o-mini")
            
            if subgoals:
                self.agent_state.subgoals = [s.strip('- ').strip() for s in subgoals.split('\n') if s.strip()]
        
        self.state = ModuleState.COMPLETED
        return {"goal": self.agent_state.current_goal}


class ActionAwarenessModule(PIANOModule):
    """Monitors action outcomes and detects discrepancies (grounding)"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("ActionAwareness", agent_state)
        self.run_interval = 1.0  # Check after each action
        self.expected_outcome = None
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Check if last action had expected outcome"""
        self.state = ModuleState.RUNNING
        
        if not self.agent_state.last_action:
            self.state = ModuleState.COMPLETED
            return {"check": "no_action"}
        
        # Check if action succeeded
        result = self.agent_state.last_action_result
        success = result.get("success", False)
        message = result.get("message", "")
        
        # Record in action history
        self.agent_state.action_history.append((self.agent_state.last_action, success))
        
        # If action failed, note it
        if not success:
            failure_note = f"Action '{self.agent_state.last_action}' failed: {message}"
            self.agent_state.short_term_memory.append(failure_note)
            self.agent_state.working_memory.append(failure_note)
        
        self.state = ModuleState.COMPLETED
        return {"last_action_success": success}


class StrategicPlanningModule(PIANOModule):
    """
    Strategic planning module that runs every 5 ticks to make globally optimal decisions.
    Analyzes the entire game state and creates long-term strategic plans.
    """
    
    def __init__(self, agent_state: AgentState):
        super().__init__("StrategicPlanning", agent_state)
        self.run_interval = 5.0  # Run every 5 ticks
        self.last_strategic_tick = 0
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Make strategic decisions every 5 ticks"""
        self.state = ModuleState.RUNNING
        
        current_tick = world_state.get('tick', 0)
        
        # Only run every 5 ticks
        if current_tick - self.last_strategic_tick < 5:
            self.state = ModuleState.IDLE
            return {"action": "continue", "message": "Not time for strategic planning"}
        
        self.last_strategic_tick = current_tick
        
        # Gather comprehensive strategic information
        strategic_context = []
        
        # Time and urgency analysis
        max_ticks = world_state.get('max_ticks', 240)
        ticks_remaining = max_ticks - current_tick
        time_progress = current_tick / max_ticks
        
        strategic_context.append(f"STRATEGIC ANALYSIS - Tick {current_tick}/{max_ticks}")
        strategic_context.append(f"Time remaining: {ticks_remaining} ticks ({time_progress:.1%} complete)")
        
        # Global agent analysis
        all_agents = world_state.get('agents', {})
        strategic_context.append(f"Global agent count: {len(all_agents)}")
        
        # My position relative to others
        my_pos = self.agent_state.position
        my_resources = sum(self.agent_state.inventory.values())
        my_tech = self.agent_state.tech_level
        
        strategic_context.append(f"My status: Position {my_pos}, Resources: {my_resources}, Tech: {my_tech}")
        
        # Analyze other agents
        for agent_id, agent_data in all_agents.items():
            if agent_id != self.agent_id:
                distance = abs(agent_data.position[0] - my_pos[0]) + abs(agent_data.position[1] - my_pos[1])
                their_resources = sum(agent_data.inventory.values())
                strategic_context.append(f"{agent_id}: Distance {distance}, Resources {their_resources}, Tech {agent_data.tech_level}")
        
        # Market analysis
        economy = world_state.get('economy', {})
        market = economy.get('market', {})
        if market:
            strategic_context.append(f"Market prices: {market.get('prices', {})}")
        
        context = "\n".join(strategic_context)
        
        # Strategic planning prompt
        prompt = f"""You are {self.agent_state.agent_id} conducting strategic analysis for global optimization.

STRATEGIC CONTEXT:
{context}

CRITICAL STRATEGIC DECISIONS:
Based on the global state, what should be my strategic priorities for the next 5 ticks?

Consider:
1. Time urgency - what must be accomplished before the end?
2. Competitive positioning - how do I rank vs other agents?
3. Resource optimization - what resources give maximum advantage?
4. Alliance opportunities - who should I collaborate with or compete against?
5. Technology progression - what upgrades are most critical?
6. Territorial control - should I expand or consolidate?

Provide a strategic plan for the next 5 ticks that maximizes global advantage.

Strategic Plan:"""
        
        strategic_plan = await self.call_llm(prompt, "You are a strategic analyst making global optimization decisions.")
        
        # Store strategic plan
        self.agent_state.strategic_plan = strategic_plan
        self.agent_state.last_strategic_update = current_tick
        
        self.state = ModuleState.COMPLETED
        return {"action": "strategic_plan", "plan": strategic_plan, "message": "Strategic plan updated"}


class CognitiveController(PIANOModule):
    """
    The bottleneck decision-maker. Synthesizes info from all modules
    and makes high-level decisions.
    """
    
    def __init__(self, agent_state: AgentState):
        super().__init__("CognitiveController", agent_state)
        self.run_interval = 1.0  # Make decision every tick
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Make high-level decision using Utility AI or LLM"""
        self.state = ModuleState.RUNNING
        
        # Initialize utility AI if not already done
        if not hasattr(self, 'utility_ai'):
            self.utility_ai = UtilityAI(self.agent_state)
        
        # Retrieve relevant memories
        memory_retrieval = self.agent_state.system_handles.get('memory_retrieval')
        relevant_memories = []
        if memory_retrieval:
            current_context = f"Position: {self.agent_state.position}, Inventory: {self.agent_state.inventory}"
            relevant_memories = memory_retrieval.retrieve(
                query=current_context,
                current_tick=world_state.get('tick', 0),
                k=5
            )
        
        # Calculate utilities using Utility AI
        best_action, confidence, all_utilities = self.utility_ai.get_best_action(world_state)
        
        # Store reasoning for visualization
        reasoning_data = {
            'tick': world_state.get('tick', 0),
            'agent_id': self.agent_state.agent_id,
            'position': self.agent_state.position,
            'utilities': all_utilities,
            'best_action': best_action,
            'confidence': confidence,
            'hunger': self.agent_state.hunger,
            'cell_hunger': world_state.get('hunger_points', 0)
        }
        self.agent_state.last_reasoning = reasoning_data
        
        # Decide whether to use LLM or utility AI
        use_llm = False
        
        # Use LLM only if:
        # 1. Low confidence (utilities too close)
        if confidence < Config.UTILITY_AI_THRESHOLD or (max(all_utilities.values()) - min(all_utilities.values()) < 0.15):
            use_llm = True
            print(f"  Using LLM: Low confidence")
        
        # 2. Novel/complex situation
        elif self.utility_ai.is_novel_situation(world_state):
            use_llm = True
            print(f"  Using LLM: Novel situation")
        
        # 3. Strategic planning tick (every N ticks)
        elif world_state.get('tick', 0) % Config.LLM_DECISION_INTERVAL == 0:
            use_llm = True
            print(f"  Using LLM: Strategic planning tick")
        
        if use_llm:
            # Retrieve relevant memories and call LLM
            action = await self._llm_decision(world_state, all_utilities)
            method = "llm"
            print(f"  LLM Decision: {action}")
        else:
            # Use utility AI decision
            action = best_action
            method = "utility"
            print(f"  Utility AI Decision: {action}")
        
        # Parse and return action
        self.agent_state.module_outputs["cognitive_decision"] = {
            "action": action,
            "method": method,
            "utilities": all_utilities,
            "confidence": confidence
        }
        
        self.state = ModuleState.COMPLETED
        return {"action": action, "method": method}
    
    async def _llm_decision(self, world_state: Dict[str, Any], utilities: Dict[str, float]) -> str:
        """Make LLM-based decision with retrieved memories"""
        # Retrieve relevant memories
        memory_retrieval = self.agent_state.system_handles.get('memory_retrieval')
        relevant_memories = []
        if memory_retrieval:
            current_context = f"Position: {self.agent_state.position}, Inventory: {self.agent_state.inventory}"
            relevant_memories = memory_retrieval.retrieve(
                query=current_context,
                current_tick=world_state.get('tick', 0),
                k=5
            )
        
        # Build context with memories
        context_parts = []
        context_parts.append(f"I am at {self.agent_state.position}")
        context_parts.append(f"Tech level: {self.agent_state.tech_level}")
        context_parts.append(f"Inventory: {self.agent_state.inventory}")
        context_parts.append(f"Hunger: {self.agent_state.hunger}")
        context_parts.append(f"Hunger points available here: {world_state.get('hunger_points', 0)}")
        
        # Add utility scores for LLM context
        context_parts.append(f"Utility scores: {utilities}")
        
        # Add relevant memories
        if relevant_memories:
            memory_context = "; ".join([m['content'] for m in relevant_memories[:3]])
            context_parts.append(f"Relevant memories: {memory_context}")
        
        # Time awareness
        if 'tick' in world_state and 'max_ticks' in world_state:
            current_tick = world_state['tick']
            max_ticks = world_state['max_ticks']
            time_progress = current_tick / max_ticks
            context_parts.append(f"TIME: Tick {current_tick}/{max_ticks} ({time_progress:.1%} complete)")
        
        context = "\n".join(context_parts)
        
        # LLM decision prompt
        prompt = f"""You are {self.agent_state.agent_id} in a survival simulation.

SITUATION:
{context}

Choose the SINGLE BEST action for maximum global advantage. Format: action_name [params]

ACTIONS:
1. explore - Move up to 5 units
2. gather - Collect 1 resource
3. eat - Consume hunger points from current cell
4. progress_tech - Upgrade tools
5. build_shelter - Build defense
6. trade [agent_id] [give] [amount] [want] [amount] - Trade with adjacent agent
7. message [agent_id] [content] [intent] - Send message
8. collaborate [agent_id] - Form faction
9. attack [agent_id] - Attack adjacent agent
10. idle - Do nothing

Decision:"""
        
        decision = await self.call_llm(prompt, "You are making strategic decisions.")
        
        # Parse decision
        if decision:
            parts = decision.strip().split(None, 1)
            return parts[0].lower()
        
        return "idle"


class TalkingModule(PIANOModule):
    """Handles communication with other agents"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Talking", agent_state)
        self.run_interval = 0.5  # Can talk frequently
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Process messages and generate responses"""
        self.state = ModuleState.RUNNING
        
        # Check cognitive controller decision
        decision = self.agent_state.module_outputs.get("cognitive_decision", {})
        
        if decision.get("action") == "message":
            # Send message
            params = decision.get("params", {})
            recipient = params.get("recipient", "")
            content = params.get("content", "")
            intent_str = params.get("intent", "general")
            urgency = params.get("urgency", MessageUrgency.NORMAL)
            topic = params.get("topic", "")
            metadata = params.get("metadata", {})
            
            # Convert intent string to enum
            try:
                intent = MessageIntent(intent_str)
            except ValueError:
                intent = MessageIntent.GENERAL
            
            if isinstance(urgency, str):
                try:
                    urgency = MessageUrgency(urgency)
                except ValueError:
                    urgency = MessageUrgency.NORMAL
            
            if recipient and content:
                msg = Message(
                    sender_id=self.agent_state.agent_id,
                    recipient_id=recipient,
                    content=content,
                    timestamp=time.time(),
                    message_type=params.get("message_type", "direct"),
                    intent=intent if isinstance(intent, MessageIntent) else MessageIntent.GENERAL,
                    urgency=urgency if isinstance(urgency, MessageUrgency) else MessageUrgency.NORMAL,
                    topic=topic,
                    message_metadata=metadata,
                    requires_response=params.get("requires_response", False),
                    conversation_id=params.get("conversation_id", ""),
                    response_to=params.get("response_to", ""),
                    max_range=params.get("max_range", 10),
                    credibility=params.get("credibility", 0.5),
                    trust_hint=params.get("trust_hint", 0.0)
                )
                self.agent_state.outgoing_messages.append(msg)
                
                self.state = ModuleState.COMPLETED
                return {"sent_message": True, "to": recipient}
        
        self.state = ModuleState.COMPLETED
        return {"sent_message": False}


class PerceptionModule(PIANOModule):
    """Enhanced perception - processes raw observations into meaningful insights"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Perception", agent_state)
        self.run_interval = 1.0  # Process every tick
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze observations and identify threats/opportunities"""
        self.state = ModuleState.RUNNING
        
        insights = []
        
        # Analyze resources
        if self.agent_state.nearby_resources:
            total_resources = sum(self.agent_state.nearby_resources.values())
            if total_resources > 20:
                insights.append("Rich resource area detected")
            elif total_resources < 5:
                insights.append("Resource scarcity - need to move")
        
        # Analyze nearby agents (threats vs opportunities)
        if self.agent_state.nearby_agents:
            if len(self.agent_state.nearby_agents) > 3:
                insights.append("Crowded area - high competition")
            insights.append(f"{len(self.agent_state.nearby_agents)} agents nearby - potential for trade or conflict")
        
        # Update working memory with insights
        for insight in insights:
            if insight not in self.agent_state.working_memory:
                self.agent_state.working_memory.append(insight)
        
        self.state = ModuleState.COMPLETED
        return {"insights": insights}


class PlanningModule(PIANOModule):
    """Detailed multi-step planning beyond high-level goals"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Planning", agent_state)
        self.run_interval = 4.0  # Create plans every 4 seconds
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Create detailed action plans"""
        self.state = ModuleState.RUNNING
        
        if not self.agent_state.current_goal:
            self.state = ModuleState.COMPLETED
            return {"plan": []}
        
        # Create multi-step plan using LLM
        context = f"""
Goal: {self.agent_state.current_goal}
Current Tech: {self.agent_state.tech_level}
Inventory: {self.agent_state.inventory}
Shelter: {self.agent_state.shelter_material} ({self.agent_state.shelter_area} cells)
Nearby Resources: {self.agent_state.nearby_resources}
Nearby Agents: {len(self.agent_state.nearby_agents)}
"""
        
        prompt = f"""You are a strategic planner. Given this situation:
{context}

Create a 3-5 step tactical plan to achieve the goal. Each step should be specific and actionable.
Format as a numbered list."""
        
        plan_text = await self.call_llm(prompt, "You are a tactical planning AI.", "gpt-4o-mini")
        
        if plan_text and len(plan_text) > 20:
            # Parse plan into steps
            steps = [s.strip('- ').strip() for s in plan_text.split('\n') if s.strip() and len(s.strip()) > 10]
            self.agent_state.current_plan = steps[:5]
        
        self.state = ModuleState.COMPLETED
        return {"plan_steps": len(self.agent_state.current_plan)}


class ReflectionModule(PIANOModule):
    """Batch reflection system that runs every 50 ticks"""
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Reflection", agent_state)
        self.run_interval = Config.REFLECTION_INTERVAL  # Run every 50 ticks
        self.last_reflection_tick = 0
        self.pending_experiences = []
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Batch reflection every 50 ticks"""
        self.state = ModuleState.RUNNING
        
        current_tick = world_state.get('tick', 0)
        
        # Only reflect every 50 ticks
        if current_tick - self.last_reflection_tick < Config.REFLECTION_INTERVAL:
            self.state = ModuleState.IDLE
            return {"action": "waiting"}
        
        self.last_reflection_tick = current_tick
        
        # Retrieve top 20 important memories from past 50 ticks
        memory_retrieval = self.agent_state.system_handles.get('memory_retrieval')
        if not memory_retrieval:
            return {"action": "no_memory_system"}
        
        recent_memories = memory_retrieval.retrieve(
            query="important events and patterns",
            current_tick=current_tick,
            k=Config.REFLECTION_MEMORY_COUNT
        )
        
        # Group by theme
        themes = self._group_by_theme(recent_memories)
        
        # Single LLM call for all insights
        reflection_prompt = self._build_reflection_prompt(themes, current_tick, world_state)
        
        insights = await self.call_llm(
            reflection_prompt,
            "You are reflecting on recent experiences to extract strategic insights."
        )
        
        # Store insights as high-importance memories
        memory_retrieval.add_memory(
            content=f"INSIGHT: {insights}",
            importance=0.95,
            memory_type="reflection",
            tick=current_tick
        )
        
        # Update behavioral parameters based on insights
        self._update_behavior(insights)
        
        self.agent_state.reflections.append(insights)
        
        self.state = ModuleState.COMPLETED
        return {"insights": insights, "memories_reflected": len(recent_memories)}
    
    def _group_by_theme(self, memories: List[Dict]) -> Dict[str, List[str]]:
        """Group memories by type/theme"""
        themes = {}
        for mem in memories:
            theme = mem.get('type', 'general')
            if theme not in themes:
                themes[theme] = []
            themes[theme].append(mem['content'])
        return themes
    
    def _build_reflection_prompt(self, themes: Dict, tick: int, world_state: Dict) -> str:
        """Build concise reflection prompt"""
        prompt_parts = [f"After {tick} ticks, reflecting on recent experiences:"]
        
        for theme, memories in themes.items():
            prompt_parts.append(f"\n{theme.upper()} experiences:")
            for mem in memories[:5]:  # Max 5 per theme
                prompt_parts.append(f"- {mem}")
        
        time_left = world_state.get('ticks_remaining', 100)
        prompt_parts.append(f"\nTime remaining: {time_left} ticks")
        prompt_parts.append("\nProvide 2-3 strategic insights that should guide future decisions.")
        
        return "\n".join(prompt_parts)
    
    def _update_behavior(self, insights: str):
        """Update behavioral parameters based on insights"""
        # Simple rule-based behavior updates
        insights_lower = insights.lower()
        
        if "aggressive" in insights_lower:
            self.agent_state.aggression_level = min(1.0, self.agent_state.aggression_level + 0.1)
        elif "peaceful" in insights_lower:
            self.agent_state.aggression_level = max(0.0, self.agent_state.aggression_level - 0.1)
        
        if "explore" in insights_lower:
            # Add exploration trait if not present
            if "explorer" not in self.agent_state.traits:
                self.agent_state.traits.append("explorer")
        
        if "trade" in insights_lower:
            # Add trader trait if not present
            if "trader" not in self.agent_state.traits:
                self.agent_state.traits.append("trader")


class CommunicationModule(PIANOModule):
    """
    Handles enhanced communication with other agents.
    Processes incoming messages, updates reputation, generates contextual responses.
    """
    
    def __init__(self, agent_state: AgentState):
        super().__init__("Communication", agent_state)
        self.run_interval = 0.5  # Fast module - can communicate frequently
        self.pending_responses = []
        self.max_conversation_history = 6
        self.intent_priority = {
            "strategic_alert": 4,
            "declare_war": 4,
            "declare_enemy": 3,
            "request_protection": 3,
            "request_help": 3,
            "form_alliance": 3,
            "negotiate_trade": 2,
            "request_resource": 2,
            "offer_trade": 2,
            "greeting": 1,
            "joke": 1,
        }
    
    async def run(self, world_state: Dict[str, Any]) -> Dict[str, Any]:
        """Process messages and generate appropriate responses"""
        self.state = ModuleState.RUNNING
        
        processed_count = 0
        
        # Process recent incoming messages
        for msg in self.agent_state.incoming_messages[-5:]:
            # Skip if already processed
            if hasattr(msg, '_processed'):
                continue
            
            # Mark as processed
            msg._processed = True
            processed_count += 1
            
            # Update working memory
            memory_entry = f"Received {msg.message_type} from {msg.sender_id}: {msg.content}"
            self.agent_state.working_memory.append(memory_entry)
            self._update_conversation_state(msg)
            self._update_trust_metadata(msg)
            
            await self._process_message(msg, world_state)
        
        self.state = ModuleState.COMPLETED
        return {"processed_messages": processed_count}
    
    async def _process_message(self, msg: Message, world_state: Dict[str, Any]):
        """Route message based on intent and type"""
        intent = msg.intent
        
        if intent in {
            MessageIntent.REQUEST_RESOURCE,
            MessageIntent.REQUEST_HELP,
            MessageIntent.REQUEST_MEETING,
            MessageIntent.REQUEST_PROTECTION
        }:
            await self._handle_request(msg, world_state)
            return
        
        if intent in {
            MessageIntent.OFFER_RESOURCE,
            MessageIntent.OFFER_HELP,
            MessageIntent.ACCEPT_REQUEST,
            MessageIntent.REJECT_REQUEST,
            MessageIntent.OFFER_TRADE,
            MessageIntent.NEGOTIATE_TRADE,
            MessageIntent.NEGOTIATE_BOUNTY
        }:
            await self._handle_transactional_message(msg, world_state)
            return
        
        if intent in {
            MessageIntent.GREETING,
            MessageIntent.APOLOGY,
            MessageIntent.COMPLAINT,
            MessageIntent.JOKE,
            MessageIntent.PROPOSE_MARRIAGE,
            MessageIntent.ACCEPT_MARRIAGE
        }:
            self._handle_social_message(msg)
            return
        
        if intent in {
            MessageIntent.THREAT,
            MessageIntent.INSULT,
            MessageIntent.SPREAD_PROPAGANDA,
            MessageIntent.SPREAD_RUMOR,
            MessageIntent.LIE,
            MessageIntent.ACCUSE
        }:
            self._handle_hostile_message(msg)
            return
        
        if intent in {
            MessageIntent.FORM_ALLIANCE,
            MessageIntent.INVITE_MEETING,
            MessageIntent.DECLINE_MEETING,
            MessageIntent.HOST_MEETING,
            MessageIntent.ATTEND_MEETING,
            MessageIntent.SEND_REPRESENTATIVE,
            MessageIntent.DECLARE_WAR,
            MessageIntent.DECLARE_INDEPENDENCE,
            MessageIntent.DECLARE_ENEMY,
            MessageIntent.MAKE_ANNOUNCEMENT,
            MessageIntent.REQUEST_EXTRADITION,
            MessageIntent.REJECT_EXTRADITION,
            MessageIntent.SHARE_SECRET,
            MessageIntent.EXPOSE_SECRET,
            MessageIntent.DIPLOMATIC_PROPOSAL,
            MessageIntent.STRATEGIC_ALERT
        }:
            await self._handle_diplomatic_message(msg, world_state)
            return
        
        # Fallback to message_type if intent is general/unknown
        if msg.message_type == "request":
            await self._handle_request(msg, world_state)
        elif msg.message_type == "social":
            self._handle_social_message(msg)
        elif msg.message_type == "hostile":
            self._handle_hostile_message(msg)
        elif msg.message_type == "diplomatic":
            await self._handle_diplomatic_message(msg, world_state)
    
    async def _handle_request(self, msg: Message, world_state: Dict[str, Any]):
        """Handle request messages (food, help, protection, etc.)"""
        metadata = msg.message_metadata
        request_type = metadata.get("request_type", "unknown")
        
        # Simple decision logic based on personality and trust
        should_accept = False
        
        # Trusting agents more likely to accept
        if "trusting" in self.agent_state.personality_flags:
            should_accept = True
        # Generous agents help others
        elif "Generous" in self.agent_state.traits:
            should_accept = True
        # Check relationships
        elif self.agent_state.relationships.get(msg.sender_id, 0.0) > 0.3:
            should_accept = True
        
        # Isolationist agents rarely help
        if self.agent_state.social_stance == "isolationist":
            should_accept = False
        
        # Store decision for action module to execute
        if should_accept:
            self.agent_state.working_memory.append(f"Decided to accept request from {msg.sender_id}")
        else:
            self.agent_state.working_memory.append(f"Decided to reject request from {msg.sender_id}")
        
        interaction = self._map_intent_to_interaction(msg.intent, accepted=should_accept)
        if interaction:
            self._record_interaction(msg.sender_id, interaction, metadata)
    
    async def _handle_transactional_message(self, msg: Message, world_state: Dict[str, Any]):
        """Handle trade and aid offers"""
        metadata = msg.message_metadata
        sender_id = msg.sender_id
        
        # Evaluate trade fairness heuristically
        offered = metadata.get("offer", {})
        requested = metadata.get("request", {})
        
        fairness_score = self._estimate_trade_fairness(offered, requested)
        
        if fairness_score < 0.3 and "economist" not in self.agent_state.skill_interests:
            self.agent_state.working_memory.append(f"Trade from {sender_id} seems unfair ({fairness_score:.2f})")
            accept = False
        else:
            trust = self.agent_state.relationships.get(sender_id, 0.0)
            accept = trust > -0.2 or fairness_score > 0.6
        
        if accept:
            self.agent_state.trade_intentions.append({
                "partner": sender_id,
                "offer": offered,
                "request": requested,
                "intent": msg.intent.value,
                "timestamp": time.time()
            })
            if len(self.agent_state.trade_intentions) > 5:
                self.agent_state.trade_intentions = self.agent_state.trade_intentions[-5:]
            self.agent_state.working_memory.append(f"Queued trade negotiation with {sender_id}")
        else:
            self.agent_state.working_memory.append(f"Declined trade with {sender_id}")
        
        interaction = self._map_intent_to_interaction(msg.intent, accepted=accept)
        if interaction:
            self._record_interaction(sender_id, interaction, metadata)
    
    def _handle_social_message(self, msg: Message):
        """Handle social messages (greetings, jokes, apologies, etc.)"""
        # Social messages generally improve relationships
        current_sentiment = self.agent_state.relationships.get(msg.sender_id, 0.0)
        
        # Positive social interaction
        if msg.message_metadata.get("is_positive", True):
            self.agent_state.relationships[msg.sender_id] = min(1.0, current_sentiment + 0.05)
        
        # Add to short-term memory
        self.agent_state.short_term_memory.append(f"{msg.sender_id}: {msg.content}")
    
    def _handle_hostile_message(self, msg: Message):
        """Handle hostile messages (threats, insults)"""
        # Hostile messages damage relationships
        current_sentiment = self.agent_state.relationships.get(msg.sender_id, 0.0)
        self.agent_state.relationships[msg.sender_id] = max(-1.0, current_sentiment - 0.15)
        
        # Add to memory as important
        self.agent_state.working_memory.append(f"WARNING: {msg.sender_id} sent hostile message: {msg.content}")
        
        # Aggressive agents may retaliate
        if self.agent_state.social_stance == "aggressive":
            self.agent_state.working_memory.append(f"Consider retaliating against {msg.sender_id}")
    
    async def _handle_diplomatic_message(self, msg: Message, world_state: Dict[str, Any]):
        """Handle diplomatic messages (alliances, treaties, negotiations)"""
        # High-level diplomatic handling
        metadata = msg.message_metadata
        diplomatic_type = metadata.get("diplomatic_type", "unknown")
        
        # Store diplomatic opportunity
        self.agent_state.working_memory.append(f"Diplomatic opportunity from {msg.sender_id}: {diplomatic_type}")
        self.agent_state.diplomatic_agenda.append(f"{msg.sender_id}:{diplomatic_type}")
        
        interaction = self._map_intent_to_interaction(msg.intent, accepted=True)
        if interaction:
            self._record_interaction(msg.sender_id, interaction, metadata)

    def _update_conversation_state(self, msg: Message):
        """Maintain light-weight conversation tracking"""
        convo = self.agent_state.active_conversations.setdefault(msg.sender_id, {
            "history": deque(maxlen=self.max_conversation_history),
            "last_intent": None,
            "priority": 0,
        })
        convo["history"].append({
            "content": msg.content,
            "intent": msg.intent.value,
            "timestamp": msg.timestamp,
            "urgency": msg.urgency.value,
        })
        convo["last_intent"] = msg.intent.value
        convo["priority"] = max(convo["priority"], self.intent_priority.get(msg.intent.value, 0))
        convo["last_updated"] = time.time()

    def _map_intent_to_interaction(self, intent: MessageIntent, accepted: bool = True) -> Optional[InteractionType]:
        """Convert message intent to reputation interaction type"""
        mapping = {
            # Basic Actions - Requesting
            MessageIntent.REQUEST_RESOURCE: InteractionType.REQUESTED_RESOURCE,
            MessageIntent.REQUEST_HELP: InteractionType.REQUESTED_HELP,
            MessageIntent.REQUEST_MEETING: InteractionType.REQUESTED_MEETING,
            MessageIntent.REQUEST_PROTECTION: InteractionType.REQUESTED_PROTECTION,
            
            # Basic Actions - Responding
            MessageIntent.GIVE_FOOD: InteractionType.GAVE_FOOD,
            MessageIntent.GIVE_RESOURCES: InteractionType.GAVE_RESOURCES,
            MessageIntent.OFFER_RESOURCE: InteractionType.GAVE_RESOURCES if accepted else InteractionType.REJECTED_REQUEST,
            MessageIntent.OFFER_HELP: InteractionType.GAVE_HELP if accepted else InteractionType.REJECTED_REQUEST,
            MessageIntent.ACCEPT_REQUEST: InteractionType.ACCEPTED_REQUEST,
            MessageIntent.REJECT_REQUEST: InteractionType.REJECTED_REQUEST,
            
            # Social Actions
            MessageIntent.GREETING: InteractionType.GREETED,
            MessageIntent.APOLOGY: InteractionType.APOLOGIZED,
            MessageIntent.COMPLAINT: InteractionType.COMPLAINED,
            MessageIntent.JOKE: InteractionType.JOKED,
            MessageIntent.PROPOSE_MARRIAGE: InteractionType.PROPOSED_MARRIAGE,
            MessageIntent.ACCEPT_MARRIAGE: InteractionType.ACCEPTED_MARRIAGE,
            
            # Hostile Actions
            MessageIntent.THREAT: InteractionType.THREAT_MADE,
            MessageIntent.INSULT: InteractionType.INSULT_GIVEN,
            MessageIntent.YELL_AT: InteractionType.YELLED_AT,
            
            # Political & Strategic Actions - Diplomacy
            MessageIntent.FORM_ALLIANCE: InteractionType.FORMED_ALLIANCE if accepted else InteractionType.REJECTED_ALLIANCE,
            MessageIntent.INVITE_MEETING: InteractionType.INVITED_MEETING,
            MessageIntent.DECLINE_MEETING: InteractionType.DECLINED_MEETING,
            MessageIntent.HOST_MEETING: InteractionType.HOSTED_MEETING,
            MessageIntent.ATTEND_MEETING: InteractionType.ATTENDED_MEETING,
            MessageIntent.SEND_REPRESENTATIVE: InteractionType.SENT_REPRESENTATIVE,
            MessageIntent.GIVE_SPEECH: InteractionType.GAVE_SPEECH,
            
            # Political & Strategic Actions - Subterfuge
            MessageIntent.SHARE_SECRET: InteractionType.SHARED_SECRET,
            MessageIntent.SPREAD_RUMOR: InteractionType.SPREAD_RUMOR,
            MessageIntent.SPREAD_PROPAGANDA: InteractionType.SPREAD_PROPAGANDA,
            MessageIntent.LIE: InteractionType.LIED_TO,
            MessageIntent.EXPOSE_SECRET: InteractionType.EXPOSED_SECRET,
            MessageIntent.ACCUSE: InteractionType.ACCUSED,
            
            # Political & Strategic Actions - Declarations
            MessageIntent.MAKE_ANNOUNCEMENT: InteractionType.MADE_ANNOUNCEMENT,
            MessageIntent.DECLARE_WAR: InteractionType.DECLARED_WAR,
            MessageIntent.DECLARE_INDEPENDENCE: InteractionType.DECLARED_INDEPENDENCE,
            MessageIntent.DECLARE_ENEMY: InteractionType.DECLARED_ENEMY,
            
            # Political & Strategic Actions - Negotiation
            MessageIntent.NEGOTIATE_TRADE: InteractionType.NEGOTIATED_TRADE,
            MessageIntent.NEGOTIATE_BOUNTY: InteractionType.NEGOTIATED_BOUNTY,
            MessageIntent.REQUEST_EXTRADITION: InteractionType.REQUESTED_EXTRADITION,
            MessageIntent.REJECT_EXTRADITION: InteractionType.REJECTED_EXTRADITION,
            MessageIntent.OFFER_TRADE: InteractionType.OFFERED_TRADE,
            MessageIntent.OFFER_PRISONER_TRADE: InteractionType.OFFERED_PRISONER_TRADE,
            
            # Legacy
            MessageIntent.STRATEGIC_ALERT: InteractionType.SHARED_SECRET,
            MessageIntent.DIPLOMATIC_PROPOSAL: InteractionType.FORMED_ALLIANCE if accepted else InteractionType.REJECTED_ALLIANCE,
        }
        return mapping.get(intent)

    def _record_interaction(self, other_agent: str, interaction_type: InteractionType, details: Dict[str, Any]):
        """Record interaction in reputation system"""
        # Use the trust system if available
        if hasattr(self.agent_state, 'trust_system'):
            trust = self.agent_state.trust_system.record_interaction(self.agent_state.agent_id, other_agent, interaction_type, details)
            self.agent_state.relationships[other_agent] = trust
            self._update_trust_band(other_agent, trust)
        else:
            # Fallback: use system handles
            tracker = self.agent_state.system_handles.get("reputation")
            if tracker:
                trust = tracker.record_interaction(other_agent, self.agent_state.agent_id, interaction_type, details)
                self.agent_state.relationships[other_agent] = trust
                self._update_trust_band(other_agent, trust)
            else:
                # Fallback: approximate trust changes using heuristics
                delta = details.get("trust_delta", 0.0)
                self.agent_state.relationships[other_agent] = max(-1.0, min(1.0, self.agent_state.relationships.get(other_agent, 0.0) + delta))
                self._update_trust_band(other_agent, self.agent_state.relationships.get(other_agent, 0.0))
        self.agent_state.last_trust_update[other_agent] = time.time()

    def _update_trust_metadata(self, msg: Message):
        """Store trust bands for known agents"""
        trust = self.agent_state.relationships.get(msg.sender_id, 0.0)
        if msg.trust_hint:
            trust = max(-1.0, min(1.0, trust + msg.trust_hint))
            self.agent_state.relationships[msg.sender_id] = trust
        self._update_trust_band(msg.sender_id, trust)

    def _update_trust_band(self, agent_id: str, trust_value: float):
        """Translate trust score into qualitative band"""
        if trust_value <= -0.75:
            band = "nemesis"
        elif trust_value <= -0.4:
            band = "enemy"
        elif trust_value <= -0.1:
            band = "wary"
        elif trust_value < 0.3:
            band = "neutral"
        elif trust_value < 0.6:
            band = "ally"
        else:
            band = "trusted"
        
        self.agent_state.trust_bands[agent_id] = band

    def _estimate_trade_fairness(self, offered: Dict[str, Any], requested: Dict[str, Any]) -> float:
        """Simple heuristic to evaluate trade fairness"""
        if not offered and not requested:
            return 0.5
        offer_value = sum(offered.values()) if offered else 0
        request_value = sum(requested.values()) if requested else 0
        if request_value == 0:
            return 1.0
        ratio = offer_value / max(1, request_value)
        fairness = max(0.0, min(1.0, ratio))
        return fairness


class PIANOAgent:
    """
    Complete PIANO agent with concurrent modules and hybrid AI.
    Implements the architecture from Project Sid paper with optimizations:
    - Temporal abstraction (different module frequencies)
    - Utility AI for tactical decisions
    - LLM for strategic decisions
    """
    
    def __init__(self, agent_id: str, position: Tuple[int, int]):
        self.agent_id = agent_id
        self.state = AgentState(agent_id=agent_id, position=position)
        
        # Initialize memory retrieval system
        self.memory_retrieval = MemoryRetrieval()
        self.state.system_handles['memory_retrieval'] = self.memory_retrieval
        
        # Initialize utility AI
        self.utility_ai = UtilityAI(self.state)
        
        # Initialize all modules (with updated intervals)
        self.modules = {
            "perception": PerceptionModule(self.state),
            "memory": MemoryModule(self.state),
            "social_awareness": SocialAwarenessModule(self.state),
            "goal_generation": GoalGenerationModule(self.state),
            "planning": PlanningModule(self.state),
            "strategic_planning": StrategicPlanningModule(self.state),
            "action_awareness": ActionAwarenessModule(self.state),
            "reflection": ReflectionModule(self.state),  # Runs every 50 ticks
            "cognitive_controller": CognitiveController(self.state),
            "talking": TalkingModule(self.state),
            "communication": CommunicationModule(self.state)
        }
        
        # Module scheduler for temporal abstraction
        from ..ai.module_scheduler import ModuleScheduler
        self.scheduler = ModuleScheduler()
        
        # Strategic event detector
        from ..ai.strategic_events import StrategyEventDetector
        self.event_detector = StrategyEventDetector()
        
        # Trust system
        self.trust_system = SimpleTrustSystem()
        
        # Business system
        self.business_system = BusinessSystem()
        
        # Cached strategic plan (actions for next N ticks)
        self.strategic_plan = []
        self.plan_tick_offset = 0
        
        self.last_update = time.time()
        
        print(f"[PIANO] Initialized agent {agent_id} with {len(self.modules)} modules (Local LLM: {Config.USE_LOCAL_LLM})")
    
    async def update(self, world_state: Dict[str, Any], nearby_agents: List[Any] = None) -> Dict[str, Any]:
        """
        Update agent with hybrid architecture:
        - Fast modules run every tick (no LLM)
        - Strategic modules run occasionally (with LLM)
        - Utility AI for tactical decisions
        """
        self.scheduler.tick()
        
        # Determine which modules should run this tick
        fast_modules = self.scheduler.get_fast_modules_to_run()
        llm_modules = self.scheduler.get_llm_modules_to_run()
        
        # Run fast modules concurrently (perception, memory, etc.)
        fast_tasks = []
        fast_module_names = []
        
        for module_name in fast_modules:
            if module_name in self.modules:
                fast_tasks.append(self.modules[module_name].run(world_state))
                fast_module_names.append(module_name)
                self.scheduler.mark_run(module_name)
        
        if fast_tasks:
            fast_results = await asyncio.gather(*fast_tasks, return_exceptions=True)
            for name, result in zip(fast_module_names, fast_results):
                if isinstance(result, Exception):
                    print(f"[PIANO] Module {name} error: {result}")
                else:
                    self.state.module_outputs[name] = result
        
        # Check if we need strategic replanning (LLM modules)
        is_strategic_tick = self.scheduler.is_strategic_tick()
        
        # Run LLM modules if it's a strategic tick
        if is_strategic_tick and llm_modules:
            llm_tasks = []
            llm_module_names = []
            
            for module_name in llm_modules:
                if module_name in self.modules:
                    llm_tasks.append(self.modules[module_name].run(world_state))
                    llm_module_names.append(module_name)
                    self.scheduler.mark_run(module_name)
            
            if llm_tasks:
                llm_results = await asyncio.gather(*llm_tasks, return_exceptions=True)
                for name, result in zip(llm_module_names, llm_results):
                    if isinstance(result, Exception):
                        print(f"[PIANO] Module {name} error: {result}")
                    else:
                        self.state.module_outputs[name] = result
        
        # Get tactical action using utility AI (fast, no LLM)
        if nearby_agents is None:
            nearby_agents = []
        
        action, confidence, utilities = self.utility_ai.get_best_action(world_state)
        params = {}  # Utility AI doesn't return params, just action
        
        # DEBUG: Print agent thinking
        print(f"\n[DEBUG] {self.state.agent_id} at {self.state.position}")
        print(f"  Utilities: {utilities}")
        print(f"  Best action: {action} (confidence: {confidence:.2f})")
        print(f"  Nearby resources: {world_state.get('nearby_resources', {})}")
        
        return {"action": action, "params": params}
    
    def get_action(self) -> Tuple[str, Dict[str, Any]]:
        """Get the decided action from cognitive controller"""
        decision = self.state.module_outputs.get("cognitive_decision", {})
        return decision.get("action", "idle"), decision.get("params", {})
    
    def perceive(self, observations: List[str], nearby_agents: List[str], 
                 nearby_resources: Dict[str, int]):
        """Update perceptual information"""
        self.state.observations = observations
        self.state.nearby_agents = nearby_agents
        self.state.nearby_resources = nearby_resources
    
    def receive_message(self, message: Message):
        """Receive a message from another agent"""
        self.state.incoming_messages.append(message)
        
        # Add to short-term memory
        memory_entry = f"{message.sender_id} said: {message.content}"
        self.state.short_term_memory.append(memory_entry)
    
    def get_outgoing_messages(self) -> List[Message]:
        """Get messages to send and clear the queue"""
        messages = self.state.outgoing_messages.copy()
        self.state.outgoing_messages.clear()
        return messages
    
    def update_action_result(self, action: str, result: Dict[str, Any]):
        """Record the result of an action"""
        self.state.last_action = action
        self.state.last_action_result = result
