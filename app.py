import sqlite3
import requests

from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

#Sleeper API settings (docs: https://docs.sleeper.com/)
PLAYER_API_URL = "https://api.sleeper.app/v1/players/nfl"
STATS_API_URL = "https://api.sleeper.com/stats/nfl/player"

SEASON = 2025

#the big players list from sleeper. we only download it once
#and keep it here so searching and adding is faster
all_players_cache = None

#Database connection

def get_db_connection():
    connection = sqlite3.connect("league_lens.db")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

#Get Data From Sleeper API

def get_all_players():
    global all_players_cache

    if all_players_cache is None:
        response = requests.get(PLAYER_API_URL, timeout=60)
        response.raise_for_status()
        all_players_cache = response.json()

    return all_players_cache


def get_player_stats(player_id):
    url = f"{STATS_API_URL}/{player_id}"

    parameters = {
        "season": SEASON,
        "season_type": "regular",
        "grouping": "season"
    }

    response = requests.get(url, params=parameters, timeout=30)
    response.raise_for_status()

    data = response.json()

    if isinstance(data, dict):
        return data.get("stats", data)

    return {}

#Full PPR Scoring System

def calculate_fantasy_points(player):
    points = (
        (player["passing_yards"] or 0) * 0.04
        + (player["passing_tds"] or 0) * 4
        - (player["interceptions"] or 0) * 2
        + (player["rushing_yards"] or 0) * 0.1
        + (player["rushing_tds"] or 0) * 6
        + (player["receiving_yards"] or 0) * 0.1
        + (player["receiving_tds"] or 0) * 6
        + (player["receptions"] or 0) * 1
        - (player["fumbles_lost"] or 0) * 2
    )

    return round(points, 2)


def has_no_stats(player):
    #true if every stat is zero
    total = (
        player["passing_yards"] + player["passing_tds"]
        + player["interceptions"] + player["rushing_yards"]
        + player["rushing_tds"] + player["receiving_yards"]
        + player["receiving_tds"] + player["receptions"]
        + player["fumbles_lost"]
    )
    return total == 0


#get the players on the roster
def get_roster_players(connection):
    roster = connection.execute(
        "SELECT roster_id FROM Rosters LIMIT 1"
    ).fetchone()

    if not roster:
        return []

    return connection.execute("""
        SELECT Players.*
        FROM Players
        JOIN RosterEntries
        ON Players.player_id = RosterEntries.player_id
        WHERE RosterEntries.roster_id = ?
        ORDER BY Players.name
    """, (roster["roster_id"],)).fetchall()

#Home Page

@app.route("/")
def home():
    return render_template("index.html")

#Player Lookup

@app.route("/lookup", methods=["GET", "POST"])
def lookup():
    results = []
    search_name = ""
    error = None

    if request.method == "POST":
        search_name = request.form.get("player_name", "").strip()

        if search_name:
            try:
                all_players = get_all_players()

                for player_id, player in all_players.items():
                    first_name = player.get("first_name") or ""
                    last_name = player.get("last_name") or ""
                    full_name = (first_name + " " + last_name).strip()

                    if search_name.lower() in full_name.lower():
                        if player.get("position") in ["QB", "RB", "WR", "TE", "K", "DEF"]:
                            results.append({
                                "player_id": player_id,
                                "name": full_name,
                                "position": player.get("position"),
                                "team": player.get("team")
                            })

                    if len(results) >= 20:
                        break

            except requests.RequestException as e:
                print("Lookup API error:", e)
                error = "Unable to connect to the player API."

    return render_template(
        "lookup.html",
        results=results,
        search_name=search_name,
        error=error
    )

#Add and Save Player Statistics

