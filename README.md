# League Lens

League Lens is a web app which uses Flask and SQLite for fantasy football. You can search for players, then add them to your roster and then compare two players that are rostered on your team. The scoring rule is set to full ppr (points per reception). 
## How to run

```
pip install -r requirements.txt
python init_db.py      (only needed if league_lens.db doesn't exist yet)
python app.py
```

Then open http://127.0.0.1:5000. Run commands from inside the FinalProject folder.

## Pages

- Home
- Player Lookup (search form, add to roster)
- My Roster (Jinja page from the database, JavaScript position filter, remove button)
- Comparison (pick two roster players)

## External API: Sleeper

Docs: https://docs.sleeper.com/

- Player name, position, and team come from `https://api.sleeper.app/v1/players/nfl`
- 2025 regular season stats come from `https://api.sleeper.com/stats/nfl/player/<player_id>`
  (fields used: pass_yd, pass_td, pass_int, rush_yd, rush_td, rec_yd, rec_td, rec, fum_lost)

The stats endpoint is not in the official docs as far as I could tell, so I
checked it by hand by looking at the saved values for the players Justin Jefferson and Ja"mmar Chase

## Database (3 related tables)

- Rosters (roster_id PK, roster_name)
- Players (player_id PK, name, position, team, season, and the stat columns)
- RosterEntries (entry_id PK, roster_id FK -> Rosters, player_id FK -> Players)

**What is saved:** when you add a player, their info and 2025 stats are saved
in Players, and a row is added to RosterEntries to put them on the roster.

**What happens when you drop a player:** only the RosterEntries row is deleted.
The player and their stats stay saved in Players, so adding them back is fast
and nothing is lost.

## Scoring rule (full PPR, 2025 season only)

- Passing yards: 0.04 per yard
- Passing TD: 4
- Interception: -2
- Rushing yards: 0.1 per yard
- Rushing TD: 6
- Receiving yards: 0.1 per yard
- Receiving TD: 6
- Reception: 1
- Lost fumble: -2

## Example (worked out by hand)

Drake Maye, 2025: 4394 pass yds, 31 pass TD, 8 INT, 450 rush yds, 4 rush TD,
2 rec yds, 1 reception, 3 lost fumbles.

175.76 + 124 - 16 + 45 + 24 + 0.2 + 1 - 6 = **347.96**

Bo Nix, 2025: 157.24 + 100 - 22 + 35.6 + 30 - 4 = **296.84**

So in the comparison page Maye beats Nix by 51.12 points. `test_scoring.py`
checks that the app gives the same numbers as the hand calculation.

## Not included yet

Draft grades, lineup recommendations, and opponent rosters. I want the core
roster + comparison working first.
