import pygame
import math
import numpy as np


# ============================================================================
# PLAYER STATE CLASS
# ============================================================================

class Player:
    """Player state container - position, rotation, physics"""
    
    def __init__(self, start_pos=[0, 1.6, 0]):
        self.pos = list(start_pos)  # [x, y, z]
        self.rot = [0, 0]  # [yaw, pitch]
        self.y_velocity = 0
        self.is_grounded = True
        self.was_grounded = True
        self.is_crouching = False
        self.head_bob = 0
        
        # Constants
        self.NORMAL_HEIGHT = 1.6
        self.CROUCH_HEIGHT = 1.0
        self.SPEED = 5
        self.RUN_MULT = 1.8
        self.CROUCH_SPEED = 0.5
        self.JUMP_STRENGTH = 50
        self.GRAVITY = 300


# ============================================================================
# 3D PROJECTION & ROTATION MATH
# ============================================================================

def project(x, y, z, fov=90, near=0.1, w=4480, h=2520):
    """Project 3D point to 2D screen coordinates"""
    if z <= near:
        return None
    
    fov_rad = math.radians(fov)
    f = 1 / math.tan(fov_rad / 2)
    aspect = w / h
    
    screen_x = (x * f / (z * aspect)) * (w / 2) + w / 2
    screen_y = (-y * f / z) * (h / 2) + h / 2
    return (int(screen_x), int(screen_y), z)


def rotate_point(x, y, z, yaw, pitch):
    """Rotate point around camera (yaw then pitch)"""
    # Yaw rotation first
    cy = math.cos(yaw)
    sy = math.sin(yaw)
    x1 = x * cy - z * sy
    z1 = x * sy + z * cy
    
    # Pitch rotation
    cp = math.cos(pitch)
    sp = math.sin(pitch)
    y2 = y * cp - z1 * sp
    z2 = y * sp + z1 * cp
    
    return x1, y2, z2


# ============================================================================
# 3D RENDERING HELPERS
# ============================================================================

def draw_line_3d(screen, p1, p2, player, color, thickness=1, fov=90, near=0.1, w=4480, h=2520):
    """Draw a line between two 3D world points"""
    # Transform to camera space
    x1 = p1[0] - player.pos[0]
    y1 = p1[1] - player.pos[1] + math.sin(player.head_bob) * 0.05
    z1 = p1[2] - player.pos[2]
    
    x2 = p2[0] - player.pos[0]
    y2 = p2[1] - player.pos[1] + math.sin(player.head_bob) * 0.05
    z2 = p2[2] - player.pos[2]
    
    # Rotate
    x1, y1, z1 = rotate_point(x1, y1, z1, player.rot[0], player.rot[1])
    x2, y2, z2 = rotate_point(x2, y2, z2, player.rot[0], player.rot[1])
    
    # Project
    proj1 = project(x1, y1, z1, fov, near, w, h)
    proj2 = project(x2, y2, z2, fov, near, w, h)
    
    if proj1 and proj2:
        pygame.draw.line(screen, color, (proj1[0], proj1[1]), (proj2[0], proj2[1]), thickness)


def draw_polygon_3d(screen, world_points, player, color, fov=90, near=0.1, w=4480, h=2520):
    """Draw a filled polygon in 3D"""
    cam_pts = []
    for p in world_points:
        x = p[0] - player.pos[0]
        y = p[1] - player.pos[1] + math.sin(player.head_bob) * 0.05
        z = p[2] - player.pos[2]
        
        x, y, z = rotate_point(x, y, z, player.rot[0], player.rot[1])
        cam_pts.append((x, y, z))
    
    # Check if all behind camera
    if all(p[2] <= near for p in cam_pts):
        return
    
    # Project points
    screen_pts = []
    for p in cam_pts:
        proj = project(p[0], p[1], p[2], fov, near, w, h)
        if proj:
            screen_pts.append((proj[0], proj[1]))
    
    # Draw polygon if we have enough points
    if len(screen_pts) >= 3:
        try:
            pygame.draw.polygon(screen, color, screen_pts)
        except:
            pass


# ============================================================================
# PLAYER PHYSICS & MOVEMENT
# ============================================================================

def apply_gravity(player, dt):
    """Apply gravity to player when not grounded"""
    if not player.is_grounded:
        player.y_velocity -= player.GRAVITY * dt
        player.pos[1] += player.y_velocity * dt
        
        # Check ground collision
        target_height = player.CROUCH_HEIGHT if player.is_crouching else player.NORMAL_HEIGHT
        if player.pos[1] <= target_height:
            player.pos[1] = target_height
            player.y_velocity = 0
            player.is_grounded = True
            return True  # Signal landing
    return False


def handle_jump(player, should_jump):
    """Trigger jump if grounded"""
    if should_jump and player.is_grounded:
        player.y_velocity = player.JUMP_STRENGTH
        player.is_grounded = False
        return True  # Signal jump started
    return False


