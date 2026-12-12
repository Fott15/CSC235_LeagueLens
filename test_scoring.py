# Tests the scoring rule against numbers I worked out by hand.
# Run it with:  python test_scoring.py

from app import calculate_fantasy_points

# Drake Maye 2025 (stats from the Sleeper API)
# 4394 pass yds * 0.04 = 175.76
# 31 pass TD * 4       = 124
# 8 INT * -2           = -16
# 450 rush yds * 0.1   = 45
# 4 rush TD * 6        = 24
# 2 rec yds * 0.1      = 0.2
# 1 reception * 1      = 1
# 3 lost fumbles * -2  = -6
# total = 347.96
maye = {
    "passing_yards": 4394, "passing_tds": 31, "interceptions": 8,
    "rushing_yards": 450, "rushing_tds": 4,
    "receiving_yards": 2, "receiving_tds": 0, "receptions": 1,
    "fumbles_lost": 3,
}

# Bo Nix 2025, also done by hand = 296.84
nix = {
    "passing_yards": 3931, "passing_tds": 25, "interceptions": 11,
    "rushing_yards": 356, "rushing_tds": 5,
    "receiving_yards": 0, "receiving_tds": 0, "receptions": 0,
    "fumbles_lost": 2,
}

print("Maye:", calculate_fantasy_points(maye), "(expected 347.96)")
print("Nix:", calculate_fantasy_points(nix), "(expected 296.84)")

assert calculate_fantasy_points(maye) == 347.96
assert calculate_fantasy_points(nix) == 296.84

print("All tests passed!")