@app.route("/add_player/<player_id>", methods=["POST"])
def add_player(player_id):
    connection = None

    try:
        all_players = get_all_players()
        player = all_players.get(player_id)

        if not player:
            return redirect(url_for("lookup"))

        name = (
            (player.get("first_name") or "") + " " +
            (player.get("last_name") or "")
        ).strip()

        position = player.get("position")
        team = player.get("team")

        # 2025 season stats from the stats endpoint
        stats = get_player_stats(player_id)

        # match sleeper's field names to our database columns
        passing_yards = stats.get("pass_yd", 0) or 0
        passing_tds = stats.get("pass_td", 0) or 0
        interceptions = stats.get("pass_int", 0) or 0
        rushing_yards = stats.get("rush_yd", 0) or 0
        rushing_tds = stats.get("rush_td", 0) or 0
        receiving_yards = stats.get("rec_yd", 0) or 0
        receiving_tds = stats.get("rec_td", 0) or 0
        receptions = stats.get("rec", 0) or 0
        fumbles_lost = stats.get("fum_lost", 0) or 0

        connection = get_db_connection()

        # insert the or update Player if they are already saved
        connection.execute("""
            INSERT INTO Players (
                player_id, name, position, team, season,
                passing_yards, passing_tds, interceptions,
                rushing_yards, rushing_tds,
                receiving_yards, receiving_tds, receptions,
                fumbles_lost
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(player_id) DO UPDATE SET
                name = excluded.name,
                position = excluded.position,
                team = excluded.team,
                season = excluded.season,
                passing_yards = excluded.passing_yards,
                passing_tds = excluded.passing_tds,
                interceptions = excluded.interceptions,
                rushing_yards = excluded.rushing_yards,
                rushing_tds = excluded.rushing_tds,
                receiving_yards = excluded.receiving_yards,
                receiving_tds = excluded.receiving_tds,
                receptions = excluded.receptions,
                fumbles_lost = excluded.fumbles_lost
        """, (
            player_id, name, position, team, SEASON,
            passing_yards, passing_tds, interceptions,
            rushing_yards, rushing_tds,
            receiving_yards, receiving_tds, receptions,
            fumbles_lost
        ))

        # put player on the roster
        roster = connection.execute(
            "SELECT roster_id FROM Rosters LIMIT 1"
        ).fetchone()

        if roster:
            connection.execute("""
                INSERT OR IGNORE INTO RosterEntries (roster_id, player_id)
                VALUES (?, ?)
            """, (roster["roster_id"], player_id))

        connection.commit()

    except requests.RequestException as e:
        print("Sleeper API error:", e)
        return redirect(url_for("lookup"))

    finally:
        if connection:
            connection.close()

    return redirect(url_for("roster"))

#My Roster

@app.route("/roster")
def roster():
    connection = get_db_connection()
    rows = get_roster_players(connection)
    connection.close()

    # add fantasy points to each player
    players = []
    for row in rows:
        player = dict(row)
        player["fantasy_points"] = calculate_fantasy_points(player)
        players.append(player)

    return render_template("roster.html", players=players)

# DROP PLAYER FROM ROSTER

@app.route("/drop_player/<player_id>", methods=["POST"])
def drop_player(player_id):
    connection = get_db_connection()

    roster = connection.execute(
        "SELECT roster_id FROM Rosters LIMIT 1"
    ).fetchone()

    if roster:
        connection.execute("""
            DELETE FROM RosterEntries
            WHERE roster_id = ? AND player_id = ?
        """, (roster["roster_id"], player_id))

    connection.commit()
    connection.close()

    return redirect(url_for("roster"))

# Player Comparison

@app.route("/comparison", methods=["GET", "POST"])
def comparison():
    connection = get_db_connection()
    players = get_roster_players(connection)
    connection.close()

    player1 = None
    player2 = None
    error = None

    if request.method == "POST":
        player1_id = request.form.get("player1")
        player2_id = request.form.get("player2")

        if not player1_id or not player2_id:
            error = "Please select two players."

        elif player1_id == player2_id:
            error = "Please select two different players."

        else:
            for player in players:
                if player["player_id"] == player1_id:
                    player1 = dict(player)
                if player["player_id"] == player2_id:
                    player2 = dict(player)

            if not player1 or not player2:
                error = "Please select players from your roster."
                player1 = None
                player2 = None

            else:
                player1["fantasy_points"] = calculate_fantasy_points(player1)
                player2["fantasy_points"] = calculate_fantasy_points(player2)
                player1["no_stats"] = has_no_stats(player1)
                player2["no_stats"] = has_no_stats(player2)

    return render_template(
        "comparison.html",
        players=players,
        player1=player1,
        player2=player2,
        error=error
    )


if __name__ == "__main__":
    app.run(debug=True)
