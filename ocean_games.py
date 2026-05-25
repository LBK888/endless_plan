"""
Ocean Probe Challenge core engine.

Public API for students:
    game_ocean(level=None, move=None, pic=False)
    print_view(state)

Design goals:
- Colab friendly
- deterministic infinite levels by fixed seed
- single-function interaction
- simple rules, rich strategy space
"""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

Coord = Tuple[int, int]

# Teachers can change this value before releasing a contest set.
# Every formal level is generated deterministically from this seed plus the
# level number, so changing it creates a fresh series of unseen maps.
GAME_SEED = 1000003
LEVEL_SEED_STEP = 7919
CURRENT_SEED_OFFSET = 424242

_MODULE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
_ASSET_DIR = _MODULE_DIR / "assets"

DIRECTIONS: Dict[str, Coord] = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
    "STILL": (0, 0),
}

CURRENT_DIRECTIONS = ["UP", "DOWN", "LEFT", "RIGHT", "0"]
OPPOSITE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT", "0": "0"}
SIMILAR = {
    "UP": ["LEFT", "RIGHT", "0"],
    "DOWN": ["LEFT", "RIGHT", "0"],
    "LEFT": ["UP", "DOWN", "0"],
    "RIGHT": ["UP", "DOWN", "0"],
}

ASSET_FILES = {
    ".": _ASSET_DIR / "ocean.png",
    "B": _ASSET_DIR / "base.png",
    "S": _ASSET_DIR / "supply.png",
    "R": _ASSET_DIR / "reef.png",
    "t": _ASSET_DIR / "treasure_s.png",
    "T": _ASSET_DIR / "treasure_l.png",
    "?": _ASSET_DIR / "mist.png",
    "#": _ASSET_DIR / "mist.png",
    "A": _ASSET_DIR / "ship_right.png",
}

SHIP_ASSET_FILES = {
    "UP": _ASSET_DIR / "ship_up.png",
    "DOWN": _ASSET_DIR / "ship_down.png",
    "LEFT": _ASSET_DIR / "ship_left.png",
    "RIGHT": _ASSET_DIR / "ship_right.png",
}

WALL_ASSET_FILES = {
    "top": _ASSET_DIR / "wall_top.png",
    "left": _ASSET_DIR / "wall_left.png",
    "corner": _ASSET_DIR / "wall_corner.png",
}


def manhattan(a: Coord, b: Coord) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def inside(pos: Coord, rows: int, cols: int) -> bool:
    x, y = pos
    return 0 <= x < cols and 0 <= y < rows


def add_pos(a: Coord, b: Coord) -> Coord:
    return (a[0] + b[0], a[1] + b[1])


def weighted_choice(rng: random.Random, items: List[str], weights: List[float]) -> str:
    total = sum(weights)
    x = rng.random() * total
    acc = 0.0
    for item, weight in zip(items, weights):
        acc += weight
        if x <= acc:
            return item
    return items[-1]


@dataclass
class OceanLevelConfig:
    level: int
    rows: int
    cols: int
    max_steps: int
    view_size: int
    fuel_capacity: int = 25
    supply_count: int = 0
    reef_count: int = 0
    small_treasure_count: int = 0
    big_treasure_count: int = 0


@dataclass
class OceanLevel:
    config: OceanLevelConfig
    base: Coord
    supplies: Set[Coord]
    reefs: Set[Coord]
    small_treasures: Set[Coord]
    big_treasures: Set[Coord]
    current_sequence: List[str]


@dataclass
class OceanGameState:
    mode: str = "none"
    status: str = "init"  # init, play, pass, end
    level_number: int = 0
    level: Optional[OceanLevel] = None
    position: Coord = (0, 0)
    previous_position: Optional[Coord] = None
    last_move: Optional[str] = None
    last_heading: Optional[str] = None
    steps_used: int = 0
    remaining_steps: int = 0
    fuel: int = 25
    fuel_spent: int = 0
    carried_points: int = 0
    carried_small: int = 0
    carried_big: int = 0
    last_level_score: int = 0
    total_score: int = 0
    passed_levels: int = 0
    message: str = ""
    visited: Set[Coord] = field(default_factory=set)
    collected_small: Set[Coord] = field(default_factory=set)
    collected_big: Set[Coord] = field(default_factory=set)


_STATE = OceanGameState()


