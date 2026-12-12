import sqlite3
import requests

SEASON = 2025

connection = sqlite3.connect("league_lens.db")
connection.row_factory = sqlite3.Row

# Get every player currently on the roster
players = connection.execute("""
    SELECT Players.player_id, Players.name
    FROM Players
    JOIN RosterEntries
    ON Players.player_id = RosterEntries.player_id
""").fetchall()

for player in players:

    player_id = player["player_id"]
    name = player["name"]

    print("\nUpdating:", name)

    url = f"https://api.sleeper.com/stats/nfl/player/{player_id}"

    parameters = {
        "season": SEASON,
        "season_type": "regular",
        "grouping": "season"
    }

    try:
        response = requests.get(
            url,
            params=parameters,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            stats = data.get("stats", data)
        else:
            stats = {}

        # Save statistics in the database
        connection.execute("""
            UPDATE Players
            SET
                passing_yards = ?,
                passing_tds = ?,
                interceptions = ?,
                rushing_yards = ?,
                rushing_tds = ?,
                receiving_yards = ?,
                receiving_tds = ?,
                receptions = ?,
                fumbles_lost = ?
            WHERE player_id = ?
        """, (
            stats.get("pass_yd", 0) or 0,
            stats.get("pass_td", 0) or 0,
            stats.get("pass_int", 0) or 0,
            stats.get("rush_yd", 0) or 0,
            stats.get("rush_td", 0) or 0,
            stats.get("rec_yd", 0) or 0,
            stats.get("rec_td", 0) or 0,
            stats.get("rec", 0) or 0,
            stats.get("fum_lost", 0) or 0,
            player_id
        ))

        print("Receiving yards:", stats.get("rec_yd", 0))
        print("Receiving TDs:", stats.get("rec_td", 0))
        print("Receptions:", stats.get("rec", 0))
        print("Database updated!")

    except requests.RequestException as error:
        print("Could not retrieve statistics:", error)

connection.commit()
connection.close()

print("\nAll available player statistics have been processed.")
