import pygame
import math
import sys
import numpy as np

pygame.init()
W, H = 4480, 2520
screen = pygame.display.set_mode((W, H), pygame.FULLSCREEN)
pygame.display.set_caption("3D Grid Template")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 24)

# Audio settings
SAMPLE_RATE = 22050
AUDIO_BUFFER_SIZE = 2048

# Player
player_pos = [0, 1.6, 0]  # x, y, z (y is height)
player_rot = [0, 0]  # yaw, pitch
y_velocity = 0  # Separate velocity for jumping
SPEED = 5
RUN_MULT = 1.8
CROUCH_SPEED = 0.5
JUMP_STRENGTH = 50  # From your Backrooms code
GRAVITY = 300  # From your Backrooms code
is_grounded = True
was_grounded = True
is_crouching = False
head_bob = 0
NORMAL_HEIGHT = 1.6
CROUCH_HEIGHT = 1.0

# Footstep tracking
last_footstep_phase = 0

# FPS tracking
fps_values = []
FPS_SAMPLE_SIZE = 30

FOV = 90
NEAR = 0.1
FAR = 100

# Grid settings
GRID_SIZE = float('inf')
GRID_SPACING = float('inf')


# Sound generation functions
def generate_player_footstep_sound():
    """Generate player's footstep sound."""
    duration = 0.35
    samples = int(SAMPLE_RATE * duration)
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


def generate_jump_sound():
    """Generate jump sound."""
    duration = 0.2
    samples = int(SAMPLE_RATE * duration)
    t = np.linspace(0, duration, samples, False)

    whoosh = np.exp(-t * 10) * np.sin(2 * np.pi * 200 * t)
    whoosh += np.exp(-t * 8) * np.sin(2 * np.pi * 150 * t) * 0.5

    noise = np.random.normal(0, 0.1, samples) * np.exp(-t * 5)

    sound = whoosh + noise * 0.3
    sound = sound / np.max(np.abs(sound)) * 0.4

    audio = np.array(sound * 32767, dtype=np.int16)
    stereo_audio = np.column_stack((audio, audio))

    return pygame.sndarray.make_sound(stereo_audio)


def generate_land_sound():
    """Generate landing sound."""
    duration = 0.3
    samples = int(SAMPLE_RATE * duration)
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


def project(x, y, z):
    """Project 3D point to 2D screen"""
    if z <= NEAR:
        return None
    fov_rad = math.radians(FOV)
    f = 1 / math.tan(fov_rad / 2)
    aspect = W / H

    screen_x = (x * f / (z * aspect)) * (W / 2) + W / 2
    screen_y = (-y * f / z) * (H / 2) + H / 2
    return (int(screen_x), int(screen_y), z)


def rotate_point(x, y, z, yaw, pitch):
    """Rotate point around player"""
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


def draw_line_3d(screen, p1, p2, color, thickness=1):
    """Draw a line between two 3D points"""
    x1 = p1[0] - player_pos[0]
    y1 = p1[1] - player_pos[1] + math.sin(head_bob) * 0.05
    z1 = p1[2] - player_pos[2]

    x2 = p2[0] - player_pos[0]
    y2 = p2[1] - player_pos[1] + math.sin(head_bob) * 0.05
    z2 = p2[2] - player_pos[2]

    x1, y1, z1 = rotate_point(x1, y1, z1, player_rot[0], player_rot[1])
    x2, y2, z2 = rotate_point(x2, y2, z2, player_rot[0], player_rot[1])

    proj1 = project(x1, y1, z1)
    proj2 = project(x2, y2, z2)

    if proj1 and proj2:
        pygame.draw.line(screen, color, (proj1[0], proj1[1]), (proj2[0], proj2[1]), thickness)


