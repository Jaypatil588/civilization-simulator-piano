"""
Procedural Map Generation for PIANO Simulation
Generates a fantasy-style map with biomes, resources, and strategic features
"""

import random
import numpy as np
from typing import Dict, List, Tuple, Set
from dataclasses import dataclass
from enum import Enum


class BiomeType(Enum):
    """Types of biomes in the world"""
    OCEAN = "ocean"
    PLAINS = "plains"
    FOREST = "forest"
    DESERT = "desert"
    MOUNTAINS = "mountains"
    SWAMP = "swamp"
    TUNDRA = "tundra"
    HILLS = "hills"


class ResourceType(Enum):
    """Types of resources that can be found"""
    WOOD = "wood"
    STONE = "stone"
    IRON = "iron"
    DIAMOND = "diamond"
    FOOD = "food"
    WATER = "water"


@dataclass
class MapCell:
    """Represents a single cell on the map"""
    x: int
    y: int
    biome: BiomeType
    elevation: float  # 0.0 to 1.0
    resources: Dict[ResourceType, int]  # Amount of each resource
    is_path: bool = False
    is_water: bool = False
    danger_level: float = 0.0  # 0.0 (safe) to 1.0 (deadly)
    
    
@dataclass
class PointOfInterest:
    """Strategic locations on the map"""
    name: str
    position: Tuple[int, int]
    poi_type: str  # "village_site", "trade_hub", "cave", "shrine", etc.
    description: str
    resource_bonus: Dict[ResourceType, float] = None  # Multipliers


