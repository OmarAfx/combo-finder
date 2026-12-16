"""
engine.py - the rules of the simulator and the two search strategies.

Nothing in this file knows about the window. That makes it possible to test
every function on its own (see test_engine.py).

THE PROBLEM
Akali has seven possible actions, limited energy, limited time and a limited
number of steps. Which order of actions deals the most damage?

THE TWO STRATEGIES
greedy_combo  : always take the biggest hit available right now.
search        : backtracking. Try an action, explore everything that can
                follow it, undo it, then try the next one.
"""

# Akali at level 11 with Q rank 5, W rank 1, E rank 3 and R rank 2.
# Source: wiki.leagueoflegends.com/en-us/Akali (December 2026).
ATTACK_DAMAGE = 91
START_ENERGY = 200          # default only, the window can change it

# Each action is a dictionary:
#   base, ad, ap : damage = base + ad * attack damage + ap * ability power
#   energy       : cost (a negative cost gives energy back)
#   cast         : seconds the action takes
#   cooldown     : seconds before it can be used again
#   once         : True if it can only be used once in a short fight
#   needs        : the action that has to come first, and the delay after it
ACTIONS = {
    "Q":  {"name": "Five Point Strike", "type": "magic",
           "base": 145, "ad": 0.65, "ap": 0.60, "energy": 70,
           "cast": 0.2, "cooldown": 1.5, "once": False, "needs": None},
    "W":  {"name": "Twilight Shroud", "type": "none",
           "base": 0, "ad": 0, "ap": 0, "energy": -100,
           "cast": 0.25, "cooldown": 20, "once": True, "needs": None},
    "E1": {"name": "Shuriken Flip", "type": "magic",
           "base": 63, "ad": 0.30, "ap": 0.33, "energy": 30,
           "cast": 0.25, "cooldown": 13, "once": True, "needs": None},
    "E2": {"name": "Shuriken Flip dash", "type": "magic",
           "base": 147, "ad": 0.70, "ap": 0.77, "energy": 0,
           "cast": 0.4, "cooldown": 13, "once": True, "needs": ("E1", 0.3)},
    "R1": {"name": "Perfect Execution", "type": "magic",
           "base": 220, "ad": 0, "ap": 0.30, "energy": 0,
           "cast": 0.25, "cooldown": 90, "once": True, "needs": None},
    "R2": {"name": "Execution finisher", "type": "magic",
           "base": 140, "ad": 0, "ap": 0.30, "energy": 0,
           "cast": 0.25, "cooldown": 90, "once": True, "needs": ("R1", 2.5)},
    "AA": {"name": "Basic attack", "type": "physical",
           "base": 0, "ad": 1.0, "ap": 0, "energy": 0,
           "cast": 0.3, "cooldown": 1.2, "once": False, "needs": None},
}

# Passive: after an ability deals damage, the next basic attack hits harder.
MARK_BASE = 120
MARK_AP = 0.55

# R2 deals up to three times its damage, reached at 70% missing health.
R2_MAX_BONUS = 2.0
R2_FULL_BONUS_AT = 0.70


# ---------------------------------------------------------------- rules

def make_settings(ap=150, energy=START_ENERGY, hp=2200, armor=60, mr=45,
                  time_limit=4.0, max_steps=6):
    """Collect every number the user can change into one dictionary."""
    if hp <= 0:
        raise ValueError("Enemy health must be above 0")
    if max_steps < 1:
        raise ValueError("A combo needs at least 1 step")
    if min(ap, energy, armor, mr, time_limit) < 0:
        raise ValueError("Settings cannot be negative")
    return {"ap": ap, "energy": energy, "hp": hp, "armor": armor, "mr": mr,
            "time_limit": time_limit, "max_steps": max_steps}


def start_state(settings):
    """The fight before anything has happened."""
    return {"hp": settings["hp"], "energy": settings["energy"], "time": 0.0,
            "damage": 0, "mark": False, "finished_at": {}}


def after_resistance(damage, resistance):
    """Armor and magic resist: 100 resistance halves the damage."""
    return damage * 100 / (100 + resistance)


def hit_damage(key, settings, missing_health, mark):
    """Damage of one action, rounded to a whole number."""
    action = ACTIONS[key]
    raw = (action["base"] + action["ad"] * ATTACK_DAMAGE
           + action["ap"] * settings["ap"])

    if action["type"] == "none":
        return 0

    if key == "R2":
        bonus = min(missing_health / R2_FULL_BONUS_AT, 1) * R2_MAX_BONUS
        raw = raw * (1 + bonus)

    if action["type"] == "physical":
        total = after_resistance(raw, settings["armor"])
    else:
        total = after_resistance(raw, settings["mr"])

    if key == "AA" and mark:
        mark_damage = MARK_BASE + MARK_AP * settings["ap"]
        total += after_resistance(mark_damage, settings["mr"])

    return round(total)


