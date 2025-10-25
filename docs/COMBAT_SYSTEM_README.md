# Combat & Faction System Implementation

**Status:** In Progress  
**Date:** October 22, 2024

---

## ✅ Completed Components

### 1. Combat System (`combat_system.py`)

#### Attack Damage Calculation
- **Base Damage:** 1.0
- **Tool Multipliers:**
  - Wood: 1.0x
  - Stone: 1.5x
  - Iron: 2.0x
  - Diamond: 3.0x

#### Shelter Protection
- **Minimum Size:** 4x4 (16 cells)
- **Material Multipliers:**
  - Wood: 1.0x
  - Stone: 2.0x
- **Protection Formula:** `area × material_multiplier`

#### Combat Resolution
- Turn-based calculation (max 10 rounds)
- Attacker deals full damage
- Defender counter-attacks at 50% damage
- Shelter reduces incoming damage by 10% of protection value per round
- Winner takes loser's full inventory

#### Risk Assessment (`should_attack`)
Factors considered:
- Agent's aggression level (trait-based)
- Power ratio (attacker vs defender strength)
- Defender's resource wealth
- Combat odds calculation

Returns: `(bool: should_attack, str: reason)`

### 2. Faction System

#### Collaboration Logic (`should_collaborate`)
Factors:
- Both agents' aggression levels
- Distance between agents (max 10 cells)
- Combined resource pool
- Mutual benefit assessment

#### Faction Management
- **Create Faction:** Leader + first member
- **Add Members:** Recruit additional agents
- **Faction Actions:** Coordinate attacks, share resources
- **Disband:** Remove all members

### 3. Updated Agent State

#### New Fields in `AgentState`:
```python
# Shelter
shelter_area: int = 0  # Grid cells
shelter_material: str = "none"  # "wood" or "stone"
shelter_protection: float = 0.0  # Calculated value

# Combat
health: float = 100.0
attack_damage: float = 1.0

# Personality
traits: List[str] = []  # ["aggressive", "peaceful", "strategic", etc.]
aggression_level: float = 0.5  # 0.0-1.0

# Factions
faction: str = "None"
faction_members: List[str] = []
faction_leader: str = ""
```

---

## 🔧 Implementation Steps Remaining

### 1. Update `build_shelter` Action
```python
# New parameters:
- material: "wood" or "stone"
- area: minimum 16 (4x4)
- cost: varies by material and area

# Costs:
- Wood shelter: 2 wood per cell (16 cells = 32 wood minimum)
- Stone shelter: 1 stone per cell (16 cells = 16 stone minimum)
```

### 2. Implement `attack` Action
```python
def execute_attack(attacker, defender):
    1. Check adjacency (distance ≤ 1)
    2. Calculate combat outcome using CombatSystem
    3. Apply damage to both agents
    4. Transfer inventory if defender dies
    5. Log combat results
```

### 3. Implement `collaborate` Action
```python
def execute_collaboration(agent1, agent2):
    1. Check if collaboration beneficial
    2. Create or join faction
    3. Share faction leadership info
    4. Log faction creation
```

### 4. Implement `recruit` Action (Faction)
```python
def execute_recruit(recruiter, target):
    1. Check if recruiter is in faction
    2. Check if target is interested
    3. Add target to faction
    4. Update faction member lists
```

### 5. Update Visualization

#### Shelter Display
- **Wood shelters:** Dark brown squares (RGB: 101, 67, 33)
- **Stone shelters:** Grey squares (RGB: 128, 128, 128)
- Display shelter area on map
- Show shelter HP/protection value

#### Combat Indicators
- Show health bars above agents
- Combat animations (flash/shake)
- Damage numbers

#### Faction Display
- Color-code faction members
- Draw faction boundaries
- Show faction name in sidebar

---

## 📊 Game Balance

### Shelter Costs (Scaled for 1 resource/tick)
| Material | Size | Area | Cost | Ticks to Build |
|----------|------|------|------|----------------|
| Wood | 4x4 | 16 | 32 wood | 32 ticks |
| Wood | 5x5 | 25 | 50 wood | 50 ticks |
| Stone | 4x4 | 16 | 16 stone | 16 ticks |
| Stone | 5x5 | 25 | 25 stone | 25 ticks |

### Combat Power Levels
| Tech | Attack | vs Wood Shelter (16) | vs Stone Shelter (16) |
|------|--------|---------------------|---------------------|
| Wood | 1.0 | ~10 rounds | ~8 rounds |
| Stone | 1.5 | ~7 rounds | ~6 rounds |
| Iron | 2.0 | ~5 rounds | ~4 rounds |
| Diamond | 3.0 | ~3 rounds | ~2 rounds |

### Strategic Considerations
1. **Early Game:** Focus on gathering resources
2. **Mid Game:** Build shelter before upgrading tech
3. **Late Game:** Form factions or attack weak targets
4. **Aggress agents:** Attack when power ratio > 1.3
5. **Peaceful agents:** Form factions, build strong shelters

---

## 🎮 Batch Planner Updates Needed

Add to decision context:
```python
# Combat considerations
- Nearby agent power levels
- Own shelter protection value
- Attack risk/reward calculations
- Faction membership status

# Strategic options
- "attack [target]" - when advantageous
- "collaborate [target]" - form faction
- "recruit [target]" - expand faction
- "build_shelter [material] [size]" - fortify position
```

---

## 📝 Next Steps

1. ✅ Create `combat_system.py` with full combat logic
2. ✅ Update `AgentState` with combat/faction fields
3. ✅ Initialize agents with traits and aggression
4. ⏳ Update `build_shelter` action in simulation
5. ⏳ Implement `attack` action execution
6. ⏳ Implement `collaborate` and `recruit` actions
7. ⏳ Update batch planner with combat context
8. ⏳ Update visualization for shelters and combat
9. ⏳ Add health bars and combat effects
10. ⏳ Add faction color-coding

---

## 🎯 Goal

Create a realistic survival simulation where agents:
- **Make strategic decisions** based on personality traits
- **Build defenses** to protect resources
- **Form alliances** for mutual benefit
- **Wage wars** when risk/reward is favorable
- **Adapt strategies** based on success/failure

This transforms the simulation from passive resource gathering into **active strategic gameplay with emergent faction dynamics**.

