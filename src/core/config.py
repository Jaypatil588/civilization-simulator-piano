class Config:
    # LLM Settings
    USE_LOCAL_LLM = True
    LOCAL_LLM_MODEL = "llama3.2:3b"
    LOCAL_LLM_URL = "http://localhost:11434"
    
    # Utility AI Settings
    UTILITY_AI_THRESHOLD = 0.3
    LLM_DECISION_INTERVAL = 20  # Call LLM every N ticks
    
    # Memory Settings
    MEMORY_RETRIEVAL_K = 10
    MEMORY_DIMENSION = 384
    
    # Reflection Settings
    REFLECTION_INTERVAL = 50  # Ticks between reflections
    REFLECTION_MEMORY_COUNT = 20
    
    # Performance Settings
    MAX_LLM_TOKENS = 150
    LLM_TEMPERATURE = 0.5
    LLM_TIMEOUT = 8.0
    
    # Agent Behavior Settings
    EXPLORATION_BONUS_MULTIPLIER = 1.5
    SOCIAL_INTERACTION_BONUS = 0.6
    DANGER_PENALTY = 0.3
