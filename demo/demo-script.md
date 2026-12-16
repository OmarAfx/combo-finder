# Combo Finder demo video script (about 90 seconds)

Before recording: open the app with `python app.py` and leave it on the default settings (Fighter, 150 ability power, 200 energy, 4 s, 6 steps). Set Speed to 3.

The left column says what to do, the right column what to say. Say it in your own way; you don't need to read it word for word.

| Time | Do | Say |
|---|---|---|
| 0:00 to 0:10 | Show the whole window. | "This is Combo Finder. It answers one question from League of Legends: in a short fight, which order of Akali's abilities deals the most damage?" |
| 0:10 to 0:20 | Point at the rows, then the columns of the board. | "Each row is an action and each column is one step of the combo. The left side sets the enemy and the limits: energy, time and combo length." |
| 0:20 to 0:25 | Point at Greedy under Damage compared. | "The obvious way is greedy: always take the biggest hit right now. That gets 969 damage." |
| 0:25 to 0:45 | Press Play. Let it run for a few seconds, then press Pause. Point at a red cell and a grey cell. | "Backtracking tries an action, explores everything after it, then undoes it and tries the next one. Red cells are actions that aren't allowed, like not enough energy. Grey means it undid that choice." |
| 0:45 to 0:55 | Point at Search work and the checkbox. | "It also skips hopeless branches. If even perfect hits can't beat the best combo so far, it doesn't explore that branch." |
| 0:55 to 1:05 | Press Skip to answer. Point at the message and the chart. | "The best combo is R1, Q, auto attack, Q, auto attack, R2: 1,119 damage, 150 more than greedy. It saves R2 for last because R2 hits harder when the enemy is low." |
| 1:05 to 1:20 | Click Try it yourself. Click R2 (it gets refused), then R1, Q, AA. Press Check my combo. | "In Try it yourself I can build my own combo. R2 is refused because it needs R1 first. The blue numbers show what each action would deal next. Checking shows how close I got to the best." |
| 1:20 to 1:30 | Click Tank, then go back to Watch the search and press Skip to answer. | "If I change the enemy, everything is worked out again for the new settings. That's Combo Finder." |

Tips:
- Record with Windows' Snipping Tool (Win + Shift + R) or Xbox Game Bar (Win + G).
- Keep it between 30 and 120 seconds; this script is about 90.
- If you run long, cut the Tank part at the end.
