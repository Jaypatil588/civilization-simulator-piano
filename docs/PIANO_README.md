# PIANO Simulation - Complete Implementation

**Full implementation of Project Sid's PIANO architecture for multi-agent civilization simulation**

---

## 🎯 What Was Built

### ✅ Complete PIANO Architecture
Implemented the full **Parallel Information Aggregation via Neural Orchestration** system from the paper:

1. **Concurrent Modules** - All modules run in parallel at different timescales:
   - Memory Module (Working Memory, Short-term, Long-term)
   - Social Awareness Module (Theory of Mind)
   - Goal Generation Module (Recursive goal planning)
   - Action Awareness Module (Ground truth checking)
   - Cognitive Controller (Bottleneck decision-maker)
   - Talking Module (Agent-to-agent messaging)

2. **Agent State** - Shared blackboard architecture where modules read/write
3. **Bottleneck Design** - Cognitive Controller synthesizes all module outputs
4. **Coherent Outputs** - All actions are conditioned on high-level decisions

### ✅ Procedural Fantasy Map (D&D Style)
Beautiful procedurally-generated maps with:
- **Biomes**: Ocean, Plains, Forest, Desert, Mountains, Swamp, Tundra, Hills
- **Elevation-based terrain** using Perlin-like noise
- **Rivers** flowing from high to low elevation
- **Paths** connecting resource-rich areas
- **Points of Interest**: Village sites, Trade hubs, Cave entrances
- **Resource Distribution**: Wood, Stone, Iron, Diamond, Food, Water
- **Danger Levels**: Risk/reward system for each cell

### ✅ Enhanced Real-Time GUI
- **Left Panel**: Full procedural fantasy map with:
  - Colored biomes (varying by elevation)
  - Rivers (blue overlays)
  - Paths (golden trails)
  - Points of Interest (markers)
  - Agent positions (colored circles with names)
  - Territory halos (pulsing effects)
- **Right Panel**: 
  - Agent status list with goals
  - **Real-time message display** (agent-to-agent communication)
  - Tick counter and statistics
  - Controls guide

### ✅ Agent Decision Drivers
What makes agents take actions based on the map:

1. **Resource Scarcity** - Move toward areas with needed resources
2. **Distance Optimization** - Prefer nearby resources
3. **Risk vs Reward** - High-danger areas have better resources
4. **Social Proximity** - Can collaborate or compete with nearby agents
5. **Territory Control** - Strategic positioning for defense/expansion
6. **Strategic POIs** - Village sites, caves, trade hubs influence decisions
7. **Communication Range** - Can only message nearby agents
8. **Survival Needs** - Food, tools, shelter requirements
9. **Social Goals** - Alliance formation, trade opportunities
10. **Threat Assessment** - Avoid or engage based on relative power

### ✅ Direct Messaging System
- **Real-time agent-to-agent communication**
- **Displayed live in GUI**
- Messages influence relationships and decisions
- Used for:
  - Trade proposals
  - Alliance formation
  - Resource sharing
  - Territory negotiation

