"""
Utility functions for shelter geometry and protection calculations.
"""

from typing import List, Tuple


def point_in_polygon(point: Tuple[int, int], polygon: List[Tuple[int, int]]) -> bool:
    """
    Check if a point is inside a polygon using ray casting algorithm.
    
    Args:
        point: (x, y) coordinates of the point
        polygon: List of (x, y) vertices defining the polygon
    
    Returns:
        True if point is inside polygon, False otherwise
    """
    if len(polygon) < 3:
        return False
    
    x, y = point
    n = len(polygon)
    inside = False
    
    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        
        if y > min(p1y, p2y):
            if y <= max(p1y, p2y):
                if x <= max(p1x, p2x):
                    if p1y != p2y:
                        xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or x <= xinters:
                        inside = not inside
        
        p1x, p1y = p2x, p2y
    
    return inside


def point_in_rectangle(point: Tuple[int, int], top_left: Tuple[int, int], width: int, height: int) -> bool:
    """
    Fast check if point is inside a rectangle.
    
    Args:
        point: (x, y) coordinates
        top_left: Top-left corner of rectangle
        width: Rectangle width
        height: Rectangle height
    
    Returns:
        True if point is inside rectangle
    """
    x, y = point
    tx, ty = top_left
    
    return tx <= x < tx + width and ty <= y < ty + height


def get_effective_protection(agent_position: Tuple[int, int], 
                            shelter_bounds: List[Tuple[int, int]], 
                            base_protection: float) -> float:
    """
    Get effective protection value based on whether agent is inside shelter.
    
    Args:
        agent_position: Current position of agent
        shelter_bounds: Polygon vertices of shelter
        base_protection: Base protection value when inside shelter
    
    Returns:
        Protection value (base_protection if inside, 0.0 if outside)
    """
    if not shelter_bounds or len(shelter_bounds) < 3:
        return 0.0
    
    if point_in_polygon(agent_position, shelter_bounds):
        return base_protection
    else:
        return 0.0


def get_shelter_info(agent_position: Tuple[int, int],
                     shelter_bounds: List[Tuple[int, int]],
                     shelter_area: int,
                     shelter_material: str,
                     base_protection: float) -> dict:
    """
    Get complete shelter information for an agent.
    
    Returns:
        Dictionary with shelter status
    """
    inside = point_in_polygon(agent_position, shelter_bounds) if shelter_bounds else False
    effective_protection = base_protection if inside else 0.0
    
    return {
        "has_shelter": shelter_area > 0,
        "inside_shelter": inside,
        "area": shelter_area,
        "material": shelter_material,
        "base_protection": base_protection,
        "effective_protection": effective_protection,
        "bounds": shelter_bounds
    }

