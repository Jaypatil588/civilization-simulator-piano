"""
Personality System for PIANO Agents
Defines personality profiles, behavior modifiers, and trait-based goals
"""

import random
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass


@dataclass
class PersonalityProfile:
    """Complete personality profile for an agent"""
    social_stance: str  # "peaceful", "aggressive", "isolationist", "neutral"
    personality_flags: List[str]  # ["ambitious", "paranoid", etc.]
    skill_interests: List[str]  # ["builder", "economist", etc.]
    
    # Behavioral multipliers
    diplomacy_multiplier: float = 1.0
    attack_multiplier: float = 1.0
    defense_multiplier: float = 1.0
    collaboration_multiplier: float = 1.0
    build_multiplier: float = 1.0
    trade_multiplier: float = 1.0


class PersonalitySystem:
    """
    Manages personality traits and their effects on agent behavior.
    Integrates with existing trait system.
    """
    
    # Social stance definitions with behavior modifiers
    SOCIAL_STANCES = {
        "peaceful": {
            "goals": ["Build peace treaty", "Host peace festival", "Form alliance", "Help others", 
                     "Achieve world peace", "Build community", "Avoid conflict", "Give aid to other islands",
                     "Propose peace bridges", "Try to de-escalate"],
            "diplomacy_mult": 1.5,
            "attack_mult": 0.3,
            "collaboration_mult": 1.4
        },
        "aggressive": {
            "goals": ["Conquer territory", "Eliminate rival", "Build army", "Dominate region",
                     "Gain power", "Destroy enemies", "Enforce order", "Use torture", 
                     "Massacre other groups", "Invade territory", "Fight in coliseum"],
            "attack_mult": 1.4,
            "diplomacy_mult": 0.7,
            "defense_mult": 1.2
        },
        "isolationist": {
            "goals": ["Build secret bunker", "Avoid all agents", "Self-sufficiency", "Hide resources",
                     "Be left alone", "Avoid outside world", "Box themselves into base", 
                     "Refuse to join alliances", "Be secretive"],
            "collaboration_mult": 0.5,
            "defense_mult": 1.3,
            "diplomacy_mult": 0.6
        },
        "neutral": {
            "goals": ["Survive", "Gather resources", "Explore territory", "Build shelter"],
            "diplomacy_mult": 1.0,
            "attack_mult": 1.0,
            "collaboration_mult": 1.0
        }
    }
    
    # Personality flag definitions
    PERSONALITY_FLAGS = {
        "ambitious": {
            "description": "Seeks power and leadership",
            "goals": ["Become faction leader", "Gain most resources", "Control territory",
                     "Gain power", "Become leader", "Execute grand plan"],
            "goal_generation_mult": 1.4,
            "collaboration_mult": 0.8  # Uses others
        },
        "manipulative": {
            "description": "Can lie and deceive",
            "can_lie": True,
            "diplomacy_mult": 1.2,
            "trade_mult": 1.1,
            "goals": ["Gain popularity through feigned generosity", "Frame others for crimes", 
                     "Secretly orchestrate assassinations", "Bribe judges"]
        },
        "paranoid": {
            "description": "Distrusts everyone",
            "goals": ["Build secret bunker", "Stockpile resources", "Avoid meetings",
                     "Stay safe", "Survive", "Trust no one", "Build secret bunkers", 
                     "Hire bodyguards", "Distrust outsiders and allies", "Refuse to enter buildings"],
            "defense_mult": 1.5,
            "collaboration_mult": 0.4,
            "meeting_acceptance": 0.4  # 40% chance to accept meetings
        },
        "trusting": {
            "description": "Believes in others",
            "collaboration_mult": 1.3,
            "request_acceptance": 1.3,  # 30% more likely to accept requests
            "lie_detection": 0.1,  # 10% chance to detect lies
            "goals": ["Make friends", "Believe in others", "Be easily framed or betrayed",
                     "Believe peace is easy", "Trust a 'friend' who is planning their downfall"]
        },
        "chaotic": {
            "description": "Random and unpredictable",
            "random_action_chance": 0.2,  # 20% chance of random action
            "goals": ["Cause chaos", "Disrupt order", "Be unpredictable", "Create chaos", 
                     "Follow whims", "Make jokes about killing rivals", "Listen to Napoleon on Spotify",
                     "Erupt with fury", "Hate meetings"]
        },
        "honorable": {
            "description": "Cannot lie, keeps promises",
            "can_lie": False,
            "trust_bonus": 0.2,  # Others trust them +20%
            "goals": ["Keep promises", "Defend allies", "Seek justice", "Uphold values", 
                     "Protect allies", "Get justice", "Punish those who break loyalty",
                     "Sacrifice oneself for a cause", "Fight to clear one's name"]
        },
        "ruthless": {
            "description": "Willing to do anything for power",
            "goals": ["Gain power", "Destroy enemies", "Enforce order", "Use torture"],
            "attack_mult": 1.3,
            "diplomacy_mult": 0.8
        },
        "optimistic": {
            "description": "Believes in positive outcomes",
            "goals": ["Achieve world peace", "Build community", "Avoid conflict"],
            "diplomacy_mult": 1.3,
            "collaboration_mult": 1.2
        },
        "pessimistic": {
            "description": "Expects negative outcomes",
            "goals": ["Be left alone", "Avoid outside world", "Expect betrayal"],
            "collaboration_mult": 0.7,
            "defense_mult": 1.2
        },
        "naive": {
            "description": "Gullible and trusting",
            "goals": ["Believe everyone", "Trust easily", "Be easily deceived"],
            "collaboration_mult": 1.4,
            "lie_detection": 0.05,  # 5% chance to detect lies
            "request_acceptance": 1.5
        },
        "unstable": {
            "description": "Emotionally volatile",
            "goals": ["Follow whims", "Be unpredictable", "Erupt with fury"],
            "random_action_chance": 0.3,  # 30% chance of random action
            "attack_mult": 1.1
        }
    }
    
    # Skill interest definitions
    SKILL_INTERESTS = {
        "builder": {
            "description": "Loves constructing structures",
            "goals": ["Build coliseum", "Construct castle", "Create monument",
                     "Create impressive structures", "Design and build coliseums", 
                     "Design and build castles", "Design and build cities"],
            "build_mult": 1.5,
            "can_build_special": True
        },
        "economist": {
            "description": "Business-minded trader",
            "goals": ["Get rich", "Start business", "Control market",
                     "Start businesses like bakery or restaurant", "Compete with other businesses"],
            "trade_mult": 1.3,
            "can_create_business": True,
            "trade_value_bonus": 0.3
        },
        "artist": {
            "description": "Creates art and performances",
            "goals": ["Form band", "Host concert", "Create art",
                     "Boost morale", "Gain fame", "Form a band", "Write songs", "Perform concerts"],
            "can_perform": True,
            "morale_boost": 0.2
        },
        "journalist": {
            "description": "Investigates and exposes secrets",
            "goals": ["Run news company", "Expose secrets", "Investigate rumors",
                     "Find the truth", "Expose secrets", "Sell papers", "Run a news company",
                     "Investigate rumors", "Expose leaders' secret deals"],
            "can_investigate": True,
            "lie_detection": 0.7,  # 70% chance to detect lies
            "rumor_spread_mult": 1.5
        }
    }
    
    @staticmethod
    def generate_random_personality() -> Tuple[str, List[str], List[str]]:
        """
        Generate a random personality profile.
        Returns: (social_stance, personality_flags, skill_interests)
        """
        # Choose social stance (weighted)
        stance_choices = ["neutral", "peaceful", "aggressive", "isolationist"]
        stance_weights = [40, 30, 20, 10]  # Neutral most common
        social_stance = random.choices(stance_choices, weights=stance_weights)[0]
        
        # Choose 1-2 personality flags
        available_flags = list(PersonalitySystem.PERSONALITY_FLAGS.keys())
        num_flags = random.randint(1, 2)
        personality_flags = random.sample(available_flags, min(num_flags, len(available_flags)))
        
        # Choose 1-2 skill interests
        available_skills = list(PersonalitySystem.SKILL_INTERESTS.keys())
        num_skills = random.randint(1, 2)
        skill_interests = random.sample(available_skills, min(num_skills, len(available_skills)))
        
        return social_stance, personality_flags, skill_interests
    
    @staticmethod
    def create_personality_profile(social_stance: str, personality_flags: List[str], 
                                  skill_interests: List[str]) -> PersonalityProfile:
        """Create a complete personality profile with all multipliers calculated"""
        profile = PersonalityProfile(
            social_stance=social_stance,
            personality_flags=personality_flags,
            skill_interests=skill_interests
        )
        
        # Apply social stance multipliers
        stance_data = PersonalitySystem.SOCIAL_STANCES.get(social_stance, {})
        profile.diplomacy_multiplier = stance_data.get("diplomacy_mult", 1.0)
        profile.attack_multiplier = stance_data.get("attack_mult", 1.0)
        profile.defense_multiplier = stance_data.get("defense_mult", 1.0)
        profile.collaboration_multiplier = stance_data.get("collaboration_mult", 1.0)
        
        # Apply personality flag multipliers
        for flag in personality_flags:
            flag_data = PersonalitySystem.PERSONALITY_FLAGS.get(flag, {})
            profile.diplomacy_multiplier *= flag_data.get("diplomacy_mult", 1.0)
            profile.collaboration_multiplier *= flag_data.get("collaboration_mult", 1.0)
            profile.defense_multiplier *= flag_data.get("defense_mult", 1.0)
        
        # Apply skill interest multipliers
        for skill in skill_interests:
            skill_data = PersonalitySystem.SKILL_INTERESTS.get(skill, {})
            profile.build_multiplier *= skill_data.get("build_mult", 1.0)
            profile.trade_multiplier *= skill_data.get("trade_mult", 1.0)
        
        return profile
    
    @staticmethod
    def get_personality_goals(social_stance: str, personality_flags: List[str], 
                            skill_interests: List[str]) -> List[str]:
        """Get appropriate goals based on personality"""
        goals = []
        
        # Add stance-based goals
        stance_data = PersonalitySystem.SOCIAL_STANCES.get(social_stance, {})
        goals.extend(stance_data.get("goals", []))
        
        # Add personality-based goals
        for flag in personality_flags:
            flag_data = PersonalitySystem.PERSONALITY_FLAGS.get(flag, {})
            goals.extend(flag_data.get("goals", []))
        
        # Add skill-based goals
        for skill in skill_interests:
            skill_data = PersonalitySystem.SKILL_INTERESTS.get(skill, {})
            goals.extend(skill_data.get("goals", []))
        
        return goals
    
    @staticmethod
    def can_perform_action(action: str, personality_flags: List[str], 
                          skill_interests: List[str]) -> bool:
        """Check if an agent can perform a special action based on personality/skills"""
        # Lying requires manipulative trait (or lack of honorable)
        if action == "lie":
            if "honorable" in personality_flags:
                return False
            if "manipulative" in personality_flags:
                return True
            return False  # Most agents can't lie
        
        # Investigation requires journalist skill
        if action == "investigate":
            return "journalist" in skill_interests
        
        # Business creation requires economist skill
        if action == "create_business":
            return "economist" in skill_interests
        
        # Performance requires artist skill
        if action == "perform":
            return "artist" in skill_interests
        
        # Special buildings require builder skill
        if action == "build_special":
            return "builder" in skill_interests
        
        return True  # Default allow
    
    @staticmethod
    def get_lie_detection_chance(personality_flags: List[str], 
                                 skill_interests: List[str]) -> float:
        """Calculate chance to detect lies (0.0 to 1.0)"""
        base_chance = 0.3  # 30% base
        
        # Journalist bonus
        if "journalist" in skill_interests:
            base_chance += 0.4
        
        # Paranoid bonus
        if "paranoid" in personality_flags:
            base_chance += 0.2
        
        # Trusting penalty
        if "trusting" in personality_flags:
            base_chance -= 0.2
        
        return max(0.0, min(1.0, base_chance))
    
    @staticmethod
    def get_action_multiplier(action_type: str, profile: PersonalityProfile) -> float:
        """Get multiplier for a specific action type based on personality"""
        multipliers = {
            "diplomacy": profile.diplomacy_multiplier,
            "attack": profile.attack_multiplier,
            "defense": profile.defense_multiplier,
            "collaborate": profile.collaboration_multiplier,
            "build": profile.build_multiplier,
            "trade": profile.trade_multiplier
        }
        return multipliers.get(action_type, 1.0)
    
    @staticmethod
    def should_accept_meeting(personality_flags: List[str]) -> bool:
        """Determine if agent accepts meeting invitation"""
        if "paranoid" in personality_flags:
            return random.random() > 0.6  # 40% acceptance rate
        if "isolationist" in personality_flags:
            return random.random() > 0.7  # 30% acceptance rate
        if "diplomatic" in personality_flags:
            return True  # Always accept
        return random.random() > 0.3  # 70% acceptance rate (default)
    
    @staticmethod
    def should_random_action(personality_flags: List[str]) -> bool:
        """Check if chaotic agent should take random action"""
        if "chaotic" in personality_flags:
            return random.random() < 0.2  # 20% chance
        return False

