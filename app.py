"""
app.py - the window. Run this file to start Combo Finder.

Mode 1, "Watch the search": plays the events from engine.search() on a board.
Mode 2, "Try it yourself": the user builds a combo on the same board and
compares it with both strategies.

The window only uses plain Tkinter widgets: Label, Button, Scale,
Checkbutton, LabelFrame and one Canvas for the board.
"""
import time
import tkinter as tk

import engine

KEYS = list(engine.ACTIONS)

ENEMIES = {"Mage": (1700, 50, 40),        # health, armor, magic resist
           "Fighter": (2400, 90, 60),
           "Tank": (3600, 160, 110)}

# Speed slider position -> (events per frame, milliseconds between frames)
SPEEDS = {1: (1, 900), 2: (1, 350), 3: (1, 110), 4: (1, 30), 5: (8, 20),
          6: (60, 20)}

BOARD_W, BOARD_H = 640, 400
LEFT, TOP = 150, 24                       # space for the board's labels
ROW_H = (BOARD_H - TOP) / len(KEYS)

# How each kind of board cell looks: (fill colour, text colour)
LOOKS = {"empty": ("white", "black"),
         "now": ("pale green", "black"),       # the search's current path
         "mine": ("khaki", "black"),           # the player's own combo
         "option": ("white", "blue"),          # what the player could pick
         "undone": ("light grey", "grey40"),
         "blocked": ("white", "red")}

GOOD = "dark green"
NOTE = "blue"
BAD = "red"


