import math
from player import draw_line_3d, draw_polygon_3d
import subprocess
import threading


# ============================================================================
# HAL VOICE - TEXT TO SPEECH
# ============================================================================

def hal_speak(message, async_speak=True):
    """
    HAL speaks the message out loud using macOS 'say' command.
    
    async_speak=True: Don't block game loop (speak in background)
    async_speak=False: Wait until speaking finishes
    """
    def speak():
        try:
            # Use macOS say command
            subprocess.run(['say', message], check=True)
        except Exception as e:
            print(f"[HAL] TTS Error: {e}")
    
    if async_speak:
        # Speak in background thread so game doesn't freeze
        thread = threading.Thread(target=speak, daemon=True)
        thread.start()
    else:
        speak()


# ============================================================================
# GRID MASK - DELETION FROM INFINITE GRID
# ============================================================================

class GridMask:
    """
    Simple deletion system: The grid exists everywhere by default.
    We just mark rectangular areas as "deleted".
    Walls appear automatically at boundaries.
    """
    
    def __init__(self):
        self.deleted_pits = []      # Rectangles going DOWN
        self.deleted_columns = []   # Rectangles going UP
        self.air_state = {}
    
    def is_deleted(self, x, z, structure_type='any'):
        """Check if position (x, z) is deleted"""
        if structure_type in ['pit', 'any']:
            for min_x, max_x, min_z, max_z in self.deleted_pits:
                if min_x <= x <= max_x and min_z <= z <= max_z:
                    return True
        
        if structure_type in ['column', 'any']:
            for min_x, max_x, min_z, max_z in self.deleted_columns:
                if min_x <= x <= max_x and min_z <= z <= max_z:
                    return True
        
        return False
    
    def clear_air_volume(self, min_x, max_x, min_z, max_z, speak=False):
        """Clear air modifications"""
        volume_key = (min_x, max_x, min_z, max_z)
        self.air_state[volume_key] = {"objects": [], "properties": {}, "cleared": True}
        print(f"[GRID] Cleared air volume ({min_x:.1f}, {min_z:.1f}) to ({max_x:.1f}, {max_z:.1f})")
        
        if speak:
            hal_speak("Air volume cleared.")
    
    def reset(self):
        """Restore full grid"""
        num_pits = len(self.deleted_pits)
        num_columns = len(self.deleted_columns)
        
        self.deleted_pits.clear()
        self.deleted_columns.clear()
        self.air_state.clear()
        
        message = f"Grid restored. Cleared {num_pits} pits and {num_columns} columns."
        hal_speak(message)


# ============================================================================
# DELETION OPERATIONS
# ============================================================================

def delete_grid_pit(mask, min_x, max_x, min_z, max_z):
    """Delete volume going DOWN"""
    mask.deleted_pits.append((min_x, max_x, min_z, max_z))
    mask.clear_air_volume(min_x, max_x, min_z, max_z)
    
    # Calculate volume
    width = max_x - min_x
    depth = max_z - min_z
    height = 20  # pit depth
    volume = width * depth * height
    
    message = f"Deleted pit. Volume {volume:.1f} cubic units."
    print(f"[GRID] Deleted PIT ({min_x:.1f}, {min_z:.1f}) to ({max_x:.1f}, {max_z:.1f})")
    hal_speak(message)


def delete_grid_column(mask, min_x, max_x, min_z, max_z):
    """Delete volume going UP"""
    mask.deleted_columns.append((min_x, max_x, min_z, max_z))
    mask.clear_air_volume(min_x, max_x, min_z, max_z)
    
    # Calculate volume
    width = max_x - min_x
    depth = max_z - min_z
    height = 20  # column height
    volume = width * depth * height
    
    message = f"Deleted column. Volume {volume:.1f} cubic units."
    print(f"[GRID] Deleted COLUMN ({min_x:.1f}, {min_z:.1f}) to ({max_x:.1f}, {max_z:.1f})")
    hal_speak(message)


# Legacy compatibility
def delete_grid_circle(mask, cx, cz, r):
    pass

def delete_grid_rectangle(mask, *args):
    pass

def delete_grid_line(mask, *args):
    pass


# ============================================================================
# GRID RENDERING
# ============================================================================

