"""
Enhanced Pygame Visualization for PIANO Simulation
Shows procedural fantasy map + agent positions + real-time messages
"""

import pygame
import math
from typing import List, Dict, Any, Tuple
from ..world.map_generator import ProceduralMapGenerator, BiomeType, MapCell, ResourceType
from ..core.piano_architecture import PIANOAgent, Message

# Initialize Pygame
pygame.init()

# Color palette
COLORS = {
    # Biomes
    "ocean": (30, 90, 180),
    "plains": (160, 200, 100),
    "forest": (34, 139, 34),
    "desert": (237, 201, 175),
    "mountains": (139, 137, 137),
    "swamp": (100, 120, 100),
    "tundra": (220, 240, 255),
    "hills": (120, 150, 100),
    
    # UI
    "background": (40, 35, 30),
    "panel": (60, 55, 50),
    "text": (240, 230, 220),
    "text_dim": (180, 170, 160),
    "border": (100, 90, 80),
    
    # Resources
    "wood": (139, 69, 19),
    "stone": (128, 128, 128),
    "iron": (192, 192, 192),
    "diamond": (0, 191, 255),
    "food": (255, 200, 50),
    "water": (64, 164, 223),
    
    # Agent states
    "agent": (255, 100, 100),
    "agent_active": (255, 200, 50),
    "agent_dead": (100, 100, 100),
    "path": (200, 180, 140),
    "river": (64, 164, 223),
    "poi": (255, 215, 0),
    
    # Shelter colors
    "shelter_wood": (101, 67, 33),  # Dark brown
    "shelter_stone": (128, 128, 128),  # Grey
    
    # Health/Combat
    "health_good": (0, 255, 0),  # Green
    "health_medium": (255, 255, 0),  # Yellow
    "health_low": (255, 100, 0),  # Orange
    "health_critical": (255, 0, 0),  # Red
    "health_bg": (50, 50, 50)  # Background
}

# Agent color palette
AGENT_COLORS = [
    (255, 100, 100),  # Red
    (100, 150, 255),  # Blue
    (100, 255, 100),  # Green
    (255, 200, 50),   # Gold
    (255, 100, 255),  # Magenta
    (100, 255, 255),  # Cyan
    (255, 150, 100),  # Orange
    (200, 100, 255),  # Purple
    (150, 255, 100),  # Lime
    (255, 100, 150),  # Pink
]