class ProceduralMapGenerator:
    """
    Generates a procedural D&D-style fantasy map with:
    - Biomes (forest, plains, desert, mountains, etc.)
    - Resources distributed naturally
    - Paths and rivers
    - Strategic points of interest
    """
    
    def __init__(self, width: int = 100, height: int = 100, seed: int = None):
        """
        Initialize the map generator.
        
        Args:
            width: Map width
            height: Map height
            seed: Random seed for reproducibility
        """
        self.width = width
        self.height = height
        self.seed = seed if seed is not None else random.randint(0, 999999)
        random.seed(self.seed)
        np.random.seed(self.seed)
        
        # Map data
        self.cells: Dict[Tuple[int, int], MapCell] = {}
        self.points_of_interest: List[PointOfInterest] = []
        self.rivers: List[List[Tuple[int, int]]] = []
        self.paths: List[List[Tuple[int, int]]] = []
        
        print(f"[MapGen] Initializing map generator (seed: {self.seed})")
        
    def generate(self) -> Dict[str, any]:
        """
        Generate the complete map.
        
        Returns:
            Dictionary containing all map data
        """
        print("[MapGen] Generating elevation map...")
        elevation_map = self._generate_elevation()
        
        print("[MapGen] Assigning biomes...")
        self._assign_biomes(elevation_map)
        
        print("[MapGen] Generating rivers...")
        self._generate_rivers(elevation_map)
        
        print("[MapGen] Distributing resources...")
        self._distribute_resources()
        
        print("[MapGen] Creating paths...")
        self._generate_paths()
        
        print("[MapGen] Placing points of interest...")
        self._place_points_of_interest()
        
        print("[MapGen] Calculating danger levels...")
        self._calculate_danger_levels()
        
        print(f"[MapGen] Map generation complete! ({len(self.cells)} cells, {len(self.points_of_interest)} POIs)")
        
        return self.get_map_data()
    
    def _generate_elevation(self) -> np.ndarray:
        """Generate elevation using Perlin-like noise"""
        elevation = np.zeros((self.height, self.width))
        
        # Multiple octaves of noise for natural terrain
        for octave in range(5):
            frequency = 2 ** octave
            amplitude = 1.0 / frequency
            
            for y in range(self.height):
                for x in range(self.width):
                    # Simple noise function (can be replaced with actual Perlin)
                    noise = np.sin(x / 10.0 * frequency) * np.cos(y / 10.0 * frequency)
                    noise += random.uniform(-0.1, 0.1)  # Add randomness
                    elevation[y, x] += noise * amplitude
        
        # Normalize to 0-1
        elevation = (elevation - elevation.min()) / (elevation.max() - elevation.min())
        
        return elevation
    
    def _assign_biomes(self, elevation_map: np.ndarray):
        """Assign biomes based on elevation and other factors"""
        for y in range(self.height):
            for x in range(self.width):
                elev = elevation_map[y, x]
                
                # Determine biome based on elevation and random variation
                if elev < 0.2:
                    biome = BiomeType.OCEAN
                    is_water = True
                elif elev < 0.35:
                    biome = random.choice([BiomeType.PLAINS, BiomeType.SWAMP])
                    is_water = (biome == BiomeType.SWAMP)
                elif elev < 0.5:
                    biome = random.choice([BiomeType.PLAINS, BiomeType.FOREST])
                    is_water = False
                elif elev < 0.65:
                    biome = random.choice([BiomeType.FOREST, BiomeType.HILLS])
                    is_water = False
                elif elev < 0.8:
                    biome = random.choice([BiomeType.HILLS, BiomeType.MOUNTAINS])
                    is_water = False
                else:
                    biome = BiomeType.MOUNTAINS
                    is_water = False
                
                # Special biomes based on location
                if y < 10 or y > self.height - 10:  # North/South edges
                    if random.random() < 0.3:
                        biome = BiomeType.TUNDRA
                
                if x < 20 and y > self.height // 2:  # Southwest region
                    if random.random() < 0.4:
                        biome = BiomeType.DESERT
                
                self.cells[(x, y)] = MapCell(
                    x=x,
                    y=y,
                    biome=biome,
                    elevation=elev,
                    resources={},
                    is_water=is_water
                )
    
    def _generate_rivers(self, elevation_map: np.ndarray):
        """Generate rivers flowing from high to low elevation"""
        num_rivers = random.randint(3, 6)
        
        for _ in range(num_rivers):
            # Start from high elevation (adjust for small maps)
            margin = min(5, self.width // 4, self.height // 4)
            start_x = random.randint(margin, self.width - margin)
            start_y = random.randint(margin, self.height - margin)
            
            # Find highest point nearby (adjust for small maps)
            best_elev = 0
            search_range = min(5, self.width // 2, self.height // 2)
            for dx in range(-search_range, search_range):
                for dy in range(-search_range, search_range):
                    nx, ny = start_x + dx, start_y + dy
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        if elevation_map[ny, nx] > best_elev:
                            best_elev = elevation_map[ny, nx]
                            start_x, start_y = nx, ny
            
            # Flow downhill
            river = []
            x, y = start_x, start_y
            current_elev = elevation_map[y, x]
            
            for _ in range(200):  # Max river length
                river.append((x, y))
                self.cells[(x, y)].is_water = True
                
                # Find lowest neighbor
                best_next = None
                lowest_elev = current_elev
                
                for dx, dy in [(-1,0), (1,0), (0,-1), (0,1), (-1,-1), (1,1), (-1,1), (1,-1)]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.width and 0 <= ny < self.height:
                        if elevation_map[ny, nx] < lowest_elev:
                            lowest_elev = elevation_map[ny, nx]
                            best_next = (nx, ny)
                
                if best_next is None or lowest_elev > current_elev - 0.001:
                    break  # Reached bottom or stuck
                
                x, y = best_next
                current_elev = lowest_elev
            
            if len(river) > 10:
                self.rivers.append(river)
    
    def _distribute_resources(self):
        """Distribute resources based on biome and elevation"""
        for (x, y), cell in self.cells.items():
            resources = {}
            
            # Biome-specific resources (all limited to max 20)
            if cell.biome == BiomeType.FOREST:
                resources[ResourceType.WOOD] = random.randint(10, 20)
                resources[ResourceType.FOOD] = random.randint(5, 15)
            
            elif cell.biome == BiomeType.PLAINS:
                resources[ResourceType.FOOD] = random.randint(10, 20)
                resources[ResourceType.WOOD] = random.randint(5, 15)
            
            elif cell.biome == BiomeType.MOUNTAINS:
                resources[ResourceType.STONE] = random.randint(15, 20)
                if random.random() < 0.3:
                    resources[ResourceType.IRON] = random.randint(5, 20)
                if random.random() < 0.1:
                    resources[ResourceType.DIAMOND] = random.randint(3, 10)
            
            elif cell.biome == BiomeType.HILLS:
                resources[ResourceType.STONE] = random.randint(10, 20)
                if random.random() < 0.2:
                    resources[ResourceType.IRON] = random.randint(5, 15)
            
            elif cell.biome == BiomeType.DESERT:
                resources[ResourceType.STONE] = random.randint(5, 20)
                # Rare oasis with food
                if random.random() < 0.05:
                    resources[ResourceType.FOOD] = random.randint(15, 20)
                    resources[ResourceType.WATER] = 20
            
            # Water sources
            if cell.is_water or cell.biome in [BiomeType.SWAMP, BiomeType.OCEAN]:
                resources[ResourceType.WATER] = random.randint(10, 20)
                resources[ResourceType.FOOD] = resources.get(ResourceType.FOOD, 0) + random.randint(5, 10)
            
            cell.resources = resources
    
    def _generate_paths(self):
        """Generate paths connecting resource-rich areas"""
        # Find high-value locations
        resource_hotspots = []
        for (x, y), cell in self.cells.items():
            total_value = sum(cell.resources.values())
            if total_value > 50:
                resource_hotspots.append((x, y, total_value))
        
        resource_hotspots.sort(key=lambda h: h[2], reverse=True)
        resource_hotspots = resource_hotspots[:10]  # Top 10
        
        # Connect them with paths
        for i in range(len(resource_hotspots) - 1):
            start = resource_hotspots[i][:2]
            end = resource_hotspots[i + 1][:2]
            
            path = self._create_path(start, end)
            if path:
                self.paths.append(path)
                for px, py in path:
                    if (px, py) in self.cells:
                        self.cells[(px, py)].is_path = True
    
    def _create_path(self, start: Tuple[int, int], end: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Create a path between two points"""
        path = []
        x, y = start
        ex, ey = end
        
        while (x, y) != (ex, ey):
            path.append((x, y))
            
            # Move toward end
            dx = 1 if ex > x else (-1 if ex < x else 0)
            dy = 1 if ey > y else (-1 if ey < y else 0)
            
            # Add some randomness to make path natural
            if random.random() < 0.3:
                dx, dy = random.choice([(dx, 0), (0, dy), (dx, dy)])
            
            x += dx
            y += dy
            
            # Bounds check
            x = max(0, min(self.width - 1, x))
            y = max(0, min(self.height - 1, y))
            
            if len(path) > 500:  # Prevent infinite loops
                break
        
        return path
    
    def _place_points_of_interest(self):
        """Place strategic points of interest"""
        # Village sites (near resources, on flat land)
        margin = min(2, self.width // 4, self.height // 4)
        for _ in range(min(3, max(1, self.width * self.height // 20))):
            x = random.randint(margin, self.width - margin)
            y = random.randint(margin, self.height - margin)
            
            cell = self.cells.get((x, y))
            if cell and cell.biome in [BiomeType.PLAINS, BiomeType.FOREST] and not cell.is_water:
                self.points_of_interest.append(PointOfInterest(
                    name=f"Village Site {len([p for p in self.points_of_interest if 'Village' in p.name]) + 1}",
                    position=(x, y),
                    poi_type="village_site",
                    description="A good location for a settlement",
                    resource_bonus={ResourceType.FOOD: 1.5, ResourceType.WOOD: 1.3}
                ))
        
        # Trade hubs (at path intersections)
        path_cells = {}
        for path in self.paths:
            for px, py in path:
                path_cells[(px, py)] = path_cells.get((px, py), 0) + 1
        
        intersections = [(pos, count) for pos, count in path_cells.items() if count >= 2]
        intersections.sort(key=lambda x: x[1], reverse=True)
        
        for pos, _ in intersections[:3]:
            self.points_of_interest.append(PointOfInterest(
                name="Trade Hub",
                position=pos,
                poi_type="trade_hub",
                description="A strategic location for trade",
                resource_bonus={ResourceType.FOOD: 1.2}
            ))
        
        # Caves (in mountains, high resources)
        for _ in range(min(3, max(1, self.width * self.height // 15))):
            x = random.randint(margin, self.width - margin)
            y = random.randint(margin, self.height - margin)
            
            cell = self.cells.get((x, y))
            if cell and cell.biome in [BiomeType.MOUNTAINS, BiomeType.HILLS]:
                self.points_of_interest.append(PointOfInterest(
                    name="Cave Entrance",
                    position=(x, y),
                    poi_type="cave",
                    description="A dark cave filled with minerals",
                    resource_bonus={
                        ResourceType.STONE: 2.0,
                        ResourceType.IRON: 1.8,
                        ResourceType.DIAMOND: 1.5
                    }
                ))
    
    def _calculate_danger_levels(self):
        """Calculate danger level for each cell"""
        for (x, y), cell in self.cells.items():
            danger = 0.0
            
            # Elevation-based danger
            if cell.elevation > 0.7:
                danger += 0.3  # Mountains are dangerous
            
            # Biome-based danger
            if cell.biome == BiomeType.MOUNTAINS:
                danger += 0.4
            elif cell.biome == BiomeType.SWAMP:
                danger += 0.3
            elif cell.biome == BiomeType.DESERT:
                danger += 0.2
            
            # Distance from water (dehydration risk)
            min_water_dist = 999
            for (wx, wy), wcell in self.cells.items():
                if wcell.is_water:
                    dist = abs(wx - x) + abs(wy - y)
                    min_water_dist = min(min_water_dist, dist)
            
            if min_water_dist > 20:
                danger += 0.2
            
            # High resource areas attract competition (danger)
            total_resources = sum(cell.resources.values())
            if total_resources > 80:
                danger += 0.3
            
            cell.danger_level = min(1.0, danger)
    
    def get_map_data(self) -> Dict[str, any]:
        """Get all map data as a dictionary"""
        return {
            "width": self.width,
            "height": self.height,
            "seed": self.seed,
            "cells": self.cells,
            "points_of_interest": self.points_of_interest,
            "rivers": self.rivers,
            "paths": self.paths
        }
    
    def get_cell(self, x: int, y: int) -> MapCell:
        """Get cell at position"""
        return self.cells.get((x, y))
    
    def get_nearby_resources(self, x: int, y: int, radius: int = 5) -> Dict[ResourceType, int]:
        """Get total resources within radius"""
        total_resources = {}
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                cell = self.cells.get((nx, ny))
                if cell:
                    for resource_type, amount in cell.resources.items():
                        total_resources[resource_type] = total_resources.get(resource_type, 0) + amount
        
        return total_resources
    
    def get_current_cell_resources(self, x: int, y: int) -> Dict[ResourceType, int]:
        """Get resources only at the current cell position"""
        cell = self.cells.get((x, y))
        if cell:
            return cell.resources.copy()
        return {}
    
    def get_nearest_poi(self, x: int, y: int, poi_type: str = None) -> PointOfInterest:
        """Get nearest point of interest"""
        nearest = None
        min_dist = float('inf')
        
        for poi in self.points_of_interest:
            if poi_type and poi.poi_type != poi_type:
                continue
            
            px, py = poi.position
            dist = abs(px - x) + abs(py - y)
            
            if dist < min_dist:
                min_dist = dist
                nearest = poi
        
        return nearest