### ✅ LLM Integration (GPT-4o)
- Fixed OpenAI client initialization (removed `proxies` parameter)
- Each PIANO module can call GPT-4o
- Cognitive Controller uses GPT-4o for high-level strategy
- Social Awareness uses LLM for sentiment analysis
- Goal Generation creates dynamic objectives
- **1 tick per second** with async updates

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip3 install -r requirements.txt
```

**Requirements:**
- `pygame>=2.5.0` - GUI visualization
- `openai>=1.0.0` - LLM decisions
- `numpy>=1.24.0` - Map generation

### 2. Set OpenAI API Key

**Option A: Using .env file (Recommended)**
```bash
# Create .env file in project root
echo "OPENAI_API_KEY=sk-your-key-here" > .env
```

**Option B: Export directly**
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

The launcher script will automatically load from `.env` if present!

### 3. Run Simulation
```bash
./START_PIANO.sh
```

The script will automatically detect and load your API key from `.env`.

**Or manually:**
```bash
python3 run_piano_simulation.py --agents 10 --ticks 100
```

---

## 📊 What You'll See

### Map (Left Panel)
A beautiful procedurally-generated fantasy map showing:
- **Blue** = Ocean/water
- **Green** = Plains/forests
- **Brown** = Mountains/hills
- **Tan** = Desert
- **Light blue** = Tundra
- **Dark green** = Swamp

**Overlays:**
- Rivers (flowing blue lines)
- Paths (golden trails)
- POI markers (triangles for villages, diamonds for caves, squares for trade hubs)
- Agent circles (colored by agent, pulsing territory halos)

### Sidebar (Right Panel)
- **Tick Counter** - Current simulation step
- **Agent List** - Each agent with:
  - Status (✓ alive, ✗ dead)
  - Current goal
  - Position
- **Messages Panel** - Real-time agent communications:
  - Colored dots show sender → recipient
  - Message content displayed
  - Updates live as agents communicate

---

## 🎮 Controls

- **SPACE** - Pause/Resume simulation
- **Q** - Quit
- **Arrow Keys** - Pan map (future feature)

---

## 🧠 How PIANO Works

### 1. Perception Phase
Each agent observes:
- Current position and terrain
- Nearby resources (within 5 cells)
- Nearby agents (within 10 cells)
- Nearest points of interest
- Terrain danger level

### 2. Concurrent Module Execution
**All modules run in parallel:**

**Memory Module** (every 2 seconds):
- Updates working memory with recent events
- Consolidates short-term → long-term memories
- Uses GPT-4o-mini to identify important events

**Social Awareness Module** (every 3 seconds):
- Analyzes recent interactions with other agents
- Updates relationship scores (-1 hostile, +1 friendly)
- Uses GPT-4o-mini for sentiment analysis

**Goal Generation Module** (every 5 seconds):
- Creates new goals based on current situation
- Considers: survival, progression, social, competition
- Uses GPT-4o for strategic planning
- Generates subgoals

**Action Awareness Module** (every 1 second):
- Checks if last action succeeded
- Detects discrepancies (hallucination prevention)
- Records action history

**Cognitive Controller** (every 1 second):
- **THE BOTTLENECK** - Makes final decision
- Synthesizes info from all modules
- Calls GPT-4o with full context
- Chooses ONE action: explore, gather, progress_tech, message, attack, build, idle

**Talking Module** (every 0.5 seconds):
- Processes messages from other agents
- Sends messages based on Cognitive Controller decision
- Updates message queue

### 3. Action Execution
Chosen actions are executed:
- **explore** - Move 1-2 cells, expand territory
- **gather** - Collect resources at current location
- **progress_tech** - Upgrade tools (wood → stone → iron → diamond)
- **message** - Send communication to another agent
- **attack** - Engage combat (if have better tools)
- **build** - Construct (increase territory)
- **idle** - Do nothing

### 4. Message Processing
Messages are delivered between agents:
- Only nearby agents can communicate
- Messages influence relationships
- Displayed in real-time on GUI
- Used for coordination, trade, alliances

---

## 🔬 Technical Architecture

### File Structure
```
minecraft-simulation/
├── PIANO Core
│   ├── piano_architecture.py       # Full PIANO modules
│   ├── map_generator.py            # Procedural map system
│   ├── piano_visualization.py      # Enhanced GUI
│   └── run_piano_simulation.py     # Main runner
├── Original System (still works)
│   ├── agent.py                    # Old trait-based system
│   ├── world.py
│   ├── actions.py
│   └── visualization.py
├── Launchers
│   ├── START_PIANO.sh              # PIANO simulation
│   └── START_GUI.sh                # Old system
└── Configuration
    ├── requirements.txt
    └── PIANO_README.md (this file)
```

### Async Architecture
```python
# Concurrent module execution
tasks = [module.run(world_state) for module in agent.modules]
results = await asyncio.gather(*tasks)  # All run in parallel!
```

### Decision Flow
```
Perception → [Parallel Modules] → Bottleneck (Cognitive Controller) → Action
    ↓              ↓                        ↓                           ↓
 Observe      Memory, Social,         GPT-4o makes            Execute & update
  World       Goals, etc.            high-level choice         world state
