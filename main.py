import pygame
import math
import sys

from player import (
    Player, 
    apply_gravity, 
    handle_jump, 
    update_crouch,
    apply_movement,
    update_head_bob,
    handle_mouse_look,
    generate_player_footstep_sound,
    generate_jump_sound,
    generate_land_sound,
    FootstepController
)

from grid import (
    GridMask,
    draw_grid,
    delete_grid_pit,
    delete_grid_column,
    delete_grid_rectangle,
    delete_grid_line,
    compute_grid_stability,
    compute_grid_entropy,
    announce_grid_status
)


# ============================================================================
# WINDOW & DISPLAY
# ============================================================================

pygame.init()
W, H = 4480, 2520
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
pygame.display.set_caption("HAL Grid Engine")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)

# Rendering constants
FOV = 90
NEAR = 0.1
FAR = 100


# ============================================================================
# AUDIO INITIALIZATION
# ============================================================================

SAMPLE_RATE = 22050
AUDIO_BUFFER_SIZE = 2048

print("Initializing audio...")
pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, AUDIO_BUFFER_SIZE)
pygame.mixer.init()

print("Generating sounds...")
footstep_sound = generate_player_footstep_sound(SAMPLE_RATE)
jump_sound = generate_jump_sound(SAMPLE_RATE)
land_sound = generate_land_sound(SAMPLE_RATE)
print("Sounds ready!")


# ============================================================================
# GAME STATE
# ============================================================================

player = Player(start_pos=[0, 1.6, 0])
grid_mask = GridMask()
footstep_controller = FootstepController()

# FPS tracking
fps_values = []
FPS_SAMPLE_SIZE = 30

# Mouse control
mouse_grabbed = True
pygame.mouse.set_visible(False)
pygame.event.set_grab(True)


# ============================================================================
# DEBUG GRID OPERATIONS (TESTING DESTRUCTIVE FUNCTIONS)
# ============================================================================

# Uncomment these to test destructive grid operations:

# delete_grid_circle(grid_mask, 5, 5, 3)              # Abyss hole at (5, 5) - floor only
# delete_grid_column(grid_mask, -10, -5, 2, 8)        # Infinite column void
# delete_grid_line(grid_mask, "x", 0, 0.5)            # Cut along Z-axis


# ============================================================================
# MAIN LOOP
# ============================================================================

running = True

while running:
    dt = clock.tick(60) / 1000.0
    
    # Track FPS
    current_fps = clock.get_fps()
    fps_values.append(current_fps)
    if len(fps_values) > FPS_SAMPLE_SIZE:
        fps_values.pop(0)
    avg_fps = sum(fps_values) / len(fps_values) if fps_values else 0
    
    # ========================================================================
    # EVENT HANDLING
    # ========================================================================
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            
            # Grid destruction testing
            if event.key == pygame.K_1:
                # Create RECTANGULAR PIT - walls going DOWN
                delete_grid_pit(grid_mask, 
                    player.pos[0] - 3, player.pos[0] + 3,
                    player.pos[2] - 3, player.pos[2] + 3)
            if event.key == pygame.K_2:
                # Create INFINITE COLUMN - walls going UP
                delete_grid_column(grid_mask, 
                    player.pos[0] - 3, player.pos[0] + 3,
                    player.pos[2] - 3, player.pos[2] + 3)
            if event.key == pygame.K_0:
                grid_mask.reset()
                print("[GRID] Mask reset - full grid restored")
        
        if event.type == pygame.MOUSEMOTION and mouse_grabbed:
            dx, dy = event.rel
            handle_mouse_look(player, dx, dy)
    
    # ========================================================================
    # INPUT STATE
    # ========================================================================
    
    keys = pygame.key.get_pressed()
    
    move_forward = keys[pygame.K_w] or keys[pygame.K_UP]
    move_back = keys[pygame.K_s] or keys[pygame.K_DOWN]
    move_left = keys[pygame.K_a]
    move_right = keys[pygame.K_d]
    is_running = keys[pygame.K_LSHIFT]
    is_crouching = keys[pygame.K_LCTRL]
    should_jump = keys[pygame.K_SPACE]
    
    # ========================================================================
    # PLAYER PHYSICS
    # ========================================================================
    
    # Jumping
    if handle_jump(player, should_jump):
        jump_sound.play()
    
    # Gravity
    just_landed = apply_gravity(player, dt)
    if just_landed and not player.was_grounded:
        land_sound.play()
    
    player.was_grounded = player.is_grounded
    
    # Crouching
    update_crouch(player, is_crouching, dt)
    
    # Movement
    is_moving = apply_movement(
        player, 
        move_forward, move_back, move_left, move_right, 
        is_running, 
        dt
    )
    
    # Head bob
    update_head_bob(player, is_moving, is_running, dt)
    
    # Footsteps
    footstep_controller.update(player, is_moving, footstep_sound)
    
    # ========================================================================
    # RENDERING
    # ========================================================================
    
    screen.fill((200, 220, 240))  # Sky color
    
    # Draw grid with mask applied
    draw_grid(screen, player, grid_mask, 
              render_radius=50, tile_size=1.0,
              fov=FOV, near=NEAR, w=W, h=H)
    
    # Crosshair
    pygame.draw.circle(screen, (0, 0, 0), (W // 2, H // 2), 3, 1)
    pygame.draw.circle(screen, (255, 0, 0), (W // 2, H // 2), 1)
    
    # ========================================================================
    # UI / HUD
    # ========================================================================
    
    # FPS
    fps_text = font.render(f"FPS: {avg_fps:.1f}", True, (0, 0, 0))
    screen.blit(fps_text, (10, 10))
    
    # Position
    pos_text = font.render(
        f"Position: ({player.pos[0]:.1f}, {player.pos[1]:.1f}, {player.pos[2]:.1f})", 
        True, (0, 0, 0)
    )
    screen.blit(pos_text, (10, 40))
    
    # Rotation
    rot_text = font.render(
        f"Rotation: Yaw={math.degrees(player.rot[0]):.1f}° Pitch={math.degrees(player.rot[1]):.1f}°",
        True, (0, 0, 0)
    )
    screen.blit(rot_text, (10, 70))
    
    # Status
    status = "GROUNDED" if player.is_grounded else "AIRBORNE"
    status_text = font.render(
        f"Status: {status}", 
        True, (0, 150, 0) if player.is_grounded else (150, 0, 0)
    )
    screen.blit(status_text, (10, 100))
    
    # Grid metrics (HAL observation data)
    stability = compute_grid_stability(grid_mask, sample_radius=10)
    entropy = compute_grid_entropy(grid_mask, sample_radius=10)
    
    stability_text = font.render(f"Grid Stability: {stability:.2%}", True, (0, 0, 0))
    screen.blit(stability_text, (10, 130))
    
    entropy_text = font.render(f"Grid Entropy: {entropy:.3f}", True, (0, 0, 0))
    screen.blit(entropy_text, (10, 160))
    
    # Help text
    help_text = font.render(
        "WASD: Move | Shift: Run | Ctrl: Crouch | Space: Jump | 1: Pit (Down) | 2: Column (Up) | 0: Reset | ESC: Exit", 
        True, (0, 0, 0)
    )
    screen.blit(help_text, (10, H - 30))
    
    pygame.display.flip()


# ============================================================================
# SHUTDOWN
# ============================================================================

pygame.quit()
sys.exit()