def start_time(key, state):
    """The earliest moment this action can begin."""
    action = ACTIONS[key]
    earliest = state["time"]
    if key in state["finished_at"]:
        earliest = max(earliest, state["finished_at"][key] + action["cooldown"])
    if action["needs"]:
        first, delay = action["needs"]
        if first in state["finished_at"]:
            earliest = max(earliest, state["finished_at"][first] + delay)
    return round(earliest, 2)


def why_blocked(key, state, settings):
    """Return None if the action is legal, otherwise a short reason."""
    action = ACTIONS[key]
    if action["once"] and key in state["finished_at"]:
        return "used"
    if action["needs"] and action["needs"][0] not in state["finished_at"]:
        return "needs " + action["needs"][0]
    if action["energy"] > state["energy"]:
        return "energy"
    if round(start_time(key, state) + action["cast"], 2) > settings["time_limit"]:
        return "time"
    return None


def use_action(key, state, settings):
    """Return the NEW state after an action. The old state is not changed,
    so undoing a step is as simple as going back to the old dictionary."""
    action = ACTIONS[key]
    missing = 1 - state["hp"] / settings["hp"]
    damage = min(hit_damage(key, settings, missing, state["mark"]), state["hp"])
    finish = round(start_time(key, state) + action["cast"], 2)

    finished_at = dict(state["finished_at"])
    finished_at[key] = finish

    if key == "AA":
        mark = False
    elif damage > 0:
        mark = True
    else:
        mark = state["mark"]

    return {"hp": state["hp"] - damage,
            "energy": min(state["energy"] - action["energy"],
                          max(settings["energy"], START_ENERGY)),
            "time": finish,
            "damage": state["damage"] + damage,
            "mark": mark,
            "finished_at": finished_at}


def is_better(new, best):
    """More damage wins. If damage is equal, the faster combo wins."""
    if new["damage"] != best["damage"]:
        return new["damage"] > best["damage"]
    return new["time"] < best["time"]


# ----------------------------------------------------------- strategy 1

def greedy_combo(settings):
    """Always take the biggest hit that is legal right now."""
    state = start_state(settings)
    path = []
    while len(path) < settings["max_steps"] and state["hp"] > 0:
        best_key = None
        best_next = None
        for key in ACTIONS:
            if why_blocked(key, state, settings):
                continue
            after = use_action(key, state, settings)
            if best_key is None or after["damage"] > best_next["damage"]:
                best_key = key
                best_next = after
        if best_key is None:
            break
        path.append(best_key)
        state = best_next
    return path, state


# ----------------------------------------------------------- strategy 2

def most_possible(state, steps_left, settings):
    """An optimistic guess: the most damage the remaining steps could add if
    energy and time did not matter. The truth can never be higher."""
    hits = []
    for key, action in ACTIONS.items():
        hit = hit_damage(key, settings, 1.0, True)
        if not action["once"]:
            hits.extend([hit] * steps_left)
        elif key not in state["finished_at"]:
            hits.append(hit)
    hits.sort(reverse=True)
    return min(sum(hits[:steps_left]), state["hp"])


def is_hopeless(state, steps_left, best, settings):
    """True if this branch cannot beat the best combo found so far."""
    ceiling = state["damage"] + most_possible(state, steps_left, settings)
    if ceiling < best["damage"]:
        return True
    return ceiling == best["damage"] and state["time"] >= best["time"]


def search(settings, prune=True):
    """Backtracking search, written as a generator.

    It pauses at every `yield`, which lets the window draw one step at a time.
    Each event is a dictionary. Its "kind" is one of:
        try, blocked, best, cut, undo, done
    """
    path = []
    best = {"path": [], "state": start_state(settings)}

    def explore(state):
        step = len(path)

        # Base cases: the enemy is down, or there are no steps left.
        if state["hp"] == 0 or step == settings["max_steps"]:
            return

        if prune and step > 0:
            steps_left = settings["max_steps"] - step
            if is_hopeless(state, steps_left, best["state"], settings):
                yield {"kind": "cut", "step": step, "key": path[-1],
                       "state": state}
                return

        for key in ACTIONS:
            reason = why_blocked(key, state, settings)
            if reason:
                yield {"kind": "blocked", "step": step, "key": key,
                       "state": state, "reason": reason}
                continue

            after = use_action(key, state, settings)     # 1. choose
            path.append(key)
            yield {"kind": "try", "step": step, "key": key, "state": after,
                   "hit": after["damage"] - state["damage"]}

            if is_better(after, best["state"]):
                best["path"] = list(path)
                best["state"] = after
                yield {"kind": "best", "step": step, "key": key,
                       "state": after, "path": list(path)}

            yield from explore(after)                    # 2. explore

            path.pop()                                   # 3. undo
            yield {"kind": "undo", "step": step, "key": key, "state": state}

    yield from explore(start_state(settings))
    yield {"kind": "done", "step": 0, "key": None, "state": best["state"],
           "path": best["path"]}


def solve(settings, prune=True):
    """Run the whole search at once. Returns path, final state, tries."""
    tries = 0
    for event in search(settings, prune):
        if event["kind"] == "try":
            tries += 1
    return event["path"], event["state"], tries