def draw_polygon_3d(screen, world_points, color):
    """Draw a filled polygon in 3D"""
    cam_pts = []
    for p in world_points:
        x = p[0] - player_pos[0]
        y = p[1] - player_pos[1] + math.sin(head_bob) * 0.05
        z = p[2] - player_pos[2]

        x, y, z = rotate_point(x, y, z, player_rot[0], player_rot[1])
        cam_pts.append((x, y, z))

    # Check if all behind camera
    if all(p[2] <= NEAR for p in cam_pts):
        return

    # Project points
    screen_pts = []
    for p in cam_pts:
        proj = project(p[0], p[1], p[2])
        if proj:
            screen_pts.append((proj[0], proj[1]))

    # Draw polygon if we have enough points
    if len(screen_pts) >= 3:
        try:
            pygame.draw.polygon(screen, color, screen_pts)
        except:
            pass

def draw_grid(render_radius=50):
    """Draw a local, infinite-safe coordinate grid"""

    import math

    # Camera / player as observer
    cam_x = player_pos[0]
    cam_z = player_pos[2]

    # Tile size (fallback if infinite)
    tile_size = float(GRID_SPACING) if not math.isinf(GRID_SPACING) else 1.0
    EPS = 1e-6

    # Snap grid to camera to prevent jitter
    base_x = math.floor(cam_x / tile_size) * tile_size
    base_z = math.floor(cam_z / tile_size) * tile_size

    # ---------- FLOOR TILES ----------
    for xi in range(-render_radius, render_radius):
        for zi in range(-render_radius, render_radius):
            i = base_x + xi * tile_size
            j = base_z + zi * tile_size

            on_x_axis = abs(i) < EPS
            on_z_axis = abs(j) < EPS

            if on_x_axis:
                tile_color = (255, 200, 200)  # X axis
            elif on_z_axis:
                tile_color = (200, 200, 255)  # Z axis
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

            draw_polygon_3d(screen, tile_pts, tile_color)

    # ---------- GRID LINES ----------
    for k in range(-render_radius, render_radius + 1):
        i = base_x + k * tile_size

        if abs(i) < EPS:
            color = (80, 80, 80)
            thickness = 2
        elif k % 10 == 0:
            color = (120, 120, 120)
            thickness = 2
        else:
            color = (180, 180, 180)
            thickness = 1

        draw_line_3d(
            screen,
            (i, 0.01, base_z - render_radius * tile_size),
            (i, 0.01, base_z + render_radius * tile_size),
            color,
            thickness
        )

        draw_line_3d(
            screen,
            (base_x - render_radius * tile_size, 0.01, i),
            (base_x + render_radius * tile_size, 0.01, i),
            color,
            thickness
        )

    # ---------- LOCAL AXES ----------
    draw_line_3d(
        screen,
        (base_x - render_radius * tile_size, 0.02, 0),
        (base_x + render_radius * tile_size, 0.02, 0),
        (255, 0, 0), 3
    )

    draw_line_3d(
        screen,
        (0, 0.02, base_z - render_radius * tile_size),
        (0, 0.02, base_z + render_radius * tile_size),
        (0, 0, 255), 3
    )





def update_player_footsteps(dt, footstep_sound, is_moving):
    """Play footsteps synced to walking animation."""
    global last_footstep_phase

    if is_moving and is_grounded:
        current_phase = head_bob % 1.0
        # Trigger footstep at both 0.0 and 0.5 phases
        if ((last_footstep_phase > 0.5 and current_phase < 0.5) or
                (last_footstep_phase > current_phase and current_phase < 0.1)):
            footstep_sound.play()
        last_footstep_phase = current_phase
    else:
        last_footstep_phase = 0


# Initialize audio
print("Initializing audio...")
pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, AUDIO_BUFFER_SIZE)
pygame.mixer.init()

print("Generating sounds...")
footstep_sound = generate_player_footstep_sound()
jump_sound = generate_jump_sound()
land_sound = generate_land_sound()
print("Sounds ready!")

running = True
mouse_grabbed = True
pygame.mouse.set_visible(False)
pygame.event.set_grab(True)

