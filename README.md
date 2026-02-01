# HAL Grid Engine - 3D Procedural Deletion System

A modular 3D grid engine built in Python/Pygame with **deletion-based spatial control** designed for HAL AI environment management.

---

## 🎯 Project Vision

Build an AI agent (HAL) that acts as an **environment controller** over a procedural 3D grid world. The AI learns through procedural training to manage grid stability using **destructive operations only** - carving away from an infinite solid rather than spawning objects.

### Core Philosophy: Deletion from Infinite Grid

Think of it like **sculpting** - the grid exists everywhere by default, and you carve away rectangular volumes. Walls appear automatically at the boundaries between deleted and non-deleted space. No complex object management, no spawning, no merge conflicts - just simple geometric deletion.

---

## 📦 System Architecture

### **File Structure**
```
hal_engine/
├── main.py       # Game loop, event handling, UI
├── player.py     # Player physics, movement, camera, audio
└── grid.py       # Grid rendering + deletion operations
```

### **Deletion Operations**

**Button 1 - PIT** (Rectangular deletion going DOWN)
```python
delete_grid_pit(mask, min_x, max_x, min_z, max_z)
```
- Creates pit 20 units deep
- Checkered tile walls appear automatically
- Clears air volume inside

**Button 2 - COLUMN** (Rectangular deletion going UP)
```python
delete_grid_column(mask, min_x, max_x, min_z, max_z)
```
- Creates column 20 units tall
- Checkered tile walls appear automatically  
- Clears air volume inside

**Button 0 - RESET**
```python
mask.reset()
```
- Removes all deletions
- Restores pristine grid

---

## 🎮 Controls

| Key | Action |
|-----|--------|
| **WASD** | Move |
| **Mouse** | Look around |
| **Shift** | Sprint |
| **Ctrl** | Crouch |
| **Space** | Jump |
| **1** | Create pit (6x6, 20 deep) |
| **2** | Create column (6x6, 20 tall) |
| **0** | Reset all |
| **ESC** | Exit |

---

## 🧠 Design Philosophy

### **Deletion-Only Operations**

The grid is an **infinite solid by default**. HAL carves away volumes through deletion:

- ✅ **No memory bloat** - only track what's removed
- ✅ **No collision conflicts** - removed = removed
- ✅ **Deterministic behavior** - pure geometry
- ✅ **Easy rollback** - button 0 restores everything
- ✅ **Automatic walls** - appear at boundaries naturally

### **Boundary Detection**

Walls use **per-tile occlusion checking**:

```
For each deleted volume:
  For each wall tile:
    if space_outside_tile is also deleted:
      skip (interior boundary)
    else:
      draw (exterior boundary)
```

Handles ALL overlap cases correctly!

---

## 📊 Features

### ✅ **Current**
- Infinite procedural grid
- First-person controller
- Pit/column deletion
- Automatic boundary walls
- Complex overlap handling
- Air volume tracking
- Procedural audio
- 60 FPS performance

### 🚧 **Next: HAL AI**

**Phase 1 - Learning**
- Observe grid stability
- Learn deletion patterns
- Earn skills through practice
- No time-skipping during training

**Phase 2 - Mastery**
- Compile learned sequences to macros
- Reflexive execution
- Multi-task learning
- Adaptive difficulty

**Phase 3 - Advanced**
- Volumetric modifications
- Environmental effects
- Emergent architecture
- Cooperative design with player

---

## 🔧 Technical Details

### **Wall Generation Algorithm**
```python
for each deleted volume:
    for each wall face:
        for each tile:
            outside_pos = tile_center + offset
            if is_deleted(outside_pos):
                skip  # faces another deletion
            else:
                draw  # faces solid space
```

### **Deletion Volumes**
```python
deleted_pits = [(min_x, max_x, min_z, max_z), ...]      # DOWN
deleted_columns = [(min_x, max_x, min_z, max_z), ...]   # UP
```

### **Grid Rendering**
- 1x1 unit tiles
- 50 unit render radius
- Camera-snapped (no jitter)
- Checkered pattern for clarity

---

## 💡 Why This Works

### **Simple Mental Model**
- Grid exists everywhere
- Delete rectangular chunks
- Walls appear at edges
- No special cases

### **Geometric Truth**
- Per-tile boundary checks
- Handles any overlap pattern
- No manual merge logic
- Mathematically correct

### **AI-Friendly**
- Reversible operations
- Continuous parameters
- Observable metrics
- Deterministic results

---

## 🎓 Key Insights

1. **Deletion beats spawning** - Simpler mental model
2. **Per-tile beats per-face** - Handles overlaps correctly
3. **320 lines beats 800 lines** - Refactor to simplicity
4. **Automatic beats manual** - Walls emerge from geometry
5. **Procedural beats stored** - Infinite > finite

---

## 🚀 Running

```bash
python main.py
```

**Requirements:**
- Python 3.x
- pygame
- numpy

---

## 🎯 Design Principles

1. **Defeat bugs by cheating** - Make bugs impossible
2. **Build from math** - No magic, just geometry
3. **Simple beats complex** - Always refactor to simpler
4. **Deletion beats spawning** - Carve, don't build
5. **Automatic beats manual** - Let geometry do the work

---

## 🔮 Future: HAL AI

**Training Phase:**
- Real-time observation of learning
- Trial and error deletion patterns
- Discover stability principles
- Build reflexive skills

**Skilled Phase:**
- Execute cached macros
- Create safe navigation paths
- Balance stability vs accessibility  
- Adapt to player behavior

**Advanced Phase:**
- Multi-objective optimization
- Emergent architectural styles
- Cooperative environment design
- Meta-learning across configurations

All without language models - just **procedural learning through practice**.

---

**Built by:** Demon Lord  
**Philosophy:** Defeat bugs by cheating them  
**Status:** Core complete, ready for HAL  
**Next:** AI controller integration

---

*"The grid exists everywhere. We carve away volumes. Walls appear at boundaries. HAL learns to sculpt."*
