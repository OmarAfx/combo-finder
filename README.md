# Combo Finder

**CISC-121 | Queen's University**

## Demo Video

[Watch the trimmed demo video](demo/demo.mp4) (90 seconds)

## Project Description

Combo Finder is an interactive simulator that shows how **backtracking** solves a question from League of Legends: in a short fight, which order of Akali's abilities deals the most damage?

Taking the biggest hit first (a **greedy** strategy) feels right, but it can miss the best result. With the default Fighter settings, greedy deals **969 damage** and backtracking finds **1,119 damage**. The app lets you watch the search try, undo, and skip combos on a board, much like the N-Queens example from class, and then build your own combo to see how close you get.

It is designed for students learning backtracking and for players interested in why different combos work.

## Screenshots

*Figure 1: The search in progress. Green is the current combo, grey is undone, and red text explains why an action is blocked.*

![Search in progress](screenshots/search.png)

*Figure 2: The finished search compared with greedy.*

![Finished search](screenshots/answer.png)

*Figure 3: Building your own combo. Yellow is your combo so far, and the blue numbers show what each action would deal next.*

![Try it yourself](screenshots/try-it.png)

## Features

- Watch the backtracking search with Play, Pause, Step, Restart and a speed slider, or skip to the answer.
- Read a plain-language sentence explaining each search event: try, blocked, undo, skip or new best.
- Build your own combo by clicking, undo choices and compare your score with the best possible one.
- Compare greedy, backtracking and your own combo side by side.
- Change the enemy, ability power, starting energy, time limit and combo length.
- Turn branch skipping (pruning) on or off to compare search effort.

Keyboard: `Space` plays or pauses, `Right arrow` steps, and `Backspace` undoes your last action in Try it yourself.

## Technologies Used

- Python 3
- Tkinter (Python's standard GUI toolkit; no third-party Python packages)

## Installation and Running the Application

Use Python 3 with Tkinter installed.

1. Clone the repository: `git clone https://github.com/OmarAfx/combo-finder.git`
2. Open the folder: `cd combo-finder`
3. Start the app: `python app.py` (or `python3 app.py` on macOS/Linux).
4. Optionally run the tests: `python test_engine.py`

## How It Works

| File | Purpose |
| --- | --- |
| `engine.py` | Damage rules, greedy strategy and backtracking search |
| `app.py` | Tkinter interface and the two modes |
| `test_engine.py` | Automated tests |

The backtracking search repeats three moves:

1. **Choose** a legal action and add it to the path.
2. **Explore** everything that can follow it, using recursion.
3. **Undo** it using `path.pop()` and try the next action.

`search()` is a generator. Its `yield` events let the interface draw the search one step at a time.

**Pruning:** Before exploring a branch, the search estimates the most damage the remaining steps could add if energy and time did not matter. If even this optimistic bound cannot improve the best combo, it skips the branch. With the default settings, this reduces tried actions from **7,452** to **1,648** without changing the result.

**Simplifications:** Akali is level 11 with fixed ability ranks. Every ability is assumed to hit, energy does not regenerate, and items and runes are excluded. The passive's base damage and some action timings are estimates. This is an educational model, not an exact reproduction of the current game.

## Testing

Run `python test_engine.py` to execute **14 automated tests** covering unit, boundary, negative and integration cases. The search is also compared with a separate brute-force implementation across **27 configurations**, with pruning on and off.

| Test Case | Type | Expected Result |
| --- | --- | --- |
| Q damage against 100 magic resistance | Unit | 132 damage |
| Use Q with 69 vs 70 energy | Boundary | Blocked, then allowed |
| R2 at 0%, 70% and 100% missing health | Boundary | 140, 420, 420 |
| R2 before R1 | Negative | Refused: needs R1 |
| Search compared with brute force | Integration | Same best damage and time |
| Pruning compared with no pruning | Integration | Fewer actions, same optimum |

The interface was also checked for issues involving tab switching, clipped combo text and stopping Skip to answer.

## Lessons Learned

Through this project, I gained a better understanding of how recursion and backtracking work in a practical application. Instead of only following the algorithm on paper, I could see it explore possibilities, undo decisions and eventually find the best solution.

I also learned the importance of keeping different parts of a program's state separate. The tab-switching issue showed how sharing state between two modes can create unexpected behaviour.

Connecting the recursive search to the graphical interface was especially challenging. Using a generator made it possible to pause between steps and visualize the algorithm clearly.

## Opportunities

- Add more champions by defining their actions and rules.
- Include items, runes and energy regeneration.
- Let the user select Akali's level and ability ranks.
- Explore smarter action ordering to find strong combos earlier and prune more branches.

## Wins

I am most proud of turning an algorithm from CISC-121 into an interactive project built around a game I am interested in. The simulator does more than display an answer: it makes the search process visible.

The difference between greedy and backtracking surprised me. Backtracking found a combo dealing **150 more damage**, and pruning reduced the number of attempted actions by about **78%**.

I am also proud of the automated testing: all **14 tests** pass, and the search matches brute force over **27 different configurations**.

## About the Developer

**Omar Afrah**, CISC-121, Queen's University

## Acknowledgements

- Ability data reference: [League of Legends Wiki — Akali](https://wiki.leagueoflegends.com/en-us/Akali), consulted December 2026.
- *League of Legends* and Akali are intellectual property of Riot Games. This student project is not affiliated with or endorsed by Riot Games.