while running:
    dt = clock.tick(60) / 1000.0

    # Track FPS
    current_fps = clock.get_fps()
    fps_values.append(current_fps)
    if len(fps_values) > FPS_SAMPLE_SIZE:
        fps_values.pop(0)
    avg_fps = sum(fps_values) / len(fps_values) if fps_values else 0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

        if event.type == pygame.MOUSEMOTION and mouse_grabbed:
            dx, dy = event.rel
            player_rot[0] += dx * 0.002
            player_rot[1] -= dy * 0.002
            player_rot[1] = max(-math.pi / 2, min(math.pi / 2, player_rot[1]))

    # Movement
    keys = pygame.key.get_pressed()

    # Jumping - FLIPPED: positive velocity = going up
    if keys[pygame.K_SPACE] and is_grounded:
        y_velocity = JUMP_STRENGTH  # POSITIVE to go up
        is_grounded = False
        jump_sound.play()

    # Apply gravity when not grounded
    if not is_grounded:
        y_velocity -= GRAVITY * dt  # SUBTRACT gravity (makes velocity go negative = falling)
        player_pos[1] += y_velocity * dt  # POSITIVE velocity = going up (increasing Y)

        # Check if we hit the ground
        target_height = CROUCH_HEIGHT if is_crouching else NORMAL_HEIGHT
        if player_pos[1] <= target_height:  # LESS THAN = hit ground
            player_pos[1] = target_height
            y_velocity = 0
            is_grounded = True

            # Play landing sound if just landed
            if not was_grounded:
                land_sound.play()

    was_grounded = is_grounded

    # Crouching - smooth transition
    target_height = CROUCH_HEIGHT if keys[pygame.K_LCTRL] else NORMAL_HEIGHT
    is_crouching = keys[pygame.K_LCTRL]

    if is_grounded:
        player_pos[1] += (target_height - player_pos[1]) * 10 * dt

    # Movement speed
    speed = SPEED * dt
    if keys[pygame.K_LSHIFT] and not is_crouching:
        speed *= RUN_MULT
    if is_crouching:
        speed *= CROUCH_SPEED

    # Calculate movement direction
    cy = math.cos(player_rot[0])
    sy = math.sin(player_rot[0])

    is_moving = False

    # WASD movement
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        player_pos[0] += sy * speed
        player_pos[2] += cy * speed
        is_moving = True
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        player_pos[0] -= sy * speed
        player_pos[2] -= cy * speed
        is_moving = True
    if keys[pygame.K_a]:
        player_pos[0] -= cy * speed
        player_pos[2] += sy * speed
        is_moving = True
    if keys[pygame.K_d]:
        player_pos[0] += cy * speed
        player_pos[2] -= sy * speed
        is_moving = True

    # Head bob
    if is_moving and is_grounded:
        head_bob += dt * 8 if keys[pygame.K_LSHIFT] else dt * 5

    # Update footsteps
    update_player_footsteps(dt, footstep_sound, is_moving)

    # Render
    screen.fill((200, 220, 240))  # Sky color

    # Draw grid
    draw_grid()


    # Crosshair
    pygame.draw.circle(screen, (0, 0, 0), (W // 2, H // 2), 3, 1)
    pygame.draw.circle(screen, (255, 0, 0), (W // 2, H // 2), 1)

    # UI - FPS at the top
    fps_text = font.render(f"FPS: {avg_fps:.1f}", True, (0, 0, 0))
    screen.blit(fps_text, (10, 10))

    pos_text = font.render(f"Position: ({player_pos[0]:.1f}, {player_pos[1]:.1f}, {player_pos[2]:.1f})", True,
                           (0, 0, 0))
    screen.blit(pos_text, (10, 40))

    rot_text = font.render(f"Rotation: Yaw={math.degrees(player_rot[0]):.1f}° Pitch={math.degrees(player_rot[1]):.1f}°",
                           True, (0, 0, 0))
    screen.blit(rot_text, (10, 70))

    status = "GROUNDED" if is_grounded else "AIRBORNE"
    status_text = font.render(f"Status: {status}", True, (0, 150, 0) if is_grounded else (150, 0, 0))
    screen.blit(status_text, (10, 100))

    help_text = font.render("WASD: Move | Shift: Run | Ctrl: Crouch | Space: Jump | ESC: Exit", True, (0, 0, 0))
    screen.blit(help_text, (10, H - 30))

    pygame.display.flip()

pygame.quit()
sys.exit()