def ocean_config_for_level(level: int) -> OceanLevelConfig:
    if level < 1:
        raise ValueError("Formal level must be >= 1. Demo levels are -1, -2, -3.")

    size = 8 + (level - 1) // 23
    max_steps = 100 + 2 * (level - 1)

    # Original rule says vision +1 every 93 levels. For centered square vision,
    # this engine uses odd dimensions: 3x3, 5x5, 7x7...
    view_size = min(7, 3 + 2 * ((level - 1) // 93))

    area = size * size
    return OceanLevelConfig(
        level=level,
        rows=size,
        cols=size,
        max_steps=max_steps,
        view_size=view_size,
        fuel_capacity=25,
        supply_count=int(area ** 0.4),
        reef_count=8 + (level - 1) // 11,
        small_treasure_count=2 + (level - 1) // 37,
        big_treasure_count=1 + (level - 1) // 47,
    )


def next_current(rng: random.Random, current: str) -> str:
    if current == "0":
        return weighted_choice(rng, CURRENT_DIRECTIONS, [20, 20, 20, 20, 20])
    similar = SIMILAR[current]
    opposite = OPPOSITE[current]
    return weighted_choice(rng, [current, similar[0], similar[1], similar[2], opposite], [35, 20, 20, 20, 5])


def generate_current_sequence(seed: int, length: int) -> List[str]:
    rng = random.Random(seed)
    cur = rng.choice(CURRENT_DIRECTIONS)
    seq = [cur]
    for _ in range(length - 1):
        cur = next_current(rng, cur)
        seq.append(cur)
    return seq


def make_demo_level(level: int) -> OceanLevel:
    if level == -1:
        cfg = OceanLevelConfig(-1, rows=1, cols=5, max_steps=20, view_size=3, fuel_capacity=25, big_treasure_count=1)
        return OceanLevel(cfg, base=(0, 0), supplies=set(), reefs=set(), small_treasures=set(), big_treasures={(4, 0)}, current_sequence=["0"] * 50)

    if level == -2:
        cfg = OceanLevelConfig(-2, rows=3, cols=3, max_steps=20, view_size=3, fuel_capacity=25, supply_count=1, reef_count=1, small_treasure_count=1)
        return OceanLevel(cfg, base=(0, 0), supplies={(0, 2)}, reefs={(1, 1)}, small_treasures={(2, 0)}, big_treasures=set(), current_sequence=["RIGHT", "RIGHT", "0", "LEFT", "0"] * 20)

    if level == -3:
        cfg = OceanLevelConfig(-3, rows=5, cols=5, max_steps=36, view_size=3, fuel_capacity=25, supply_count=1, reef_count=3, small_treasure_count=1, big_treasure_count=1)
        return OceanLevel(cfg, base=(0, 0), supplies={(0, 4)}, reefs={(2, 1), (2, 2), (3, 3)}, small_treasures={(4, 0)}, big_treasures={(4, 4)}, current_sequence=["RIGHT", "RIGHT", "DOWN", "0", "LEFT", "UP"] * 20)

    raise ValueError("Demo levels are -1, -2, and -3 only.")


def all_cells(rows: int, cols: int) -> List[Coord]:
    return [(x, y) for y in range(rows) for x in range(cols)]


def choose_base(rng: random.Random, rows: int, cols: int) -> Coord:
    return (rng.randrange(cols), rng.randrange(rows))


def has_too_many_adjacent_reefs(pos: Coord, reefs: Set[Coord]) -> bool:
    candidate = set(reefs)
    candidate.add(pos)
    for reef in candidate:
        neighbor_count = 0
        for d in ["UP", "DOWN", "LEFT", "RIGHT"]:
            if add_pos(reef, DIRECTIONS[d]) in candidate:
                neighbor_count += 1
        if neighbor_count > 1:
            return True
    return False


def place_supplies(rng: random.Random, rows: int, cols: int, base: Coord, count: int, blocked: Set[Coord], target_min_dist: int = 8, max_dist: int = 30) -> Set[Coord]:
    cells = [p for p in all_cells(rows, cols) if p not in blocked and p != base]

    # Engineering correction: 8x8 cannot always place 5 supply stations with pairwise
    # Manhattan distance >= 8. Try 8 first, then relax down to keep generation stable.
    for min_dist in range(target_min_dist, 1, -1):
        for _ in range(300):
            supplies: List[Coord] = []
            candidates = cells[:]
            rng.shuffle(candidates)
            candidates.sort(key=lambda p: manhattan(p, base), reverse=True)
            for p in candidates:
                db = manhattan(p, base)
                if db < min_dist or db > max_dist:
                    continue
                if all(min_dist <= manhattan(p, q) <= max_dist for q in supplies):
                    supplies.append(p)
                    if len(supplies) >= count:
                        return set(supplies)

    # Final fallback: deterministic farthest cells.
    cells.sort(key=lambda p: manhattan(p, base), reverse=True)
    return set(cells[:count])


def place_reefs(rng: random.Random, rows: int, cols: int, count: int, blocked: Set[Coord]) -> Set[Coord]:
    reefs: Set[Coord] = set()
    candidates = [p for p in all_cells(rows, cols) if p not in blocked]
    attempts = 0
    while len(reefs) < count and attempts < 10000 and candidates:
        attempts += 1
        p = rng.choice(candidates)
        if p in reefs:
            continue
        if has_too_many_adjacent_reefs(p, reefs):
            continue
        reefs.add(p)
    return reefs


def base_safe_zone(base: Coord, rows: int, cols: int) -> Set[Coord]:
    zone = {base}
    for move in ["UP", "DOWN", "LEFT", "RIGHT"]:
        pos = add_pos(base, DIRECTIONS[move])
        if inside(pos, rows, cols):
            zone.add(pos)
    return zone


def place_treasures(rng: random.Random, rows: int, cols: int, base: Coord, supplies: Set[Coord], reefs: Set[Coord], small_count: int, big_count: int) -> Tuple[Set[Coord], Set[Coord]]:
    anchors = {base} | set(supplies)
    blocked = {base} | set(supplies) | set(reefs)
    candidates: List[Coord] = []

    for p in all_cells(rows, cols):
        if p in blocked:
            continue
        if manhattan(p, base) <= 6:
            continue
        if min(manhattan(p, a) for a in anchors) <= 13:
            candidates.append(p)

    rng.shuffle(candidates)
    needed = small_count + big_count

    # Rare fallback for heavily constrained maps.
    if len(candidates) < needed:
        candidates = []
        for p in all_cells(rows, cols):
            if p in blocked:
                continue
            if min(manhattan(p, a) for a in anchors) <= 15:
                candidates.append(p)
        rng.shuffle(candidates)

    chosen = candidates[:needed]
    return set(chosen[:small_count]), set(chosen[small_count:small_count + big_count])


def make_ocean_level(level: int) -> OceanLevel:
    cfg = ocean_config_for_level(level)
    base_seed = GAME_SEED + level * LEVEL_SEED_STEP
    rng = random.Random(base_seed)
    base = choose_base(rng, cfg.rows, cfg.cols)
    blocked: Set[Coord] = {base}

    supplies = place_supplies(rng, cfg.rows, cfg.cols, base, cfg.supply_count, blocked)
    blocked |= supplies
    reef_blocked = blocked | base_safe_zone(base, cfg.rows, cfg.cols)
    reefs = place_reefs(rng, cfg.rows, cfg.cols, cfg.reef_count, reef_blocked)
    small, big = place_treasures(rng, cfg.rows, cfg.cols, base, supplies, reefs, cfg.small_treasure_count, cfg.big_treasure_count)
    current_seq = generate_current_sequence(base_seed + CURRENT_SEED_OFFSET, cfg.max_steps + 10)

    return OceanLevel(cfg, base, supplies, reefs, small, big, current_seq)


def terrain_symbol(level: OceanLevel, pos: Coord, state: OceanGameState) -> str:
    if pos == level.base:
        return "B"
    if pos in level.supplies:
        return "S"
    if pos in level.reefs:
        return "R"
    if pos in level.small_treasures and pos not in state.collected_small:
        return "t"
    if pos in level.big_treasures and pos not in state.collected_big:
        return "T"
    return "."


def cell_symbol(level: OceanLevel, pos: Coord, state: OceanGameState) -> str:
    if pos == state.position:
        return "A"
    return terrain_symbol(level, pos, state)


def visible_grid(level: OceanLevel, state: OceanGameState) -> List[List[str]]:
    n = level.config.view_size
    radius = n // 2
    px, py = state.position
    out: List[List[str]] = []
    for dy in range(-radius, radius + 1):
        row: List[str] = []
        for dx in range(-radius, radius + 1):
            p = (px + dx, py + dy)
            row.append(cell_symbol(level, p, state) if inside(p, level.config.rows, level.config.cols) else "#")
        out.append(row)
    return out


def full_map_for_debug(level: OceanLevel, state: OceanGameState) -> List[List[str]]:
    return [[cell_symbol(level, (x, y), state) for x in range(level.config.cols)] for y in range(level.config.rows)]


def ship_heading(level: OceanLevel, state: OceanGameState) -> str:
    if state.last_heading in SHIP_ASSET_FILES:
        return state.last_heading
    current = current_forecast(level, state)[0]
    return current if current in SHIP_ASSET_FILES else "RIGHT"


def visible_positions(level: OceanLevel, state: OceanGameState) -> Set[Coord]:
    radius = level.config.view_size // 2
    px, py = state.position
    return {
        (px + dx, py + dy)
        for dy in range(-radius, radius + 1)
        for dx in range(-radius, radius + 1)
        if inside((px + dx, py + dy), level.config.rows, level.config.cols)
    }


def render_image(level: OceanLevel, state: OceanGameState):
    return render_map_image(level, state, reveal_all=False)


def render_map_image(level: OceanLevel, state: OceanGameState, reveal_all: bool = False):
    try:
        from PIL import Image, ImageDraw
    except Exception:
        return None

    tile_size = 64
    gap = 1
    rows = level.config.rows + 2
    cols = level.config.cols + 2
    width = cols * tile_size + (cols - 1) * gap
    height = rows * tile_size + (rows - 1) * gap
    img = Image.new("RGBA", (width, height), (40, 43, 48, 255))
    cache: Dict[str, Any] = {}
    visible = visible_positions(level, state)

    def fallback_tile(symbol: str):
        colors = {
            ".": (56, 160, 210, 255), "B": (70, 200, 90, 255), "S": (90, 225, 225, 255),
            "R": (85, 85, 85, 255), "t": (255, 220, 70, 255), "T": (255, 145, 40, 255),
            "mist": (20, 20, 60, 255), "wall": (72, 72, 72, 255), "ship": (245, 245, 245, 255),
        }
        tile = Image.new("RGBA", (tile_size, tile_size), colors.get(symbol, (180, 180, 180, 255)))
        draw = ImageDraw.Draw(tile)
        draw.rectangle((0, 0, tile_size - 1, tile_size - 1), outline=(0, 0, 0, 150), width=2)
        draw.text((tile_size // 2 - 5, tile_size // 2 - 8), symbol, fill=(0, 0, 0, 255))
        return tile

    def image_for(key: str, path: Optional[Path], rotation: int = 0):
        cache_key = (key, rotation)
        if cache_key in cache:
            return cache[cache_key]
        tile = None
        if path:
            try:
                tile = Image.open(path).convert("RGBA").resize((tile_size, tile_size))
                if rotation:
                    tile = tile.rotate(rotation, expand=False)
            except Exception:
                tile = None
        if tile is None:
            tile = fallback_tile(key)
        cache[cache_key] = tile
        return tile

    def wall_tile(frame_r: int, frame_c: int):
        last_r = rows - 1
        last_c = cols - 1
        if frame_r == 0 and frame_c == 0:
            return image_for("wall", WALL_ASSET_FILES["corner"], 0)
        if frame_r == 0 and frame_c == last_c:
            return image_for("wall", WALL_ASSET_FILES["corner"], 270)
        if frame_r == last_r and frame_c == last_c:
            return image_for("wall", WALL_ASSET_FILES["corner"], 180)
        if frame_r == last_r and frame_c == 0:
            return image_for("wall", WALL_ASSET_FILES["corner"], 90)
        if frame_r == 0:
            return image_for("wall", WALL_ASSET_FILES["top"], 0)
        if frame_r == last_r:
            return image_for("wall", WALL_ASSET_FILES["top"], 180)
        if frame_c == 0:
            return image_for("wall", WALL_ASSET_FILES["left"], 0)
        return image_for("wall", WALL_ASSET_FILES["left"], 180)

    def tile_origin(frame_r: int, frame_c: int) -> Coord:
        return (frame_c * (tile_size + gap), frame_r * (tile_size + gap))

    for frame_r in range(rows):
        for frame_c in range(cols):
            x, y = tile_origin(frame_r, frame_c)
            if frame_r in {0, rows - 1} or frame_c in {0, cols - 1}:
                img.alpha_composite(wall_tile(frame_r, frame_c), (x, y))
                continue

            pos = (frame_c - 1, frame_r - 1)
            if reveal_all or pos in visible:
                sym = terrain_symbol(level, pos, state)
                tile = image_for(sym, ASSET_FILES.get(sym))
            else:
                tile = image_for("mist", ASSET_FILES.get("?"), random.choice([0, 90, 180, 270]))
            img.alpha_composite(tile, (x, y))

    ship_x_pos, ship_y_pos = state.position
    ship_x, ship_y = tile_origin(ship_y_pos + 1, ship_x_pos + 1)
    ship = image_for("ship", SHIP_ASSET_FILES.get(ship_heading(level, state)))
    img.alpha_composite(ship, (ship_x, ship_y))
    return img


def current_forecast(level: OceanLevel, state: OceanGameState) -> List[str]:
    t = state.steps_used
    return [level.current_sequence[min(t + i, len(level.current_sequence) - 1)] for i in range(6)]


def ocean_state_dict(pic: bool = False) -> Dict[str, Any]:
    state = _STATE
    level = state.level
    if level is None:
        return {"game": "ocean", "status": "none", "message": "Call game_ocean() to start."}

    result: Dict[str, Any] = {
        "game": "ocean",
        "level": state.level_number,
        "status": state.status,
        "message": state.message,
        "last_level_score": state.last_level_score,
        "total_score": state.total_score,
        "passed_levels": state.passed_levels,
        "position": state.position,
        "previous_position": state.previous_position,
        "last_move": state.last_move,
        "ship_heading": ship_heading(level, state),
        "base": level.base,
        "supplies": sorted(level.supplies),
        "view": visible_grid(level, state),
        "max_steps": level.config.max_steps,
        "steps_used": state.steps_used,
        "remaining_steps": state.remaining_steps,
        "fuel_capacity": level.config.fuel_capacity,
        "fuel": state.fuel,
        "fuel_spent": state.fuel_spent,
        "carried_points": state.carried_points,
        "carried_small": state.carried_small,
        "carried_big": state.carried_big,
        "current": current_forecast(level, state)[0],
        "current_forecast": current_forecast(level, state),
        "map_size": (level.config.rows, level.config.cols),
        "view_size": level.config.view_size,
    }
    if pic:
        result["pic"] = render_image(level, state)
    return result


def initialize_ocean_level(level_number: int, keep_total_score: bool = False) -> None:
    global _STATE
    level = make_demo_level(level_number) if level_number in {-1, -2, -3} else make_ocean_level(level_number)
    total = _STATE.total_score if keep_total_score else 0
    passed = _STATE.passed_levels if keep_total_score else 0
    _STATE = OceanGameState(
        mode="ocean",
        status="play",
        level_number=level_number,
        level=level,
        position=level.base,
        steps_used=0,
        remaining_steps=level.config.max_steps,
        fuel=level.config.fuel_capacity,
        fuel_spent=0,
        last_level_score=0,
        total_score=total,
        passed_levels=passed,
        message=f"Ocean level {level_number} started.",
        visited={level.base},
    )


def movement_fuel_cost(move: str, current: str) -> int:
    if move == "STILL":
        return 0
    if current == "0":
        return 1
    if move == current:
        return 0
    if OPPOSITE.get(current) == move:
        return 2
    return 1


def apply_auto_effects() -> None:
    state = _STATE
    level = state.level
    if level is None:
        return

    pos = state.position
    if pos in level.small_treasures and pos not in state.collected_small:
        state.collected_small.add(pos)
        state.carried_small += 1
        state.carried_points += 1
        state.message = "Collected a small treasure."

    if pos in level.big_treasures and pos not in state.collected_big:
        state.collected_big.add(pos)
        state.carried_big += 1
        state.carried_points += 2
        state.message = "Collected a big treasure."

    if pos in level.supplies:
        state.fuel = level.config.fuel_capacity
        state.message = "Refueled at a supply station."

    if pos == level.base:
        if state.carried_points > 0:
            score = (state.remaining_steps - state.fuel_spent) * state.carried_points + max(state.level_number, 0)
            state.last_level_score = int(score)
            state.total_score += int(score)
            state.passed_levels += 1
            state.status = "pass"
            state.message = f"Level passed. Score gained: {score}."
        else:
            state.fuel = level.config.fuel_capacity
            state.message = "Refueled at base. No treasure carried yet."


def step_ocean(move: str) -> None:
    state = _STATE
    level = state.level
    if level is None:
        initialize_ocean_level(1)
        return

    if state.status == "end":
        state.message = "Game already ended. Call game_ocean() to restart."
        return

    if state.status == "pass":
        if state.level_number >= 1:
            initialize_ocean_level(state.level_number + 1, keep_total_score=True)
        else:
            state.message = "Demo level already passed. Restart a demo or call game_ocean()."
            return

    state = _STATE
    level = state.level
    assert level is not None

    if move not in DIRECTIONS:
        state.status = "end"
        state.message = f"Invalid move: {move}. Game ended."
        return

    if state.remaining_steps <= 0:
        state.status = "end"
        state.message = "No steps remaining. Game ended."
        return

    current = current_forecast(level, state)[0]
    cost = movement_fuel_cost(move, current)
    new_pos = add_pos(state.position, DIRECTIONS[move])

    state.steps_used += 1
    state.remaining_steps -= 1

    if move != "STILL":
        if not inside(new_pos, level.config.rows, level.config.cols):
            state.status = "end"
            state.last_move = move
            if move in SHIP_ASSET_FILES:
                state.last_heading = move
            state.message = "The ship hit the wall. Game ended."
            return
        if new_pos in level.reefs:
            state.status = "end"
            state.last_move = move
            if move in SHIP_ASSET_FILES:
                state.last_heading = move
            state.message = "The ship intentionally sailed into a reef. Game ended."
            return

    state.fuel -= cost
    state.fuel_spent += cost

    if state.fuel < 0:
        state.status = "end"
        state.message = "Fuel ran out. Game ended."
        return

    state.previous_position = state.position
    state.last_move = move
    if move in SHIP_ASSET_FILES:
        state.last_heading = move
    state.position = new_pos
    state.visited.add(new_pos)
    state.message = f"Moved {move}. Current={current}, fuel_cost={cost}."
    apply_auto_effects()

    if state.status == "play" and state.remaining_steps <= 0:
        state.status = "end"
        state.message = "No steps remaining. Game ended."


def game_ocean(level: Optional[int] = None, move: Optional[str] = None, pic: bool = False) -> Dict[str, Any]:
    """
    Public single-function interface.

    game_ocean()
        Restart formal game from level 1.

    game_ocean(level=-1), game_ocean(level=-2), game_ocean(level=-3)
        Start demo level.

    game_ocean(level=10)
        Student version ignores positive level shortcuts and starts level 1.

    game_ocean(move="RIGHT")
        Make one move in current game. During active gameplay, positive level inputs are ignored.
    """
    if move is None:
        if level in {-1, -2, -3}:
            initialize_ocean_level(level, keep_total_score=False)
            return ocean_state_dict(pic=pic)
        if level is None:
            initialize_ocean_level(1, keep_total_score=False)
            return ocean_state_dict(pic=pic)
        if isinstance(level, int) and level >= 1:
            initialize_ocean_level(1, keep_total_score=False)
            return ocean_state_dict(pic=pic)

    if _STATE.level is None or _STATE.mode != "ocean":
        initialize_ocean_level(1, keep_total_score=False)

    if move is not None:
        step_ocean(move)
    return ocean_state_dict(pic=pic)


def print_view(state: Dict[str, Any]) -> None:
    print(f"Level: {state.get('level')} | Status: {state.get('status')} | Total: {state.get('total_score')} | Last: {state.get('last_level_score')}")
    print(f"Position: {state.get('position')} | Fuel: {state.get('fuel')}/{state.get('fuel_capacity')} | Steps left: {state.get('remaining_steps')}")
    print(f"Carried treasure points: {state.get('carried_points')} | Fuel spent: {state.get('fuel_spent')}")
    print(f"Current forecast: {state.get('current_forecast')}")
    print("View:")
    for row in state.get("view", []):
        print(" ".join(row))
    print("Message:", state.get("message"))
    print()