```

---

## 💰 Cost Estimate

With GPT-4o for 10 agents over 100 ticks:

**API Calls per Tick:**
- Cognitive Controller: ~10 calls (one per agent)
- Social Awareness: ~5-10 calls (fewer agents nearby)
- Goal Generation: ~2 calls (lower frequency)
- Memory: ~3 calls (using gpt-4o-mini)

**Total: ~20-25 calls per tick × 100 ticks = 2,000-2,500 calls**

**Cost:**
- GPT-4o: ~$0.005 per call (with context)
- **Total: $10-12 per full simulation**

**Optimization Tips:**
- Use GPT-4o-mini for less critical modules
- Increase module intervals (run less frequently)
- Batch multiple decisions
- Cache common responses

---

## 🎯 Comparison: PIANO vs Old System

| Feature | Old System | PIANO System |
|---------|-----------|--------------|
| Decision-making | Trait-based scoring | GPT-4o cognitive controller |
| Architecture | Sequential, single-threaded | Concurrent, parallel modules |
| Memory | Simple history list | Multi-scale (WM, STM, LTM) |
| Social | Basic sentiment tracking | Theory of Mind + LLM analysis |
| Goals | Fixed goal list | Dynamic, context-aware |
| Communication | No direct messaging | Real-time agent-to-agent |
| Map | Simple 100x100 grid | Procedural fantasy terrain |
| GUI | Basic circles | Full biome map + messages |
| Coherence | Output conflicts possible | Bottleneck ensures coherence |
| Grounding | Hallucinations possible | Action Awareness checks |

---

## 🚦 What Works Now

✅ **Full PIANO Architecture** - All modules implemented
✅ **Procedural Map Generation** - Fantasy D&D-style maps
✅ **Enhanced GUI** - Beautiful map + real-time messages
✅ **Agent Communication** - Direct messaging system
✅ **GPT-4o Integration** - Fixed initialization, working
✅ **Concurrent Execution** - Async parallel modules
✅ **1 tick per second** - Proper timing
✅ **Syntax validated** - All files compile successfully

---

## 🎮 Example Gameplay

### Typical Simulation:
```
Tick 1-10: Agents explore, discover terrain
  - "One" finds a cave with iron
  - "Two" discovers forest with wood
  - "Three" messages "Two": "Want to trade iron for wood?"

Tick 11-30: Resource gathering, tech progression
  - Agents gather near their spawn points
  - Some upgrade to stone tools
  - Messages about alliances

Tick 31-60: Strategic positioning
  - Agents move toward POIs
  - Territory expansion
  - Some conflict over resources

Tick 61-100: Late game
  - Advanced tech (iron/diamond tools)
  - Complex negotiations
  - Territory control
  - Some agents dominate

Final: Top 5 agents ranked by territory + resources
```

---

## 📈 Next Steps (Future Enhancements)

While the core PIANO system is complete, here are potential additions from the paper:

### Civilization Features (From Paper)
- [ ] **Specialization** - Agents develop into distinct roles (farmers, miners, etc.)
- [ ] **Collective Rules** - Democratic voting, laws, constitutions
- [ ] **Cultural Transmission** - Memes and religion spreading

### Technical Improvements
- [ ] Better path-finding algorithms
- [ ] More sophisticated combat system
- [ ] Trading economy with resources
- [ ] Building structures visible on map
- [ ] Agent population growth/death

### GUI Enhancements
- [ ] Click agents to see detailed info
- [ ] Zoom and pan map controls
- [ ] Filter views (resources, danger, agents)
- [ ] Message filtering by agent
- [ ] Replay system

---

## 🐛 Troubleshooting

### "OpenAI client initialization failed"
- Check API key: `echo $OPENAI_API_KEY`
- Verify it starts with `sk-`
- Test: `curl https://api.openai.com/v1/models -H "Authorization: Bearer $OPENAI_API_KEY"`

### "Module 'pygame' not found"
```bash
pip3 install pygame numpy openai
```

### "Too many API calls / High cost"
Edit module intervals in `piano_architecture.py`:
```python
self.run_interval = 5.0  # Run less frequently (was 2.0)
```

Or use GPT-4o-mini for more modules:
```python
result = await self.call_llm(prompt, system_msg, "gpt-4o-mini")
```

### Simulation too slow
- Reduce number of agents: `--agents 5`
- Increase tick rate in `run_piano_simulation.py`:
  ```python
  wait_time = max(0, 0.5 - elapsed)  # 0.5s per tick instead of 1s
  ```

---

## 📚 References

**Original Paper:**
- Project Sid: Many-agent simulations toward AI civilization
- Altera.AL (arXiv:2411.00114v1)

**Key Concepts:**
- PIANO Architecture (Parallel Information Aggregation via Neural Orchestration)
- Cognitive Controller (bottleneck decision-maker)
- Concurrent module execution
- Multi-scale memory systems
- Theory of Mind (Social Awareness)

---

## 🎉 Summary

You now have a **complete PIANO implementation** with:

1. ✅ **Full cognitive architecture** from the paper
2. ✅ **Procedural fantasy maps** with biomes, resources, POIs
3. ✅ **Real-time agent communication** with GUI display
4. ✅ **GPT-4o powered decisions** (fixed OpenAI integration)
5. ✅ **Beautiful visualization** with map + messages
6. ✅ **1 tick per second** with async concurrency
7. ✅ **All decision drivers** implemented

The system is **ready to run** and will create fascinating agent behaviors through GPT-4o-powered cognition!

Enjoy watching your agents form alliances, trade resources, explore the fantasy world, and communicate in real-time! 🎮🧠🗺️