def update_crouch(player, is_crouching, dt):
    """Smooth crouch transition"""
    player.is_crouching = is_crouching
    target_height = player.CROUCH_HEIGHT if is_crouching else player.NORMAL_HEIGHT
    
    if player.is_grounded:
        player.pos[1] += (target_height - player.pos[1]) * 10 * dt


def apply_movement(player, move_forward, move_back, move_left, move_right, is_running, dt):
    """Apply WASD movement to player position"""
    speed = player.SPEED * dt
    
    if is_running and not player.is_crouching:
        speed *= player.RUN_MULT
    if player.is_crouching:
        speed *= player.CROUCH_SPEED
    
    # Movement vectors
    cy = math.cos(player.rot[0])
    sy = math.sin(player.rot[0])
    
    is_moving = False
    
    if move_forward:
        player.pos[0] += sy * speed
        player.pos[2] += cy * speed
        is_moving = True
    if move_back:
        player.pos[0] -= sy * speed
        player.pos[2] -= cy * speed
        is_moving = True
    if move_left:
        player.pos[0] -= cy * speed
        player.pos[2] += sy * speed
        is_moving = True
    if move_right:
        player.pos[0] += cy * speed
        player.pos[2] -= sy * speed
        is_moving = True
    
    return is_moving


def update_head_bob(player, is_moving, is_running, dt):
    """Update head bob animation"""
    if is_moving and player.is_grounded:
        player.head_bob += dt * 8 if is_running else dt * 5


def handle_mouse_look(player, dx, dy, sensitivity=0.002):
    """Update player rotation from mouse movement"""
    player.rot[0] += dx * sensitivity
    player.rot[1] -= dy * sensitivity
    player.rot[1] = max(-math.pi / 2, min(math.pi / 2, player.rot[1]))


# ============================================================================
# AUDIO GENERATION
# ============================================================================

def generate_player_footstep_sound(sample_rate=22050):
    """Generate player's footstep sound."""
    duration = 0.35
    samples = int(sample_rate * duration)
    t = np.linspace(0, duration, samples, False)
    
    impact = np.exp(-t * 25) * np.sin(2 * np.pi * 90 * t)
    impact += np.exp(-t * 20) * np.sin(2 * np.pi * 140 * t) * 0.7
    impact += np.exp(-t * 18) * np.sin(2 * np.pi * 60 * t) * 0.5
    impact += np.exp(-t * 30) * np.sin(2 * np.pi * 200 * t) * 0.4
    
    reverb = np.exp(-t * 6) * np.random.normal(0, 0.12, samples)
    thump = np.exp(-t * 15) * np.sin(2 * np.pi * 40 * t) * 0.6
    
    sound = impact + reverb * 0.35 + thump
    sound = sound / np.max(np.abs(sound)) * 0.85
    
    audio = np.array(sound * 32767, dtype=np.int16)
    stereo_audio = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo_audio)


def generate_jump_sound(sample_rate=22050):
    """Generate jump sound."""
    duration = 0.2
    samples = int(sample_rate * duration)
    t = np.linspace(0, duration, samples, False)
    
    whoosh = np.exp(-t * 10) * np.sin(2 * np.pi * 200 * t)
    whoosh += np.exp(-t * 8) * np.sin(2 * np.pi * 150 * t) * 0.5
    
    noise = np.random.normal(0, 0.1, samples) * np.exp(-t * 5)
    
    sound = whoosh + noise * 0.3
    sound = sound / np.max(np.abs(sound)) * 0.4
    
    audio = np.array(sound * 32767, dtype=np.int16)
    stereo_audio = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo_audio)


def generate_land_sound(sample_rate=22050):
    """Generate landing sound."""
    duration = 0.3
    samples = int(sample_rate * duration)
    t = np.linspace(0, duration, samples, False)
    
    impact = np.exp(-t * 30) * np.sin(2 * np.pi * 70 * t)
    impact += np.exp(-t * 25) * np.sin(2 * np.pi * 110 * t) * 0.7
    impact += np.exp(-t * 20) * np.sin(2 * np.pi * 50 * t) * 0.5
    
    reverb = np.exp(-t * 6) * np.random.normal(0, 0.1, samples)
    
    sound = impact + reverb * 0.3
    sound = sound / np.max(np.abs(sound)) * 0.6
    
    audio = np.array(sound * 32767, dtype=np.int16)
    stereo_audio = np.column_stack((audio, audio))
    
    return pygame.sndarray.make_sound(stereo_audio)


# ============================================================================
# FOOTSTEP SYSTEM
# ============================================================================

class FootstepController:
    """Manages footstep sound timing based on head bob phase"""
    
    def __init__(self):
        self.last_phase = 0
    
    def update(self, player, is_moving, footstep_sound):
        """Play footsteps synced to walking animation"""
        if is_moving and player.is_grounded:
            current_phase = player.head_bob % 1.0
            
            # Trigger footstep at both 0.0 and 0.5 phases
            if ((self.last_phase > 0.5 and current_phase < 0.5) or
                (self.last_phase > current_phase and current_phase < 0.1)):
                footstep_sound.play()
            
            self.last_phase = current_phase
        else:
            self.last_phase = 0
