# PIANO Simulation - AI Civilization

**Complete implementation of Project Sid's PIANO Architecture**

A sophisticated multi-agent simulation featuring autonomous agents with cognitive architectures based on the research paper "Project Sid: Many-agent simulations toward AI civilization" (Altera.AL, arXiv:2411.00114v1).

## 🏗️ Architecture

This implementation features the **PIANO (Parallel Information Aggregation via Neural Orchestration)** architecture with:
- Concurrent cognitive modules running in parallel
- Bottleneck decision-making (Cognitive Controller)
- Multi-scale memory systems (Working, Short-term, Long-term)
- Theory of Mind (Social Awareness)
- Real-time agent-to-agent communication
- Procedural fantasy world generation

## 🎮 Features

### Core Gameplay
- **FREE-FOR-ALL Battle Royale**: 10 independent agents, every one for themselves
- **100x100 Map**: Massive arena with scattered resource nodes
- **Real-Time GUI**: Beautiful Pygame visualization with live leaderboard
- **Smart Combat**: Need better tools to attack (Wood < Stone < Iron < Diamond)
- **Resource Nodes**: Discover nodes for instant 20-50 resource bonuses
- **Tech Progression**: Wood → Stone → Iron → Diamond tools
- **Revival System**: Each agent can revive up to 3 times

### AI Decision-Making (NEW! 🤖)
- **OpenAI Integration**: Agents use GPT-4o-mini for strategic planning
- **20-Tick Planning**: AI plans 20 actions ahead per API call (very cheap!)
- **Intelligent Strategies**: Agents analyze the situation and make smart choices
- **Cost-Effective**: ~$0.01-$0.05 per full simulation
- **Fallback Mode**: Trait-based decisions if AI unavailable

### Visualization
- **Agent Circles**: Colored by agent, sized by resources
- **Territory Halos**: See each agent's conquered area
- **Resource Nodes**: Diamond markers for wood/stone/iron/diamond
- **Live Leaderboard**: Real-time rankings with tech levels
- **Death Markers**: Gray X for eliminated agents

## 📁 Project Structure

```
minecraft-simulation/
├── Core Simulation
│   ├── agent.py             # Agent class with AI/trait-based decisions
│   ├── actions.py           # Action execution (gather, attack, etc.)
│   ├── world.py             # Simulation manager & resource nodes
│   ├── traits.py            # Trait system management
│   ├── utils.py             # Utilities and logging
│   └── traits.json          # 100 trait definitions
├── AI Integration (NEW!)
│   ├── ai_decision.py       # OpenAI integration with caching
│   └── AI_README.md         # AI setup and usage guide
├── Visualization
│   ├── visualization.py     # Pygame GUI rendering
│   ├── run_with_gui.py      # GUI launcher
│   └── GUI_README.md        # GUI documentation
├── Entry Points
│   ├── main.py              # Text-only simulation
│   ├── START_GUI.sh         # Quick GUI launch
│   ├── run_with_ai.sh       # Launch with AI decisions
│   └── demo.sh              # 30-tick demo
├── Configuration
│   ├── requirements.txt     # Python dependencies
│   └── simulation.log       # Detailed log output
└── Tests
    └── tests/               # Comprehensive test suite
```

## 📦 Installation

```bash
# Install dependencies
pip3 install -r requirements.txt

# Make scripts executable
chmod +x START_GUI.sh
chmod +x run_with_ai.sh
```

### Requirements
- Python 3.7+
- pygame (for GUI)
- openai (optional, for AI decisions)

## 🚀 Quick Start

### With GUI (Recommended)
```bash
./START_GUI.sh
# OR
python3 run_with_gui.py
```

### With AI Decision-Making 🤖
```bash
export OPENAI_API_KEY="sk-your-key-here"
./run_with_ai.sh 100
```

See [AI_README.md](AI_README.md) for full AI setup instructions.

### Text-Only Mode
```bash
python3 main.py --ticks 100
```

This runs a full simulation with default settings:
- 240 ticks (10 days of simulation)
- Random seed
- Verbose output with tick-by-tick summaries

### Command Line Options

```bash
python main.py --help
```

Available options:
- `--ticks, -t`: Number of ticks to run (default: 240)
- `--log-level, -l`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `--quiet, -q`: Suppress tick-by-tick output
- `--output, -o`: Output file for results (default: simulation_results.json)
- `--test-mode`: Run with reduced ticks for testing
- `--seed`: Random seed for reproducible results

### Examples

```bash
# Run a quick test simulation
python main.py --test-mode --ticks 10

# Run quietly and save results
python main.py --quiet --output my_simulation.json

# Run with specific seed for reproducibility
python main.py --seed 42

# Run with debug logging
python main.py --log-level DEBUG

# All simulation output is automatically logged to simulation.log
```

