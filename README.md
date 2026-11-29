# 2D Football — Enhanced Edition ⚽

A redesigned top-down football scoring game built with Python and Pygame. The original gameplay is preserved: move your player around the pitch, get close to the ball, charge a kick, and beat the goalkeeper.

## Features
- Redesigned pitch, stadium-style HUD, player, ball, and goalkeeper artwork drawn with Pygame
- Smooth keyboard movement with normalized diagonal speed
- Chargeable kicks based on player facing direction
- Ball rolling resistance, wall rebounds, player contact, and goalkeeper collision response
- Goalkeeper tracking with reaction delay and movement limits
- Goal and save counters with particle celebrations
- Main menu, pause/resume, and ball reset
- Resizable game window
- No external image assets required

## Requirements
- Python 3.8+
- Pygame

Install:
```bash
python -m pip install pygame
```

Run:
```bash
python main.py
```

## Controls
- **WASD / Arrow keys:** Move the player
- **Hold Space:** Charge a kick (when close to the ball)
- **Release Space:** Kick in the direction the player is facing
- **R:** Reset player and ball positions
- **P:** Pause / resume
- **Enter:** Start from the main menu
- **Esc:** Return to the menu, or quit from the menu

The original PNG assets remain in the repository but are not required by the enhanced game.