def draw_grid(screen, player, mask, render_radius=50, tile_size=1.0, 
              fov=90, near=0.1, w=4480, h=2520):
    """Draw grid with automatic boundary walls"""
    
    cam_x = player.pos[0]
    cam_z = player.pos[2]
    
    EPS = 1e-6
    base_x = math.floor(cam_x / tile_size) * tile_size
    base_z = math.floor(cam_z / tile_size) * tile_size
    
    # ---------- FLOOR TILES ----------
    for xi in range(-render_radius, render_radius):
        for zi in range(-render_radius, render_radius):
            i = base_x + xi * tile_size
            j = base_z + zi * tile_size
            
            # Skip deleted tiles
            if mask.is_deleted(i + tile_size/2, j + tile_size/2):
                continue
            
            # Axis coloring
            on_x_axis = abs(i) < EPS
            on_z_axis = abs(j) < EPS
            
            if on_x_axis:
                tile_color = (255, 200, 200)
            elif on_z_axis:
                tile_color = (200, 200, 255)
            elif (xi + zi) % 2 == 0:
                tile_color = (240, 240, 240)
            else:
                tile_color = (220, 220, 220)
            
            tile_pts = [
                (i, 0.0, j),
                (i + tile_size, 0.0, j),
                (i + tile_size, 0.0, j + tile_size),
                (i, 0.0, j + tile_size)
            ]
            
            draw_polygon_3d(screen, tile_pts, player, tile_color, fov, near, w, h)
    
    # ---------- GRID LINES ----------
    for k in range(-render_radius, render_radius + 1):
        i = base_x + k * tile_size
        
        if abs(i) < EPS:
            color, thickness = (80, 80, 80), 2
        elif k % 10 == 0:
            color, thickness = (120, 120, 120), 2
        else:
            color, thickness = (180, 180, 180), 1
        
        draw_line_3d(screen, 
            (i, 0.01, base_z - render_radius * tile_size),
            (i, 0.01, base_z + render_radius * tile_size),
            player, color, thickness, fov, near, w, h)
        
        draw_line_3d(screen,
            (base_x - render_radius * tile_size, 0.01, i),
            (base_x + render_radius * tile_size, 0.01, i),
            player, color, thickness, fov, near, w, h)
    
    # ---------- BOUNDARY WALLS ----------
    draw_boundary_walls(screen, player, mask, 'pit', render_radius, 20, tile_size, fov, near, w, h)
    draw_boundary_walls(screen, player, mask, 'column', render_radius, 20, tile_size, fov, near, w, h)
    
    # ---------- AXES ----------
    draw_line_3d(screen,
        (base_x - render_radius * tile_size, 0.02, 0),
        (base_x + render_radius * tile_size, 0.02, 0),
        player, (255, 0, 0), 3, fov, near, w, h)
    
    draw_line_3d(screen,
        (0, 0.02, base_z - render_radius * tile_size),
        (0, 0.02, base_z + render_radius * tile_size),
        player, (0, 0, 255), 3, fov, near, w, h)


def draw_boundary_walls(screen, player, mask, structure_type, render_radius, height, tile_size, fov, near, w, h):
    """
    Draw walls at deletion boundaries.
    
    Strategy: Draw walls for EACH volume, but skip wall segments that are
    completely inside another deleted volume of the same type.
    """
    
    cam_x = player.pos[0]
    cam_z = player.pos[2]
    
    structures = mask.deleted_pits if structure_type == 'pit' else mask.deleted_columns
    
    for idx, (min_x, max_x, min_z, max_z) in enumerate(structures):
        # Render range check
        if abs((min_x + max_x)/2 - cam_x) > render_radius * tile_size:
            continue
        if abs((min_z + max_z)/2 - cam_z) > render_radius * tile_size:
            continue
        
        # For each face of this volume, draw it UNLESS it's completely inside another volume
        
        # FRONT FACE (at min_z)
        draw_wall_face_with_occlusion(screen, player, min_x, max_x, min_z, min_z, 
                                      height, structure_type, structures, idx, 
                                      tile_size, fov, near, w, h, 'front')
        
        # BACK FACE (at max_z)
        draw_wall_face_with_occlusion(screen, player, min_x, max_x, max_z, max_z,
                                      height, structure_type, structures, idx,
                                      tile_size, fov, near, w, h, 'back')
        
        # LEFT FACE (at min_x)
        draw_wall_face_with_occlusion(screen, player, min_x, min_x, min_z, max_z,
                                      height, structure_type, structures, idx,
                                      tile_size, fov, near, w, h, 'left')
        
        # RIGHT FACE (at max_x)
        draw_wall_face_with_occlusion(screen, player, max_x, max_x, min_z, max_z,
                                      height, structure_type, structures, idx,
                                      tile_size, fov, near, w, h, 'right')


