import sqlite3
 
# Connect to the database
connection = sqlite3.connect("league_lens.db")
 
# Enable foreign keys
connection.execute("PRAGMA foreign_keys = ON")
 
cursor = connection.cursor()
 
# TABLE 1: Rosters
cursor.execute("""
CREATE TABLE IF NOT EXISTS Rosters (
    roster_id INTEGER PRIMARY KEY AUTOINCREMENT,
    roster_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
 
# TABLE 2: Players
cursor.execute("""
CREATE TABLE IF NOT EXISTS Players (
    player_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    position TEXT,
    team TEXT,
    season INTEGER,
    passing_yards REAL DEFAULT 0,
    passing_tds REAL DEFAULT 0,
    interceptions REAL DEFAULT 0,
    rushing_yards REAL DEFAULT 0,
    rushing_tds REAL DEFAULT 0,
    receiving_yards REAL DEFAULT 0,
    receiving_tds REAL DEFAULT 0,
    receptions REAL DEFAULT 0,
    fumbles_lost REAL DEFAULT 0
)
""")
 
# TABLE 3: Roster Entries
cursor.execute("""
CREATE TABLE IF NOT EXISTS RosterEntries (
    entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
    roster_id INTEGER NOT NULL,
    player_id TEXT NOT NULL,
    date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 
    FOREIGN KEY (roster_id) REFERENCES Rosters(roster_id),
    FOREIGN KEY (player_id) REFERENCES Players(player_id),
 
    UNIQUE (roster_id, player_id)
)
""")
 
# Create a default roster
cursor.execute("""
INSERT INTO Rosters (roster_name)
SELECT 'My Fantasy Roster'
WHERE NOT EXISTS (
    SELECT 1 FROM Rosters
)
""")
 
# Save changes
connection.commit()
 
# Close database connection
connection.close()
 
print("Database created successfully!")
print("Three tables created: Rosters, Players, RosterEntries")

