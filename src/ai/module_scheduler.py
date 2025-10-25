"""
Module Scheduler for PIANO temporal abstraction.
Different modules run at different frequencies for optimal performance.
"""

from typing import Dict, List, Any, Set
from dataclasses import dataclass, field


@dataclass
class ModuleSchedule:
    """Schedule configuration for a PIANO module"""
    module_name: str
    frequency: int  # Run every N ticks (1 = every tick)
    last_run: int = 0
    enabled: bool = True
    uses_llm: bool = False  # Whether this module makes LLM calls
    

class ModuleScheduler:
    """
    Manages when each PIANO module should run based on temporal abstraction.
    Optimizes performance by running expensive modules less frequently.
    """
    
    def __init__(self):
        self.current_tick = 0
        self.schedules: Dict[str, ModuleSchedule] = {}
        self._initialize_schedules()
    
    def _initialize_schedules(self):
        """
        Initialize module schedules based on PIANO paper recommendations.
        Fast modules run every tick, strategic modules run occasionally.
        """
        # Core perception and execution - every tick (no LLM)
        self.schedules["action_awareness"] = ModuleSchedule(
            "action_awareness", frequency=1, uses_llm=False
        )
        self.schedules["perception"] = ModuleSchedule(
            "perception", frequency=1, uses_llm=False
        )
        
        # Memory - every 5 ticks (no LLM, just storage)
        self.schedules["memory"] = ModuleSchedule(
            "memory", frequency=5, uses_llm=False
        )
        
        # Tactical planning - every 10 ticks (utility AI, no LLM)
        self.schedules["planning"] = ModuleSchedule(
            "planning", frequency=10, uses_llm=False
        )
        self.schedules["social_awareness"] = ModuleSchedule(
            "social_awareness", frequency=10, uses_llm=False
        )
        
        # Strategic decisions - every 50 ticks (uses LLM)
        self.schedules["goal_generation"] = ModuleSchedule(
            "goal_generation", frequency=50, uses_llm=True
        )
        self.schedules["cognitive_controller"] = ModuleSchedule(
            "cognitive_controller", frequency=50, uses_llm=True
        )
        
        # Learning and adaptation - every 100 ticks (uses LLM)
        self.schedules["reflection"] = ModuleSchedule(
            "reflection", frequency=100, uses_llm=True
        )
        
        # On-demand modules (triggered by events, not scheduled)
        self.schedules["talking"] = ModuleSchedule(
            "talking", frequency=0, enabled=False, uses_llm=True
        )
    
    def tick(self):
        """Advance the scheduler by one tick"""
        self.current_tick += 1
    
    def should_run(self, module_name: str) -> bool:
        """Check if a module should run this tick"""
        if module_name not in self.schedules:
            return False
        
        schedule = self.schedules[module_name]
        
        if not schedule.enabled:
            return False
        
        # Frequency of 0 means on-demand only
        if schedule.frequency == 0:
            return False
        
        # Check if enough ticks have passed
        ticks_since_last = self.current_tick - schedule.last_run
        return ticks_since_last >= schedule.frequency
    
    def mark_run(self, module_name: str):
        """Mark that a module has run this tick"""
        if module_name in self.schedules:
            self.schedules[module_name].last_run = self.current_tick
    
    def get_modules_to_run(self) -> List[str]:
        """Get list of all modules that should run this tick"""
        modules = []
        for module_name, schedule in self.schedules.items():
            if self.should_run(module_name):
                modules.append(module_name)
        return modules
    
    def get_llm_modules_to_run(self) -> List[str]:
        """Get only LLM-using modules that should run this tick"""
        modules = []
        for module_name, schedule in self.schedules.items():
            if schedule.uses_llm and self.should_run(module_name):
                modules.append(module_name)
        return modules
    
    def get_fast_modules_to_run(self) -> List[str]:
        """Get only non-LLM modules that should run this tick"""
        modules = []
        for module_name, schedule in self.schedules.items():
            if not schedule.uses_llm and self.should_run(module_name):
                modules.append(module_name)
        return modules
    
    def trigger_module(self, module_name: str):
        """Manually trigger an on-demand module"""
        if module_name in self.schedules:
            schedule = self.schedules[module_name]
            schedule.enabled = True
            schedule.last_run = 0  # Force it to run next time
    
    def force_replan(self):
        """Force strategic replanning (goal + cognitive controller)"""
        self.schedules["goal_generation"].last_run = 0
        self.schedules["cognitive_controller"].last_run = 0
    
    def get_next_strategic_tick(self) -> int:
        """Get the tick number when next strategic planning will occur"""
        strategic_modules = ["goal_generation", "cognitive_controller"]
        next_ticks = []
        
        for module_name in strategic_modules:
            if module_name in self.schedules:
                schedule = self.schedules[module_name]
                next_tick = schedule.last_run + schedule.frequency
                next_ticks.append(next_tick)
        
        return min(next_ticks) if next_ticks else self.current_tick + 50
    
    def is_strategic_tick(self) -> bool:
        """Check if this is a strategic planning tick (LLM will be called)"""
        llm_modules = self.get_llm_modules_to_run()
        return len(llm_modules) > 0
    
    def get_schedule_summary(self) -> Dict[str, Any]:
        """Get human-readable summary of module schedules"""
        summary = {
            "current_tick": self.current_tick,
            "modules": {}
        }
        
        for module_name, schedule in self.schedules.items():
            ticks_until_run = schedule.frequency - (self.current_tick - schedule.last_run)
            if ticks_until_run < 0:
                ticks_until_run = 0
            
            summary["modules"][module_name] = {
                "frequency": f"Every {schedule.frequency} ticks",
                "last_run": schedule.last_run,
                "next_run_in": ticks_until_run,
                "uses_llm": schedule.uses_llm,
                "enabled": schedule.enabled
            }
        
        return summary


class AgentScheduler:
    """
    Manages schedulers for multiple agents.
    Each agent has its own independent schedule.
    """
    
    def __init__(self):
        self.agent_schedulers: Dict[str, ModuleScheduler] = {}
    
    def add_agent(self, agent_id: str):
        """Add a new agent to the scheduler"""
        self.agent_schedulers[agent_id] = ModuleScheduler()
    
    def remove_agent(self, agent_id: str):
        """Remove an agent from the scheduler"""
        if agent_id in self.agent_schedulers:
            del self.agent_schedulers[agent_id]
    
    def get_scheduler(self, agent_id: str) -> ModuleScheduler:
        """Get the scheduler for a specific agent"""
        if agent_id not in self.agent_schedulers:
            self.add_agent(agent_id)
        return self.agent_schedulers[agent_id]
    
    def tick_all(self):
        """Advance all agent schedulers by one tick"""
        for scheduler in self.agent_schedulers.values():
            scheduler.tick()
    
    def get_agents_needing_strategy(self) -> List[str]:
        """Get list of agent IDs that need strategic planning this tick"""
        agents = []
        for agent_id, scheduler in self.agent_schedulers.items():
            if scheduler.is_strategic_tick():
                agents.append(agent_id)
        return agents
    
    def force_replan_all(self):
        """Force all agents to replan strategy"""
        for scheduler in self.agent_schedulers.values():
            scheduler.force_replan()
    
    def force_replan_agent(self, agent_id: str):
        """Force a specific agent to replan strategy"""
        if agent_id in self.agent_schedulers:
            self.agent_schedulers[agent_id].force_replan()