class PIANOVisualization:
    """
    Enhanced visualization for PIANO simulation.
    Shows procedural fantasy map + agents + messages in real-time.
    """
    
    def __init__(self, width: int = 1600, height: int = 900, map_size: int = 100):
        self.width = width
        self.height = height
        self.map_size = map_size
        
        # Layout
        self.map_width = 1000  # Left side: map
        self.sidebar_width = width - self.map_width  # Right side: info panels
        
        # Map viewport
        self.map_offset_x = 0
        self.map_offset_y = 0
        self.cell_size = self.map_width / map_size
        
        # Initialize display
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("PIANO Simulation - Fantasy Map")
        self.clock = pygame.time.Clock()
        self.fps = 60
        
        # Fonts
        self.font_large = pygame.font.Font(None, 32)
        self.font_medium = pygame.font.Font(None, 24)
        self.font_small = pygame.font.Font(None, 18)
        
        # Agent colors
        self.agent_colors = {}
        
        # Agent trails (persistent paths)
        self.agent_trails = {}  # {agent_id: [(x, y), ...]}
        self.max_trail_length = 50  # Keep last 50 positions
        
        # Message history for display
        self.message_history = []  # List of (timestamp, sender, recipient, content)
        self.max_messages = 50  # Increased for agent reasoning
        
        # Agent reasoning history
        self.agent_reasoning = []  # List of (tick, agent_id, position, utilities, best_action, confidence)
        self.max_reasoning = 100
        
        # Scrollable messages
        self.message_scroll_offset = 0
        self.max_visible_messages = 15
        
        # Simulation state
        self.paused = False
        self.current_tick = 0
        
        # Map reference
        self.map_generator = None
        self.map_surface = None  # Pre-rendered map
        
        print("[Viz] PIANO Visualization initialized")
    
    def set_map(self, map_generator: ProceduralMapGenerator):
        """Set the map and pre-render it"""
        self.map_generator = map_generator
        print("[Viz] Rendering map...")
        self._render_map_surface()
        print("[Viz] Map rendering complete")
    
    def _render_map_surface(self):
        """Pre-render the entire map to a surface for performance"""
        if not self.map_generator:
            return
        
        # Create surface for map
        map_pixel_width = int(self.map_size * self.cell_size)
        map_pixel_height = int(self.map_size * self.cell_size)
        self.map_surface = pygame.Surface((map_pixel_width, map_pixel_height))
        
        # Draw each cell
        for (x, y), cell in self.map_generator.cells.items():
            screen_x = int(x * self.cell_size)
            screen_y = int(y * self.cell_size)
            
            # Biome color
            biome_color = COLORS.get(cell.biome.value, (100, 100, 100))
            
            # Adjust brightness based on elevation
            brightness_factor = 0.7 + (cell.elevation * 0.3)
            biome_color = tuple(int(c * brightness_factor) for c in biome_color)
            
            # Draw cell
            pygame.draw.rect(
                self.map_surface,
                biome_color,
                (screen_x, screen_y, self.cell_size, self.cell_size)
            )
            
            # Overlay for paths
            if cell.is_path:
                path_surf = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                pygame.draw.rect(path_surf, (*COLORS["path"], 100), 
                               (0, 0, self.cell_size, self.cell_size))
                self.map_surface.blit(path_surf, (screen_x, screen_y))
            
            # Overlay for water
            if cell.is_water and cell.biome != BiomeType.OCEAN:
                water_surf = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
                pygame.draw.rect(water_surf, (*COLORS["river"], 150), 
                               (0, 0, self.cell_size, self.cell_size))
                self.map_surface.blit(water_surf, (screen_x, screen_y))
        
        # Draw POIs
        for poi in self.map_generator.points_of_interest:
            x, y = poi.position
            screen_x = int((x + 0.5) * self.cell_size)
            screen_y = int((y + 0.5) * self.cell_size)
            
            # Draw POI marker
            if poi.poi_type == "cave":
                pygame.draw.circle(self.map_surface, COLORS["poi"], (screen_x, screen_y), 4)
                pygame.draw.circle(self.map_surface, (0, 0, 0), (screen_x, screen_y), 4, 2)
            elif poi.poi_type == "village_site":
                points = [
                    (screen_x, screen_y - 5),
                    (screen_x + 4, screen_y + 3),
                    (screen_x - 4, screen_y + 3)
                ]
                pygame.draw.polygon(self.map_surface, COLORS["poi"], points)
            elif poi.poi_type == "trade_hub":
                pygame.draw.rect(self.map_surface, COLORS["poi"], 
                               (screen_x - 3, screen_y - 3, 6, 6))
    
    def draw_map(self):
        """Draw the pre-rendered map"""
        if self.map_surface:
            self.screen.blit(self.map_surface, (0, 0))
    
    def draw_stick_figure(self, screen, x, y, color, size=12):
        """Draw a human-shaped stick figure (2x2 grid space)"""
        # Head
        head_radius = size // 4
        pygame.draw.circle(screen, color, (x, y - size//2), head_radius)
        pygame.draw.circle(screen, (0, 0, 0), (x, y - size//2), head_radius, 2)
        
        # Body
        body_bottom = y + size//4
        pygame.draw.line(screen, color, (x, y - size//2 + head_radius), (x, body_bottom), 3)
        
        # Arms
        arm_y = y - size//4
        arm_spread = size//2
        pygame.draw.line(screen, color, (x - arm_spread, arm_y), (x + arm_spread, arm_y), 3)
        
        # Legs
        leg_spread = size//3
        pygame.draw.line(screen, color, (x, body_bottom), (x - leg_spread, y + size//2), 3)
        pygame.draw.line(screen, color, (x, body_bottom), (x + leg_spread, y + size//2), 3)
    
    def draw_shelters(self, agents: List[PIANOAgent]):
        """Draw agent shelters as enclosed polygons"""
        from ..utils.shelter_utils import point_in_polygon
        
        for agent in agents:
            if not agent.state.alive or agent.state.shelter_area == 0:
                continue
            
            if not agent.state.shelter_bounds or len(agent.state.shelter_bounds) < 3:
                continue
            
            # Determine color based on material
            if agent.state.shelter_material == "wood":
                color = COLORS["shelter_wood"]
            elif agent.state.shelter_material == "stone":
                color = COLORS["shelter_stone"]
            else:
                continue
            
            # Convert world coordinates to screen coordinates
            screen_points = []
            for wx, wy in agent.state.shelter_bounds:
                sx = int(wx * self.cell_size)
                sy = int(wy * self.cell_size)
                screen_points.append((sx, sy))
            
            # Draw filled polygon (shelter interior)
            if len(screen_points) >= 3:
                pygame.draw.polygon(self.screen, color, screen_points)
                pygame.draw.polygon(self.screen, (0, 0, 0), screen_points, 3)  # Border
            
            # Check if agent is inside their shelter
            agent_inside = point_in_polygon(agent.state.position, agent.state.shelter_bounds)
            
            # Calculate center of polygon for text
            center_x = sum(p[0] for p in screen_points) // len(screen_points)
            center_y = sum(p[1] for p in screen_points) // len(screen_points)
            
            # Show protection status
            if agent_inside:
                status_text = f"PROTECTED ({agent.state.shelter_protection:.0f})"
                text_color = (0, 255, 0)  # Green - active protection
            else:
                status_text = f"EMPTY ({agent.state.shelter_protection:.0f})"
                text_color = (255, 100, 100)  # Red - no protection
            
            protection_text = self.font_small.render(status_text, True, text_color)
            text_rect = protection_text.get_rect(center=(center_x, center_y))
            self.screen.blit(protection_text, text_rect)
    
    def draw_health_bar(self, x, y, health, max_health=100.0):
        """Draw a health bar above an agent"""
        bar_width = 30
        bar_height = 4
        bar_x = x - bar_width // 2
        bar_y = y - int(self.cell_size * 1.2)
        
        # Background
        pygame.draw.rect(self.screen, COLORS["health_bg"], 
                        (bar_x, bar_y, bar_width, bar_height))
        
        # Health bar color based on percentage
        health_pct = health / max_health
        if health_pct > 0.75:
            health_color = COLORS["health_good"]
        elif health_pct > 0.5:
            health_color = COLORS["health_medium"]
        elif health_pct > 0.25:
            health_color = COLORS["health_low"]
        else:
            health_color = COLORS["health_critical"]
        
        # Draw health
        health_width = int(bar_width * health_pct)
        if health_width > 0:
            pygame.draw.rect(self.screen, health_color, 
                            (bar_x, bar_y, health_width, bar_height))
        
        # Border
        pygame.draw.rect(self.screen, (0, 0, 0), 
                        (bar_x, bar_y, bar_width, bar_height), 1)
    
    def get_faction_color(self, agent_id: str, agents: List[PIANOAgent]) -> tuple:
        """Get color for agent based on faction membership"""
        # Find agent
        agent = next((a for a in agents if a.agent_id == agent_id), None)
        if not agent or agent.state.faction == "None":
            return self.agent_colors.get(agent_id, (255, 255, 255))
        
        # Use a consistent color per faction
        faction_colors = {
            "Faction_One": (255, 100, 100),
            "Faction_Two": (100, 100, 255),
            "Faction_Three": (100, 255, 100),
            "Faction_Four": (255, 255, 100),
            "Faction_Five": (255, 100, 255),
        }
        
        # Generate color based on faction name hash
        if agent.state.faction not in faction_colors:
            import hashlib
            hash_val = int(hashlib.md5(agent.state.faction.encode()).hexdigest()[:6], 16)
            r = (hash_val >> 16) & 0xFF
            g = (hash_val >> 8) & 0xFF
            b = hash_val & 0xFF
            return (r, g, b)
        
        return faction_colors.get(agent.state.faction, (255, 255, 255))
    
    def update_map_with_territory(self, agents: List[PIANOAgent]):
        """Update the map surface with conquered territory colors"""
        if not self.map_surface:
            return
            
        for i, agent in enumerate(agents):
            if not agent.state.alive or not hasattr(agent.state, 'territory_cells'):
                continue
                
            # Initialize agent color
            if agent.agent_id not in self.agent_colors:
                self.agent_colors[agent.agent_id] = AGENT_COLORS[i % len(AGENT_COLORS)]
            
            # Use faction color if in faction, otherwise use agent color
            if agent.state.faction != "None":
                color = self.get_faction_color(agent.agent_id, agents)
            else:
                color = self.agent_colors[agent.agent_id]
            
            # Update territory cells on the map surface
            for x, y in agent.state.territory_cells:
                screen_x = int(x * self.cell_size)
                screen_y = int(y * self.cell_size)
                
                # Permanently color the cell with agent color (no transparency)
                pygame.draw.rect(self.map_surface, color, 
                               (screen_x, screen_y, self.cell_size, self.cell_size))
                # Add a border to make territory boundaries clear
                pygame.draw.rect(self.map_surface, (0, 0, 0), 
                               (screen_x, screen_y, self.cell_size, self.cell_size), 1)

    def draw_agents(self, agents: List[PIANOAgent]):
        """Draw agents as 1x1 squares on the map"""
        
        # First, update the map with conquered territory
        self.update_map_with_territory(agents)
        
        # Draw all shelters (underneath agents)
        self.draw_shelters(agents)
        
        # Draw agents as 1x1 squares
        for i, agent in enumerate(agents):
            # Initialize agent color
            if agent.agent_id not in self.agent_colors:
                self.agent_colors[agent.agent_id] = AGENT_COLORS[i % len(AGENT_COLORS)]
            
            # Use faction color if in faction, otherwise use agent color
            if agent.state.faction != "None":
                color = self.get_faction_color(agent.agent_id, agents)
            else:
                color = self.agent_colors[agent.agent_id]
            
            # Get position
            x, y = agent.state.position
            screen_x = int(x * self.cell_size)
            screen_y = int(y * self.cell_size)
            
            if agent.state.alive:
                # Draw agent as 1x1 square (full cell) - use brighter color to stand out from territory
                bright_color = tuple(min(255, c + 50) for c in color)
                pygame.draw.rect(self.screen, bright_color, 
                               (screen_x, screen_y, self.cell_size, self.cell_size))
                pygame.draw.rect(self.screen, (0, 0, 0), 
                               (screen_x, screen_y, self.cell_size, self.cell_size), 2)
                
                # Draw agent name above the cell
                name_text = self.font_small.render(agent.agent_id, True, COLORS["text"])
                text_rect = name_text.get_rect(center=(screen_x + self.cell_size//2, screen_y - 10))
                
                # Background for text
                bg_rect = text_rect.inflate(4, 2)
                pygame.draw.rect(self.screen, (0, 0, 0, 180), bg_rect)
                self.screen.blit(name_text, text_rect)
                
                # Draw faction indicator if in faction
                if agent.state.faction != "None":
                    faction_text = self.font_small.render(f"[{agent.state.faction}]", True, color)
                    faction_rect = faction_text.get_rect(center=(screen_x + self.cell_size//2, screen_y + self.cell_size + 15))
                    faction_bg = faction_rect.inflate(4, 2)
                    pygame.draw.rect(self.screen, (0, 0, 0, 180), faction_bg)
                    self.screen.blit(faction_text, faction_rect)
            else:
                # Dead agent - draw X over the cell
                pygame.draw.rect(self.screen, COLORS["agent_dead"], 
                               (screen_x, screen_y, self.cell_size, self.cell_size))
                pygame.draw.rect(self.screen, (0, 0, 0), 
                               (screen_x, screen_y, self.cell_size, self.cell_size), 2)
                # Draw X
                pygame.draw.line(self.screen, (255, 0, 0), 
                               (screen_x + 2, screen_y + 2), 
                               (screen_x + self.cell_size - 2, screen_y + self.cell_size - 2), 3)
                pygame.draw.line(self.screen, (255, 0, 0), 
                               (screen_x + self.cell_size - 2, screen_y + 2), 
                               (screen_x + 2, screen_y + self.cell_size - 2), 3)
    
    def draw_sidebar(self, agents: List[PIANOAgent], tick: int):
        """Draw information sidebar"""
        sidebar_x = self.map_width
        
        # Background
        pygame.draw.rect(self.screen, COLORS["panel"], 
                        (sidebar_x, 0, self.sidebar_width, self.height))
        
        y_offset = 20
        
        # Title
        title = self.font_large.render("PIANO SIMULATION", True, COLORS["text"])
        self.screen.blit(title, (sidebar_x + 20, y_offset))
        y_offset += 50
        
        # Tick counter
        tick_text = self.font_medium.render(f"Tick: {tick}", True, COLORS["text"])
        self.screen.blit(tick_text, (sidebar_x + 20, y_offset))
        y_offset += 30
        
        # Agent status
        alive_count = sum(1 for a in agents if a.state.alive)
        status_text = self.font_medium.render(f"Alive: {alive_count}/{len(agents)}", True, COLORS["text"])
        self.screen.blit(status_text, (sidebar_x + 20, y_offset))
        y_offset += 40
        
        # Agent list
        agents_title = self.font_medium.render("AGENTS", True, COLORS["text"])
        self.screen.blit(agents_title, (sidebar_x + 20, y_offset))
        y_offset += 30
        
        for agent in agents[:10]:  # Show up to 10
            color = self.agent_colors.get(agent.agent_id, (255, 255, 255))
            
            # Agent dot
            pygame.draw.circle(self.screen, color, (sidebar_x + 30, y_offset + 7), 5)
            
            # Agent info
            status = "✓" if agent.state.alive else "✗"
            info = f"{status} {agent.agent_id}"
            info_text = self.font_small.render(info, True, COLORS["text"])
            self.screen.blit(info_text, (sidebar_x + 45, y_offset))
            y_offset += 15
            
            # Goal - FULL TEXT with word wrapping
            if agent.state.current_goal:
                goal_text = agent.state.current_goal
                max_width = self.sidebar_width - 65
                words = goal_text.split(' ')
                lines = []
                current_line = ""
                
                for word in words:
                    test_line = current_line + word + " "
                    test_surface = self.font_small.render(test_line, True, COLORS["text_dim"])
                    if test_surface.get_width() <= max_width:
                        current_line = test_line
                    else:
                        if current_line:
                            lines.append(current_line.strip())
                        current_line = word + " "
                
                if current_line:
                    lines.append(current_line.strip())
                
                # Draw wrapped lines (max 2 lines per agent)
                for line in lines[:2]:
                    line_text = self.font_small.render(f"  {line}", True, COLORS["text_dim"])
                    self.screen.blit(line_text, (sidebar_x + 45, y_offset))
                    y_offset += 15
                
                if len(lines) > 2:
                    more_text = self.font_small.render("  ...", True, COLORS["text_dim"])
                    self.screen.blit(more_text, (sidebar_x + 45, y_offset))
                    y_offset += 15
            
            y_offset += 5
        
        # Messages section
        y_offset = self.height - 400  # Increased height for more messages
        pygame.draw.line(self.screen, COLORS["border"], 
                        (sidebar_x + 10, y_offset), 
                        (self.width - 10, y_offset), 2)
        y_offset += 10
        
        messages_title = self.font_medium.render("MESSAGES & REASONING", True, COLORS["text"])
        self.screen.blit(messages_title, (sidebar_x + 20, y_offset))
        
        # Scroll controls
        scroll_text = self.font_small.render("↑↓ Scroll", True, COLORS["text_dim"])
        self.screen.blit(scroll_text, (self.width - 80, y_offset))
        y_offset += 30
        
        # Combine messages and reasoning, sort by tick
        all_items = []
        
        # Add agent reasoning
        for reasoning in self.agent_reasoning:
            all_items.append(('reasoning', reasoning))
        
        # Add messages
        for msg in self.message_history:
            all_items.append(('message', msg))
        
        # Sort by tick (reasoning has tick, messages have timestamp)
        def get_tick(item):
            if item[0] == 'reasoning':
                return item[1][0]  # tick
            else:
                return int(item[1][0])  # timestamp
        
        all_items.sort(key=get_tick, reverse=True)  # Most recent first
        
        # Apply scroll offset
        visible_items = all_items[self.message_scroll_offset:self.message_scroll_offset + self.max_visible_messages]
        
        # Display visible items
        for item_type, item_data in visible_items:
            if y_offset > self.height - 80:  # Leave space for controls
                break
                
            if item_type == 'reasoning':
                self._draw_agent_reasoning(sidebar_x, y_offset, item_data)
                y_offset += 60  # More space for reasoning
            else:
                self._draw_message(sidebar_x, y_offset, item_data)
                y_offset += 40  # Space for message
        
        # Controls
        y_offset = self.height - 80
        pygame.draw.line(self.screen, COLORS["border"], 
                        (sidebar_x + 10, y_offset), 
                        (self.width - 10, y_offset), 2)
        y_offset += 10
        
        controls = [
            "SPACE - Pause/Resume",
            "Q - Quit",
            "Arrow Keys - Pan Map"
        ]
        
        for control in controls:
            text = self.font_small.render(control, True, COLORS["text_dim"])
            self.screen.blit(text, (sidebar_x + 20, y_offset))
            y_offset += 18
    
    def add_agent_reasoning(self, tick: int, agent_id: str, position: tuple, utilities: dict, best_action: str, confidence: float, hunger: int, cell_hunger: int):
        """Add agent reasoning to the display history"""
        self.agent_reasoning.append((
            tick,
            agent_id,
            position,
            utilities,
            best_action,
            confidence,
            hunger,
            cell_hunger
        ))
        
        # Keep only recent reasoning
        if len(self.agent_reasoning) > self.max_reasoning:
            self.agent_reasoning = self.agent_reasoning[-self.max_reasoning:]
    
    def scroll_messages(self, direction: int):
        """Scroll messages up (1) or down (-1)"""
        if direction > 0:  # Scroll up
            self.message_scroll_offset = max(0, self.message_scroll_offset - 1)
        else:  # Scroll down
            total_messages = len(self.message_history) + len(self.agent_reasoning)
            max_offset = max(0, total_messages - self.max_visible_messages)
            self.message_scroll_offset = min(max_offset, self.message_scroll_offset + 1)
    
    def _draw_agent_reasoning(self, sidebar_x: int, y_offset: int, reasoning_data):
        """Draw agent reasoning information"""
        tick, agent_id, position, utilities, best_action, confidence, hunger, cell_hunger = reasoning_data
        
        # Agent color
        agent_color = self.agent_colors.get(agent_id, (255, 255, 255))
        
        # Header: Agent name and position
        header_text = f"T{tick} {agent_id} at {position}"
        header_surface = self.font_small.render(header_text, True, COLORS["text"])
        self.screen.blit(header_surface, (sidebar_x + 20, y_offset))
        
        # Agent color indicator
        pygame.draw.circle(self.screen, agent_color, (sidebar_x + 15, y_offset + 7), 4)
        
        y_offset += 18
        
        # Hunger info
        hunger_text = f"Hunger: {hunger}, Cell: {cell_hunger}"
        hunger_surface = self.font_small.render(hunger_text, True, COLORS["text_dim"])
        self.screen.blit(hunger_surface, (sidebar_x + 25, y_offset))
        y_offset += 16
        
        # Best action
        action_text = f"Action: {best_action} (conf: {confidence:.2f})"
        action_surface = self.font_small.render(action_text, True, COLORS["agent_active"])
        self.screen.blit(action_surface, (sidebar_x + 25, y_offset))
        y_offset += 16
        
        # Top utilities (show top 3)
        sorted_utilities = sorted(utilities.items(), key=lambda x: x[1], reverse=True)
        for i, (action, utility) in enumerate(sorted_utilities[:3]):
            if i == 0:
                color = COLORS["agent_active"]
            else:
                color = COLORS["text_dim"]
            
            util_text = f"  {action}: {utility:.2f}"
            util_surface = self.font_small.render(util_text, True, color)
            self.screen.blit(util_surface, (sidebar_x + 25, y_offset))
            y_offset += 14
    
    def _draw_message(self, sidebar_x: int, y_offset: int, msg_data):
        """Draw inter-agent message"""
        sender, recipient, content = msg_data[1], msg_data[2], msg_data[3]
        
        # Sender color
        sender_color = self.agent_colors.get(sender, (255, 255, 255))
        recipient_color = self.agent_colors.get(recipient, (255, 255, 255))
        
        # Format message header
        pygame.draw.circle(self.screen, sender_color, (sidebar_x + 25, y_offset + 7), 4)
        pygame.draw.line(self.screen, COLORS["text_dim"], 
                       (sidebar_x + 30, y_offset + 7), 
                       (sidebar_x + 40, y_offset + 7), 1)
        pygame.draw.circle(self.screen, recipient_color, (sidebar_x + 45, y_offset + 7), 4)
        
        # Message text with wrapping
        max_width = self.sidebar_width - 75
        words = content.split(' ')
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + word + " "
            test_surface = self.font_small.render(test_line, True, COLORS["text"])
            if test_surface.get_width() <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line.strip())
                current_line = word + " "
        
        if current_line:
            lines.append(current_line.strip())
        
        # Draw first line next to arrows
        if lines:
            msg_text = self.font_small.render(lines[0], True, COLORS["text"])
            self.screen.blit(msg_text, (sidebar_x + 55, y_offset))
            y_offset += 16
            
            # Draw additional lines indented
            for line in lines[1:2]:  # Max 2 lines total per message
                msg_text = self.font_small.render(line, True, COLORS["text"])
                self.screen.blit(msg_text, (sidebar_x + 55, y_offset))
                y_offset += 16
            
            if len(lines) > 2:
                more_text = self.font_small.render("...", True, COLORS["text_dim"])
                self.screen.blit(more_text, (sidebar_x + 55, y_offset))
                y_offset += 16

    def add_message(self, message: Message):
        """Add a message to the display history"""
        self.message_history.append((
            message.timestamp,
            message.sender_id,
            message.recipient_id,
            message.content
        ))
        
        # Keep only recent messages
        if len(self.message_history) > self.max_messages:
            self.message_history = self.message_history[-self.max_messages:]

    def update(self, agents: List[PIANOAgent], tick: int) -> bool:
        """
        Update the visualization.
        Returns False if user wants to quit.
        """
        self.current_tick = tick
        
        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    return False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                    print(f"[Viz] {'Paused' if self.paused else 'Resumed'}")
                elif event.key == pygame.K_UP:
                    self.scroll_messages(1)  # Scroll up
                elif event.key == pygame.K_DOWN:
                    self.scroll_messages(-1)  # Scroll down
        
        # Clear screen
        self.screen.fill(COLORS["background"])
        
        # Draw map
        self.draw_map()
        
        # Draw agents
        self.draw_agents(agents)
        
        # Draw sidebar
        self.draw_sidebar(agents, tick)
        
        # Update display
        pygame.display.flip()
        self.clock.tick(self.fps)
        
        return True
    
    def is_paused(self) -> bool:
        """Check if simulation is paused"""
        return self.paused
    
    def cleanup(self):
        """Clean up pygame resources"""
        pygame.quit()
        print("[Viz] Visualization closed")