### Logging

The simulation automatically logs all output to `simulation.log` when you run `python3 main.py`. This includes:

- Tick-by-tick summaries (when not in quiet mode)
- Final simulation summary
- Detailed analysis and statistics
- Agent actions and significant events

The log file is created automatically and contains the complete simulation history in a clean, readable format without timestamps or log levels - just the simulation data itself.

### Running Tests

```bash
# Run all tests
python run_tests.py

# Run individual test modules
python -m unittest tests.test_traits
python -m unittest tests.test_agent
python -m unittest tests.test_actions
python -m unittest tests.test_world
python -m unittest tests.test_utils
```

## Simulation Mechanics

### Agent Traits

Each agent receives 20 randomly selected traits from a pool of 100 traits across 6 categories:

- **Expansion**: Territorialist, Pathfinder, Settler, etc.
- **Technology**: Redstone Engineer, Tinkerer, Experimentalist, etc.
- **Ideology**: Pacifist, Retributionist, Technocrat, etc.
- **Social**: Diplomat, Trader, Trust Builder, etc.
- **Emotion**: Brave, Curious, Vengeful, etc.

Traits have random weights (0-150) and influence action selection and success rates.

### Technology Progression

Agents progress through technology levels:
1. **Wood Tools**: Basic gathering and building
2. **Stone Tools**: Improved efficiency, stone gathering
3. **Iron Tools**: Advanced efficiency, iron gathering
4. **Diamond Tools**: Maximum efficiency, diamond gathering

Progression requires specific resource combinations and has a success chance based on agent traits.

### Actions

Agents can perform 7 different actions each tick:

- **Gather**: Collect resources based on tech level and island abundance
- **Build**: Construct structures to expand territory
- **Explore**: Discover new areas and gain territory
- **Trade**: Exchange resources with faction allies
- **Attack**: Combat enemy agents (can result in death/loot)
- **Progress Tech**: Attempt to advance technology level
- **Idle**: Rest and consume minimal resources

### Revival System

When agents die (from attacks or resource starvation):
1. They enter a revival queue
2. On the next tick, they can revive if under the 3-revive limit
3. Revived agents restart with reduced resources and territory
4. After 3 revives, agents remain permanently dead

## Output and Results

### Tick Summaries

Each tick shows:
- Revival events
- Significant actions (kills, tech progression, trades)
- Faction status (alive/dead agents, resources, territory, technology)

### Final Summary

The simulation concludes with:
- Overall statistics (survivors, revives used, faction dominance)
- Technology progression by agent
- Goal achievement analysis
- Individual agent summaries

### Example Output

```
=== Tick 1 Summary ===
Significant Events:
  - Agent_A1 progressed to stone_tools
  - Agent_B3 killed Agent_A4

IslandA: 4 alive, 1 dead, territory: 12
  Resources: wood=45, stone=23, iron=5, diamond=0

IslandB: 5 alive, 0 dead, territory: 15
  Resources: wood=38, stone=31, iron=8, diamond=1
```

## Customization

### Adding New Traits

1. Edit `traits.json` to add new trait definitions
2. Update `traits.py` to add action modifiers for new traits
3. Run tests to ensure compatibility

### Modifying Actions

1. Edit `actions.py` to modify action logic
2. Update `agent.py` decision-making if needed
3. Adjust tests in `test_actions.py`

### Changing Simulation Parameters

Modify constants in the relevant modules:
- `SimulationManager` in `world.py` for tick limits
- `Agent` class in `agent.py` for revive limits
- Resource requirements in `agent.py` for tech progression

## Testing

The project includes comprehensive tests covering:

- **Trait System**: Loading, sampling, weight assignment, action modifiers
- **Agent Behavior**: Decision-making, action execution, revival mechanics
- **Actions**: All action types with various scenarios and edge cases
- **World Management**: Simulation flow, revival processing, statistics
- **Utilities**: Helper functions, file operations, formatting

Run `python run_tests.py` to execute all tests with detailed output.

## Architecture

The simulation follows a modular architecture:

1. **traits.py**: Manages trait definitions and action modifiers
2. **agent.py**: Implements agent behavior and decision-making
3. **actions.py**: Handles action execution and effects
4. **utils.py**: Provides utility functions and helpers
5. **world.py**: Manages the simulation world and tick loop
6. **main.py**: Entry point with CLI interface

Each module is thoroughly tested and can be modified independently.

## Contributing

To contribute to this project:

1. Add new traits to `traits.json`
2. Implement corresponding action modifiers in `traits.py`
3. Add tests for new functionality
4. Ensure all tests pass
5. Update documentation as needed

## License

This project is open source and available under the MIT License.
