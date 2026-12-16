"""
test_engine.py - automatic tests. Run with:  python test_engine.py

The search is checked against a second, much simpler program (brute_force)
that builds every possible list of actions and keeps the best legal one.
"""
from itertools import product

import engine


def play(path, settings):
    """Play a list of actions. Returns the states, or None if one is illegal."""
    state = engine.start_state(settings)
    states = [state]
    for key in path:
        if state["hp"] == 0 or engine.why_blocked(key, state, settings):
            return None
        state = engine.use_action(key, state, settings)
        states.append(state)
    return states


def brute_force(settings):
    best = engine.start_state(settings)
    for length in range(1, settings["max_steps"] + 1):
        for path in product(engine.ACTIONS, repeat=length):
            states = play(path, settings)
            if states and engine.is_better(states[-1], best):
                best = states[-1]
    return best


# ------------------------------------------------------------ unit tests

def test_resistance():
    assert engine.after_resistance(200, 0) == 200
    assert engine.after_resistance(200, 100) == 100


def test_q_damage_by_hand():
    # 145 + 0.65 * 91 + 0.60 * 100 = 264.15, then halved by 100 magic resist
    settings = engine.make_settings(ap=100, mr=100)
    assert engine.hit_damage("Q", settings, 0, False) == 132


def test_mark_boosts_only_one_attack():
    states = play(["Q", "AA", "AA"], engine.make_settings())
    first = states[2]["damage"] - states[1]["damage"]
    second = states[3]["damage"] - states[2]["damage"]
    assert first > second


def test_old_state_is_not_changed():
    # Undo depends on this.
    settings = engine.make_settings()
    state = engine.start_state(settings)
    engine.use_action("Q", state, settings)
    assert state == engine.start_state(settings)


# -------------------------------------------------------- boundary tests

def test_finisher_bonus_limits():
    settings = engine.make_settings(ap=0, mr=0)
    assert engine.hit_damage("R2", settings, 0, False) == 140
    assert engine.hit_damage("R2", settings, 0.70, False) == 420
    assert engine.hit_damage("R2", settings, 1.00, False) == 420


def test_energy_limit():
    for energy, expected in ((69, "energy"), (70, None)):
        settings = engine.make_settings(energy=energy)
        state = engine.start_state(settings)
        assert engine.why_blocked("Q", state, settings) == expected


def test_time_limit():
    for limit, expected in ((0.19, "time"), (0.2, None)):
        settings = engine.make_settings(time_limit=limit)
        state = engine.start_state(settings)
        assert engine.why_blocked("Q", state, settings) == expected


def test_one_step_combo():
    path, _, _ = engine.solve(engine.make_settings(max_steps=1))
    assert len(path) == 1


# -------------------------------------------------------- negative tests

def test_bad_settings_are_refused():
    for bad in ({"hp": 0}, {"max_steps": 0}, {"ap": -1}, {"energy": -5}):
        try:
            engine.make_settings(**bad)
        except ValueError:
            continue
        raise AssertionError(f"{bad} should have been refused")


def test_no_time_means_no_combo():
    settings = engine.make_settings(time_limit=0)
    assert engine.solve(settings)[0] == []
    assert engine.greedy_combo(settings)[0] == []


def test_second_cast_needs_first():
    settings = engine.make_settings()
    state = engine.start_state(settings)
    assert engine.why_blocked("E2", state, settings) == "needs E1"
    assert engine.why_blocked("R2", state, settings) == "needs R1"


# ----------------------------------------------------- integration tests

def some_settings():
    for hp, armor, mr in ((500, 0, 0), (1700, 50, 40), (3600, 160, 110)):
        for time_limit in (1, 3, 5):
            for energy in (0, 100, 200):
                yield engine.make_settings(hp=hp, armor=armor, mr=mr,
                                           energy=energy, max_steps=5,
                                           time_limit=time_limit)


def test_search_matches_brute_force():
    for settings in some_settings():
        expected = brute_force(settings)
        for prune in (True, False):
            path, state, _ = engine.solve(settings, prune)
            assert state["damage"] == expected["damage"]
            assert state["time"] == expected["time"]
            assert play(path, settings)[-1] == state


def test_skipping_branches_saves_work():
    settings = engine.make_settings()
    assert engine.solve(settings, True)[2] < engine.solve(settings, False)[2]


def test_greedy_never_beats_search():
    for settings in some_settings():
        _, greedy = engine.greedy_combo(settings)
        assert greedy["damage"] <= engine.solve(settings)[1]["damage"]


if __name__ == "__main__":
    tests = [(name, test) for name, test in list(globals().items())
             if name.startswith("test_")]
    for name, test in tests:
        test()
        print("passed", name)
    print(f"All {len(tests)} tests passed!")