class ComboFinder:
    def __init__(self, root):
        self.root = root
        self.mode = "watch"
        self.timer = None
        self.ready = False                  # sliders fire while being built
        root.title("Combo Finder")
        root.resizable(False, False)

        self.build_header()
        body = tk.Frame(root)
        body.pack(padx=10, pady=(0, 10))
        self.build_settings(body)
        self.build_middle(body)
        self.build_results(body)

        root.bind("<space>", lambda event: self.toggle_play())
        root.bind("<Right>", lambda event: self.step_once())
        root.bind("<BackSpace>", lambda event: self.undo_mine())
        self.ready = True
        self.reset()

    # ------------------------------------------------------ building the UI

    def build_header(self):
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=10, pady=(10, 5))
        tk.Label(top, text="Combo Finder", font=("Arial", 16, "bold")).pack(
            side="left")
        tk.Label(top, text="Which order of abilities deals the most "
                 "damage?").pack(side="left", padx=10)
        self.try_tab = tk.Button(top, text="Try it yourself", width=15,
                                 command=lambda: self.set_mode("try"))
        self.try_tab.pack(side="right")
        self.watch_tab = tk.Button(top, text="Watch the search", width=15,
                                   command=lambda: self.set_mode("watch"))
        self.watch_tab.pack(side="right", padx=5)

    def add_slider(self, parent, name, label, low, high, step, value):
        scale = tk.Scale(parent, label=label, from_=low, to=high,
                         resolution=step, orient="horizontal", length=200,
                         command=self.slider_moved)
        scale.set(value)
        # Give the keyboard back to the window, so Space and Right still work.
        scale.bind("<ButtonRelease-1>", lambda event: self.root.focus_set())
        scale.pack()
        self.sliders[name] = scale

    def build_settings(self, body):
        panel = tk.Frame(body)
        panel.pack(side="left", fill="y")
        self.sliders = {}

        enemy = tk.LabelFrame(panel, text="Enemy", padx=5, pady=5)
        enemy.pack(fill="x")
        row = tk.Frame(enemy)
        row.pack()
        for name in ENEMIES:
            tk.Button(row, text=name, width=7,
                      command=lambda n=name: self.use_enemy(n)).pack(
                side="left", padx=2)
        hp, armor, mr = ENEMIES["Fighter"]
        self.add_slider(enemy, "hp", "Health", 400, 5000, 100, hp)
        self.add_slider(enemy, "armor", "Armor", 0, 300, 10, armor)
        self.add_slider(enemy, "mr", "Magic resist", 0, 300, 10, mr)

        akali = tk.LabelFrame(panel, text="Akali, level 11", padx=5, pady=5)
        akali.pack(fill="x", pady=(5, 0))
        self.add_slider(akali, "ap", "Ability power", 0, 600, 10, 150)
        self.add_slider(akali, "energy", "Starting energy", 0, 200, 10, 200)

        limits = tk.LabelFrame(panel, text="Limits", padx=5, pady=5)
        limits.pack(fill="x", pady=(5, 0))
        self.add_slider(limits, "time_limit", "Time (seconds)", 1, 6, 0.5, 4)
        self.add_slider(limits, "max_steps", "Combo length (steps)", 1, 7, 1, 6)

    def build_middle(self, body):
        middle = tk.Frame(body)
        middle.pack(side="left", padx=10, fill="y")

        self.status = tk.Label(middle, text="", anchor="w")
        self.status.pack(fill="x")
        self.board = tk.Canvas(middle, width=BOARD_W, height=BOARD_H,
                               bg="white", highlightthickness=1,
                               highlightbackground="grey")
        self.board.pack(pady=5)
        self.board.bind("<Button-1>", self.click_board)
        self.message = tk.Label(middle, text="", wraplength=BOARD_W,
                                justify="left", anchor="w", height=2)
        self.message.pack(fill="x")

        tk.Label(middle, text="After an ability hits, the next AA deals bonus "
                 "damage. R2 hits harder the more health the enemy has lost.",
                 fg="grey30", wraplength=BOARD_W, justify="left").pack(
            anchor="w")

        # The watch buttons and the try buttons take turns in this frame.
        self.controls = tk.Frame(middle, height=80)
        self.controls.pack(fill="x", pady=(5, 0))
        self.controls.pack_propagate(False)

        self.watch_bar = tk.Frame(self.controls)
        self.play_button = tk.Button(self.watch_bar, text="Play", width=8,
                                     command=self.toggle_play)
        self.step_button = tk.Button(self.watch_bar, text="Step", width=8,
                                     command=self.step_once)
        self.skip_button = tk.Button(self.watch_bar, text="Skip to answer",
                                     command=self.skip_to_answer)
        restart = tk.Button(self.watch_bar, text="Restart", width=8,
                            command=self.restart_search)
        for button in (self.play_button, self.step_button, self.skip_button,
                       restart):
            button.pack(side="left", padx=(0, 5), anchor="s")
        self.speed = tk.Scale(self.watch_bar, label="Speed", from_=1, to=6,
                              orient="horizontal", length=120)
        self.speed.set(2)
        self.speed.bind("<ButtonRelease-1>", lambda event: self.root.focus_set())
        self.speed.pack(side="right")

        self.try_bar = tk.Frame(self.controls)
        for words, action in (("Check my combo", self.check_mine),
                              ("Undo", self.undo_mine),
                              ("Clear", self.clear_mine)):
            tk.Button(self.try_bar, text=words, command=action).pack(
                side="left", padx=(0, 5), anchor="s")

    def build_results(self, body):
        panel = tk.Frame(body)
        panel.pack(side="left", fill="y")

        best = tk.LabelFrame(panel, text="Best combo so far", padx=5, pady=5)
        best.pack(fill="x")
        self.best_label = tk.Label(best, text="", font=("Arial", 11, "bold"),
                                   fg=GOOD, width=24, wraplength=190,
                                   justify="left", anchor="w", height=2)
        self.best_label.pack(fill="x")
        self.best_detail = tk.Label(best, text="", anchor="w")
        self.best_detail.pack(fill="x")

        work = tk.LabelFrame(panel, text="Search work", padx=5, pady=5)
        work.pack(fill="x", pady=(5, 0))
        self.work_label = tk.Label(work, text="", justify="left", anchor="w")
        self.work_label.pack(fill="x")
        self.prune = tk.BooleanVar(value=True)
        tk.Checkbutton(work, text="Skip hopeless branches",
                       variable=self.prune, command=self.restart_search).pack(
            anchor="w")

        compare = tk.LabelFrame(panel, text="Damage compared", padx=5, pady=5)
        compare.pack(fill="x", pady=(5, 0))
        self.compare_labels = {}
        for name in ("Greedy", "Backtracking", "You"):
            label = tk.Label(compare, text="", justify="left", anchor="w",
                             wraplength=190)
            label.pack(fill="x", pady=3)
            self.compare_labels[name] = label

    # ------------------------------------------------------ starting over

    def slider_moved(self, value):
        if self.ready:
            self.reset()

    def reset(self):
        """A setting changed, so every earlier result is out of date."""
        values = {name: s.get() for name, s in self.sliders.items()}
        self.settings = engine.make_settings(**values)
        self.greedy_path, self.greedy_state = engine.greedy_combo(self.settings)
        self.answer = None                      # (path, state) once known
        self.mine = []                          # the player's actions
        self.my_states = [engine.start_state(self.settings)]
        self.restart_search()

    def use_enemy(self, name):
        self.ready = False                      # one reset, not three
        for slider, value in zip(("hp", "armor", "mr"), ENEMIES[name]):
            self.sliders[slider].set(value)
        self.ready = True
        self.reset()

    def restart_search(self):
        self.pause()
        self.events = engine.search(self.settings, self.prune.get())
        self.finished = False
        self.state = engine.start_state(self.settings)
        self.best = ([], self.state)
        self.tries = self.cuts = 0
        self.cells = {}                         # (step, key) -> (look, words)
        self.set_mode(self.mode)

    def set_mode(self, mode):
        self.pause()
        self.mode = mode
        watching = mode == "watch"
        self.watch_tab.config(relief="sunken" if watching else "raised")
        self.try_tab.config(relief="raised" if watching else "sunken")
        self.watch_bar.pack_forget()
        self.try_bar.pack_forget()
        bar = self.watch_bar if watching else self.try_bar
        bar.pack(fill="both", expand=True)
        if not watching:
            self.describe_mine()
        elif self.tries:
            self.say("Search paused. Press Play to carry on."
                     if not self.finished else self.final_words())
        else:
            self.say("Press Play. Each column is one step of the combo, and "
                     "each row is an action to try there.")
        self.draw()

    def say(self, words, colour="black"):
        self.message.config(text=words, fg=colour)

    # ------------------------------------------------------ mode 1: search

    def toggle_play(self):
        if self.mode != "watch" or self.finished:
            return
        if self.timer:
            self.pause()
            self.draw()
        else:
            self.play_button.config(text="Pause")
            self.tick()

    def pause(self):
        if self.timer:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.play_button.config(text="Play")

    def tick(self):
        """One frame of the animation, then book the next one."""
        count, delay = SPEEDS[int(self.speed.get())]
        for _ in range(count):
            self.next_event()
        self.draw()
        if self.finished:
            self.pause()
        else:
            self.timer = self.root.after(delay, self.tick)

    def step_once(self):
        if self.mode != "watch" or self.finished:
            return
        self.pause()
        self.next_event()
        self.draw()

    def skip_to_answer(self):
        """Run the rest of the search in short bursts so the window never
        freezes."""
        if self.finished:
            return
        self.pause()
        self.play_button.config(text="Pause")   # Play or Space stops the skip
        self.burst()

    def burst(self):
        stop = time.perf_counter() + 0.03
        while not self.finished and time.perf_counter() < stop:
            self.next_event()
        self.draw()
        self.timer = None
        if self.finished:
            self.play_button.config(text="Play")
        else:
            self.timer = self.root.after(5, self.burst)

    def next_event(self):
        """Take one event from the search and record what it means."""
        if self.finished:
            return
        event = next(self.events)
        kind, step, key = event["kind"], event["step"], event["key"]
        self.state = event["state"]

        if kind == "blocked":
            self.cells[(step, key)] = ("blocked", event["reason"])
            self.say(f"Step {step + 1}: {key} is not allowed "
                     f"({self.explain(event['reason'])}).", BAD)
        elif kind == "try":
            self.tries += 1
            self.cells[(step, key)] = ("now", self.hit_words(key, event["hit"]))
            self.say(f"Step {step + 1}: try {key}, "
                     f"{engine.ACTIONS[key]['name']}. "
                     f"Total is now {self.state['damage']:,} damage.")
        elif kind == "best":
            self.best = (event["path"], event["state"])
            self.say(f"New best: {' > '.join(event['path'])} for "
                     f"{event['state']['damage']:,} damage.", GOOD)
        elif kind == "cut":
            self.cuts += 1
            self.say("Skip this branch: even with perfect hits it cannot beat "
                     f"{self.best[1]['damage']:,} damage"
                     f" in {self.best[1]['time']:.2f} s.")
        elif kind == "undo":
            # Everything tried after this step is forgotten.
            for later in range(step + 1, self.settings["max_steps"]):
                for other in KEYS:
                    self.cells.pop((later, other), None)
            self.cells[(step, key)] = ("undone", "undone")
            self.say(f"Undo {key} at step {step + 1} and go back to "
                     f"{self.state['damage']:,} damage.")
        elif kind == "done":
            self.finished = True
            self.answer = (event["path"], event["state"])
            self.show_path(event["path"])
            self.say(self.final_words(), GOOD)

    def show_path(self, path):
        """Fill the board with one finished combo."""
        self.cells = {}
        state = engine.start_state(self.settings)
        for step, key in enumerate(path):
            after = engine.use_action(key, state, self.settings)
            self.cells[(step, key)] = (
                "now", self.hit_words(key, after["damage"] - state["damage"]))
            state = after
        self.state = state

    def final_words(self):
        path, state = self.answer
        if not path:
            return "No action is possible with these limits. Give Akali more time."
        words = f"Every useful order was checked. Best: {' > '.join(path)}."
        if state["hp"] == 0:
            return words + f" The enemy is down in {state['time']:.2f} s."
        extra = state["damage"] - self.greedy_state["damage"]
        if extra > 0:
            return words + f" That is {extra:,} more damage than greedy."
        return words + " Greedy found the same damage this time."

    def hit_words(self, key, hit):
        return "+energy" if engine.ACTIONS[key]["type"] == "none" else f"{hit:,}"

    def explain(self, reason):
        if reason == "used":
            return "already used in this combo"
        if reason == "energy":
            return "not enough energy"
        if reason == "time":
            return "it would finish after the time limit"
        return f"it {reason} first"

    # ------------------------------------------------------ mode 2: player

    def click_board(self, event):
        """Turn a click into a row, and add that action to the combo."""
        if self.mode != "try" or event.y < TOP:
            return
        row = int((event.y - TOP) // ROW_H)
        if row >= len(KEYS):
            return
        key, state = KEYS[row], self.my_states[-1]
        if state["hp"] == 0:
            self.say("The enemy is already down. Press Check my combo.", NOTE)
            return
        if len(self.mine) == self.settings["max_steps"]:
            self.say("Your combo is full. Undo a step or press "
                     "Check my combo.", NOTE)
            return
        reason = engine.why_blocked(key, state, self.settings)
        if reason:
            self.say(f"{key} is not allowed: {self.explain(reason)}.", BAD)
            return
        self.mine.append(key)
        self.my_states.append(engine.use_action(key, state, self.settings))
        self.describe_mine()
        self.draw()

    def undo_mine(self):
        if self.mode == "try" and self.mine:
            self.mine.pop()
            self.my_states.pop()
            self.describe_mine()
            self.draw()

    def clear_mine(self):
        self.mine = []
        self.my_states = self.my_states[:1]
        self.describe_mine()
        self.draw()

    def describe_mine(self):
        if not self.mine:
            self.say("Click a row to choose your first action. The blue "
                     "numbers show what each one would deal next.")
            return
        state = self.my_states[-1]
        self.say(f"Your combo: {' > '.join(self.mine)}. {state['damage']:,} "
                 f"damage in {state['time']:.2f} s.", NOTE)

    def check_mine(self):
        if not self.mine:
            self.say("Choose at least one action before checking.", BAD)
            return
        if self.answer is None:
            path, state, _ = engine.solve(self.settings)
            self.answer = (path, state)
        path, best = self.answer
        state = self.my_states[-1]
        if state["damage"] == best["damage"] and state["time"] == best["time"]:
            self.say("Perfect. No legal combo beats yours.", GOOD)
        elif state["damage"] == best["damage"]:
            self.say(f"Same damage as the best combo, but {' > '.join(path)} "
                     f"does it in {best['time']:.2f} s instead of "
                     f"{state['time']:.2f} s.", NOTE)
        else:
            percent = 100 * state["damage"] // best["damage"]
            self.say(f"You reached {percent}% of the best possible damage. "
                     f"The best is {' > '.join(path)}.", NOTE)
        self.draw()

    # ------------------------------------------------------ drawing

    def draw(self):
        # The two modes keep separate states, so switching tabs never changes
        # the paused search.
        if self.mode == "try":
            state, cells = self.my_states[-1], self.my_cells()
        else:
            state, cells = self.state, self.cells
        self.draw_status(state)
        self.draw_board(cells)
        self.draw_results()
        button_state = "disabled" if self.finished else "normal"
        for button in (self.play_button, self.step_button, self.skip_button):
            button.config(state=button_state)

    def my_cells(self):
        """Board contents for the player: past choices, then a preview."""
        cells = {}
        for step, key in enumerate(self.mine):
            hit = self.my_states[step + 1]["damage"] - self.my_states[step]["damage"]
            cells[(step, key)] = ("mine", self.hit_words(key, hit))
        state, step = self.my_states[-1], len(self.mine)
        if step < self.settings["max_steps"] and state["hp"] > 0:
            for key in KEYS:
                reason = engine.why_blocked(key, state, self.settings)
                if reason:
                    cells[(step, key)] = ("blocked", reason)
                else:
                    after = engine.use_action(key, state, self.settings)
                    hit = after["damage"] - state["damage"]
                    cells[(step, key)] = ("option", self.hit_words(key, hit))
        return cells

    def draw_status(self, state):
        """Enemy health, energy and time used, as one line of text."""
        settings = self.settings
        full_energy = max(settings["energy"], engine.START_ENERGY)
        self.status.config(
            text=f"Enemy health: {state['hp']:,} / {settings['hp']:,}"
                 f"        Energy: {state['energy']} / {full_energy}"
                 f"        Time used: {state['time']:.2f} / "
                 f"{settings['time_limit']:g} s")

    def draw_board(self, cells):
        board = self.board
        board.delete("all")
        columns = self.settings["max_steps"]
        col_w = min((BOARD_W - LEFT) / columns, 120)

        for step in range(columns):
            board.create_text(LEFT + (step + 0.5) * col_w, 13,
                              text=f"Step {step + 1}")
        for row, key in enumerate(KEYS):
            y = TOP + row * ROW_H
            board.create_text(6, y + ROW_H / 2 - 8, text=key, anchor="w",
                              font=("Arial", 11, "bold"))
            board.create_text(6, y + ROW_H / 2 + 10, anchor="w",
                              text=engine.ACTIONS[key]["name"],
                              fill="grey30", font=("Arial", 8))
            for step in range(columns):
                look, words = cells.get((step, key), ("empty", ""))
                self.draw_cell(LEFT + step * col_w, y,
                               LEFT + (step + 1) * col_w, y + ROW_H,
                               look, words)

    def draw_cell(self, x1, y1, x2, y2, look, words):
        fill, ink = LOOKS[look]
        strong = look in ("now", "mine", "option") and words != "+energy"
        self.board.create_rectangle(x1, y1, x2, y2, fill=fill, outline="grey")
        self.board.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=words,
                               fill=ink, font=("Arial", 11 if strong else 8,
                                               "bold" if strong else "normal"))

    def draw_results(self):
        path, state = self.best
        if path:
            self.best_label.config(text=" > ".join(path))
            self.best_detail.config(
                text=f"{state['damage']:,} damage in {state['time']:.2f} s")
        else:
            self.best_label.config(text="None yet")
            self.best_detail.config(text="Start the search to find one")
        self.work_label.config(text=f"{self.tries:,} actions tried\n"
                                    f"{self.cuts:,} branches skipped")

        mine = self.my_states[-1]["damage"] if self.mine else None
        best = self.answer[1]["damage"] if self.answer else None
        rows = (("Greedy", self.greedy_state["damage"], self.greedy_path),
                ("Backtracking", best, self.answer[0] if self.answer else []),
                ("You", mine, self.mine))
        waiting = {"Backtracking": "finish the search first",
                   "You": "build one in Try it yourself"}
        for label, value, combo in rows:
            if value is None:
                text = f"{label}: {waiting[label]}"
            else:
                text = (f"{label}: {value:,} damage\n"
                        f"{' > '.join(combo) or 'No legal action'}")
            self.compare_labels[label].config(text=text)


def main():
    root = tk.Tk()
    ComboFinder(root)
    root.mainloop()


if __name__ == "__main__":
    main()