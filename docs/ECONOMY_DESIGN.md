# Complex Economy System Design

## Overview
The complex economy system will transform the simulation from a simple resource gathering game into a dynamic economic simulation with supply/demand mechanics, businesses, markets, and economic relationships.

## Core Components

### 1. Resource Categories
- **Basic Resources**: Food, Wood, Stone, Iron, Diamond (existing)
- **Luxury Goods**: Art, Music, Jewelry, Fine Clothing
- **Knowledge**: Research, Books, Technology, Information
- **Services**: Protection, Labor, Entertainment, Transportation
- **Raw Materials**: Ores, Gems, Rare Materials

### 2. Economic Agents
- **Producers**: Agents who gather/create resources
- **Consumers**: Agents who need resources for survival/growth
- **Traders**: Agents who facilitate exchange
- **Business Owners**: Agents who run enterprises
- **Service Providers**: Agents who offer specialized services

### 3. Market Dynamics
- **Supply & Demand**: Prices fluctuate based on availability and need
- **Market Cycles**: Boom/bust cycles based on resource availability
- **Regional Markets**: Different areas may have different prices
- **Trade Routes**: Established paths between resource-rich areas

### 4. Business Types
- **Resource Extraction**: Mining operations, lumber camps
- **Manufacturing**: Tool making, weapon crafting, building construction
- **Services**: Restaurants, inns, entertainment venues
- **Trade**: Market stalls, caravans, shipping
- **Research**: Technology development, knowledge creation

### 5. Economic Mechanics
- **Currency System**: Standardized exchange medium
- **Investment**: Agents can invest in businesses or infrastructure
- **Loans**: Credit system for major purchases
- **Insurance**: Risk mitigation for valuable assets
- **Taxation**: Government revenue (if factions form)

### 6. Agent Economic Roles
- **Entrepreneurs**: Start and run businesses
- **Workers**: Provide labor for wages
- **Investors**: Provide capital for returns
- **Consumers**: Purchase goods and services
- **Traders**: Buy low, sell high

## Implementation Phases

### Phase 1: Enhanced Resource System
- Expand resource categories
- Implement basic supply/demand mechanics
- Add resource quality levels
- Create resource transformation (crafting)

### Phase 2: Market Infrastructure
- Establish trading posts
- Implement price discovery
- Add market information systems
- Create trade route mechanics

### Phase 3: Business Creation
- Allow agents to start businesses
- Implement business operations
- Add employee/employer relationships
- Create business competition

### Phase 4: Advanced Economics
- Add currency system
- Implement investment mechanics
- Create economic policies
- Add economic indicators

## Technical Implementation

### Data Structures
```python
@dataclass
class Market:
    location: Tuple[int, int]
    resources_available: Dict[str, int]
    prices: Dict[str, float]
    demand: Dict[str, float]
    supply: Dict[str, float]
    last_update: float

@dataclass
class Business:
    owner_id: str
    business_type: str
    location: Tuple[int, int]
    employees: List[str]
    inventory: Dict[str, int]
    revenue: float
    expenses: float
    profit: float
    reputation: float
```

### Integration Points
- **Agent Decision Making**: Economic factors influence agent choices
- **World Generation**: Economic zones and resource distribution
- **Communication System**: Trade negotiations and business deals
- **Trust System**: Business relationships and partnerships
- **Personality System**: Economic preferences and risk tolerance

## Economic Indicators
- **GDP**: Total economic output
- **Inflation**: Price level changes
- **Unemployment**: Percentage of agents without work
- **Trade Balance**: Import/export ratios
- **Wealth Distribution**: Gini coefficient

## Agent Economic Behavior
- **Risk Tolerance**: Influences investment decisions
- **Economic Preferences**: What types of activities they prefer
- **Market Awareness**: How well they understand prices and trends
- **Business Acumen**: Ability to run successful enterprises
- **Negotiation Skills**: Effectiveness in trade deals

## Success Metrics
- **Economic Growth**: Increase in total wealth over time
- **Market Efficiency**: How well resources are allocated
- **Agent Satisfaction**: Economic well-being of agents
- **Innovation**: New business types and technologies
- **Stability**: Economic volatility and crashes