def draw_wall_face_with_occlusion(screen, player, x_start, x_end, z_start, z_end,
                                   height, structure_type, all_structures, current_idx,
                                   tile_size, fov, near, w, h, face):
    """
    Draw a wall face, but check each tile to see if it's inside another deleted volume.
    Only draw tiles that face non-deleted space.
    """
    
    if face in ['front', 'back']:
        width = x_end - x_start
        num_tiles_x = int(width / tile_size) + 1
        num_tiles_y = int(height / tile_size) + 1
        z_pos = z_start
        
        for tx in range(num_tiles_x):
            for ty in range(num_tiles_y):
                x1 = x_start + tx * tile_size
                x2 = min(x1 + tile_size, x_end)
                tile_center_x = (x1 + x2) / 2
                
                # Check if the space just outside this tile is deleted
                if face == 'front':
                    check_z = z_pos - 0.1
                else:  # back
                    check_z = z_pos + 0.1
                
                # If space outside is deleted, don't draw this tile
                is_outside_deleted = False
                for other_idx, (other_min_x, other_max_x, other_min_z, other_max_z) in enumerate(all_structures):
                    if other_min_x <= tile_center_x <= other_max_x and other_min_z <= check_z <= other_max_z:
                        is_outside_deleted = True
                        break
                
                if is_outside_deleted:
                    continue  # Skip this tile - it faces another deleted volume
                
                # Draw the tile
                if structure_type == 'pit':
                    y1 = -(ty * tile_size)
                    y2 = -((ty + 1) * tile_size)
                else:
                    y1 = ty * tile_size
                    y2 = min(y1 + tile_size, height)
                
                color = (200, 200, 200) if (tx + ty) % 2 == 0 else (180, 180, 180)
                pts = [(x1, y1, z_pos), (x2, y1, z_pos), (x2, y2, z_pos), (x1, y2, z_pos)]
                draw_polygon_3d(screen, pts, player, color, fov, near, w, h)
    
    else:  # left or right
        depth = z_end - z_start
        num_tiles_z = int(depth / tile_size) + 1
        num_tiles_y = int(height / tile_size) + 1
        x_pos = x_start
        
        for tz in range(num_tiles_z):
            for ty in range(num_tiles_y):
                z1 = z_start + tz * tile_size
                z2 = min(z1 + tile_size, z_end)
                tile_center_z = (z1 + z2) / 2
                
                # Check if the space just outside this tile is deleted
                if face == 'left':
                    check_x = x_pos - 0.1
                else:  # right
                    check_x = x_pos + 0.1
                
                # If space outside is deleted, don't draw this tile
                is_outside_deleted = False
                for other_idx, (other_min_x, other_max_x, other_min_z, other_max_z) in enumerate(all_structures):
                    if other_min_x <= check_x <= other_max_x and other_min_z <= tile_center_z <= other_max_z:
                        is_outside_deleted = True
                        break
                
                if is_outside_deleted:
                    continue  # Skip this tile - it faces another deleted volume
                
                # Draw the tile
                if structure_type == 'pit':
                    y1 = -(ty * tile_size)
                    y2 = -((ty + 1) * tile_size)
                else:
                    y1 = ty * tile_size
                    y2 = min(y1 + tile_size, height)
                
                color = (200, 200, 200) if (tz + ty) % 2 == 0 else (180, 180, 180)
                pts = [(x_pos, y1, z1), (x_pos, y1, z2), (x_pos, y2, z2), (x_pos, y2, z1)]
                draw_polygon_3d(screen, pts, player, color, fov, near, w, h)




# ============================================================================
# METRICS
# ============================================================================

def compute_grid_stability(mask, sample_radius=10, tile_size=1.0):
    """Percentage of visible grid"""
    total = (2 * sample_radius) ** 2
    visible = sum(1 for xi in range(-sample_radius, sample_radius) 
                  for zi in range(-sample_radius, sample_radius)
                  if not mask.is_deleted(xi * tile_size, zi * tile_size))
    return visible / total if total > 0 else 0.0


def announce_grid_status(mask):
    """HAL announces current grid status"""
    stability = compute_grid_stability(mask) * 100
    num_pits = len(mask.deleted_pits)
    num_columns = len(mask.deleted_columns)
    
    message = f"Grid stability: {stability:.1f} percent. {num_pits} pits, {num_columns} columns active."
    hal_speak(message)


def compute_grid_entropy(mask, sample_radius=10, tile_size=1.0):
    """Pattern complexity"""
    edges = 0
    total = 0
    
    for xi in range(-sample_radius, sample_radius - 1):
        for zi in range(-sample_radius, sample_radius - 1):
            x, z = xi * tile_size, zi * tile_size
            
            curr = not mask.is_deleted(x, z)
            right = not mask.is_deleted(x + tile_size, z)
            down = not mask.is_deleted(x, z + tile_size)
            
            if curr != right:
                edges += 1
            if curr != down:
                edges += 1
            total += 2
    
    return edges / total if total > 0 else 0.0
