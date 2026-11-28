#Checks that each column has valid values and that related columns agree with each other
#Checks if every match that is tagged is in matches.csv
#Checks if the data tagged is correlated properly with the actual final score

import duckdb
import glob

con = duckdb.connect("soccer.duckdb")
#Puts any failed validation in a list if needed
failures = []

def check(name, bad_rows):
    rows = con.execute(f"SELECT event_id FROM stg_events WHERE {bad_rows}").fetchall()
    ids = [row[0] for row in rows]
    if ids:
        failures.append(name)
        print(f"FAIL {name}: {len(ids)} rows, e.g. {ids[:5]}")
    else:
        print(f"PASS {name}")



ZONES = """('def_left', 'def_center', 'def_right',
             'mid_left', 'mid_center', 'mid_right',
             'att_left', 'att_center', 'att_right')"""
TEAMS = "('us', 'opponent')"
HALVES = "(1, 2)"
EVENT_TYPES = """('turnover', 'shot', 'cross', 'pass', 'breakthrough',
                  'dribble', 'tackle', 'aerial_duel', 'foul')"""

TURNOVER_SUBTYPES = "('bad_pass', 'dispossessed', 'bad_touch')"
SHOT_SUBTYPES = "('open_play', 'free_kick', 'penalty')"
CROSS_SUBTYPES = "('open_play', 'free_kick', 'corner', 'throw_in')"
PASS_SUBTYPES = "('key_pass', 'buildup_pass', 'backside_six', 'progressive')"
AERIAL_SUBTYPES = "('goal_kick', 'long_ball', 'free_kick')"
FOUL_SUBTYPES = "('push', 'bad_tackle', 'hand_ball', 'other')"

TURNOVER_OUTCOMES = "('in_play', 'throw_in', 'goal_kick', 'corner', 'offside')"
SHOT_OUTCOMES = "('goal', 'save', 'off_target', 'blocked', 'post')"
CROSS_OUTCOMES = "('completed', 'cleared', 'blocked', 'out_of_play', 'goalie', 'untouched', 'offside')"
PASS_OUTCOMES = "('completed', 'incomplete', 'out_of_play', 'offside')"
WON_LOST = "('won', 'lost')"
FOUL_OUTCOMES = "('no_card', 'yellow', 'red')"

check("zone is valid", f"zone IS NULL OR zone NOT IN {ZONES}")
check("to_zone is valid", f"to_zone IS NOT NULL AND to_zone NOT IN {ZONES}")
check("team is valid", f"team IS NULL OR team NOT IN {TEAMS}")
check("half is valid", f"half IS NULL OR half NOT IN {HALVES}")
check("event_type is valid", f"event_type IS NULL OR event_type NOT IN {EVENT_TYPES}")
check("shot subtype is valid", f"event_type = 'shot' AND (subtype IS NULL OR subtype NOT IN {SHOT_SUBTYPES})")
check("turnover subtype is valid", f"event_type = 'turnover' AND (subtype IS NULL OR subtype NOT IN {TURNOVER_SUBTYPES})")
check("cross subtype is valid", f"event_type = 'cross' AND (subtype IS NULL OR subtype NOT IN {CROSS_SUBTYPES})")
check("pass subtype is valid", f"event_type = 'pass' AND (subtype IS NULL OR subtype NOT IN {PASS_SUBTYPES})")
check("aerial_duel subtype is valid", f"event_type = 'aerial_duel' AND (subtype IS NULL OR subtype NOT IN {AERIAL_SUBTYPES})")
check("foul subtype is valid", f"event_type = 'foul' AND (subtype IS NULL OR subtype NOT IN {FOUL_SUBTYPES})")
check("no subtype on breakthrough, dribble, tackle","event_type IN ('breakthrough', 'dribble', 'tackle') AND subtype IS NOT NULL")
check("opponent turnover is not dispossessed", "team = 'opponent' AND event_type = 'turnover' AND subtype = 'dispossessed'")
check("turnover outcome is valid", f"event_type = 'turnover' AND (outcome is NULL OR outcome NOT IN {TURNOVER_OUTCOMES})")
check("shot outcome is valid", f"event_type = 'shot' AND (outcome is NULL OR outcome NOT IN {SHOT_OUTCOMES})")
check("cross outcome is valid", f"event_type = 'cross' AND (outcome is NULL or outcome NOT IN {CROSS_OUTCOMES})")
check("pass outcome is valid", f"event_type = 'pass' AND (outcome is NULL or outcome NOT IN {PASS_OUTCOMES})")
check("won/lost outcome is valid", f"event_type IN ('dribble', 'tackle', 'aerial_duel') AND (outcome is NULL OR outcome NOT IN {WON_LOST})")
check("foul outcome is valid", f"event_type = 'foul' AND (outcome is NULL or outcome NOT IN {FOUL_OUTCOMES})")
check("no outcome on breakthrough", "event_type = 'breakthrough' AND outcome is NOT NULL")
check("key_pass subtype is completed", f"subtype = 'key_pass' AND (outcome IS NULL OR outcome != 'completed')")
check("offside pass has subtype as progressive", f"event_type = 'pass' AND outcome = 'offside' AND (subtype IS NULL or subtype != 'progressive')")
check("offside turnover is opponent bad_pass", f"event_type = 'turnover' AND outcome = 'offside' AND (team != 'opponent' OR subtype IS NULL OR subtype != 'bad_pass')")
check("no offside on throwins", f"event_type = 'cross' AND subtype = 'throw_in' AND outcome = 'offside'")
check("only shots have in_box", "event_type != 'shot' AND in_box IS NOT NULL")
check("shots have in_box", "event_type = 'shot' AND in_box IS NULL")
check("pass, crosses, breakthroughs and aerial_duels have a to_zone value", "event_type IN ('pass', 'cross', 'breakthrough', 'aerial_duel') AND to_zone IS NULL")
check("shot, dribble, tackle and foul do not have a to_zone value", "event_type IN ('shot', 'dribble', 'tackle', 'foul') AND to_zone IS NOT NULL")
check("bad_pass turnovers have a to_zone", "event_type = 'turnover' AND subtype = 'bad_pass' AND to_zone IS NULL")
check("only bad_pass turnovers have a to_zone","event_type = 'turnover' AND subtype != 'bad_pass' AND to_zone IS NOT NULL")
check("caused_by points to a real event","caused_by_event_id IS NOT NULL AND caused_by_event_id NOT IN (SELECT event_id FROM stg_events)")
check("event_id is unique", "event_id IN (SELECT event_id FROM stg_events GROUP BY event_id HAVING COUNT(*) > 1)")
check("event_id starts with its own match_id", "event_id NOT LIKE match_id || '-%'")
#Filter NULLs in NOT IN subqueries, because one NULL makes every row pass
check("key_pass has a shot pointing to it", "subtype = 'key_pass' AND event_id NOT IN (SELECT caused_by_event_id FROM stg_events WHERE event_type = 'shot' AND caused_by_event_id IS NOT NULL)")
check("event does not link to itself", "caused_by_event_id = event_id")

for path in sorted(glob.glob("data/raw/events/*.csv")):
    n = con.execute("SELECT COUNT(*) FROM stg_events WHERE filename = ?", [path]).fetchall()[0][0]
    if n == 0:
        failures.append(f"{path}: is missing")
        print(f"FAIL {path} has no rows in stg_events")
    else:
        print(f"PASS {path}: {n} rows")

missing = con.execute("""
        SELECT DISTINCT match_id 
        FROM stg_events
        WHERE match_id NOT IN (SELECT match_id FROM stg_matches WHERE match_id IS NOT NULL)""").fetchall()

missing_ids = [row[0] for row in missing]
if missing_ids:
    failures.append("every event match_id is in matches.csv")
    print(f"FAIL match_ids not in matches.csv: {missing_ids}")
else:
    print("PASS every event match_id is in matches.csv")

goal_rows = con.execute("""
        SELECT m.match_id, m.goals_for, e.our_goals, m.goals_against, e.their_goals
        FROM stg_matches m
        JOIN (
            SELECT match_id, 
                COUNT(*) FILTER (WHERE event_type = 'shot' AND outcome = 'goal' AND team = 'us') AS our_goals,
                COUNT(*) FILTER (WHERE event_type = 'shot' AND outcome = 'goal' AND team = 'opponent') AS their_goals
            FROM stg_events
            GROUP BY match_id
        ) e ON m.match_id = e.match_id
        WHERE m.goals_for != e.our_goals OR m.goals_against != e.their_goals
        """).fetchall()

if goal_rows:
    failures.append("goals match the official score")
    for match_id, gf, our, ga, their in goal_rows:
        print(f"FAIL {match_id}: official {gf}-{ga}, tagged {our}-{their}")
else:
    print("PASS goals match the official score")


con.close()


if failures:
    raise ValueError(f"Validation failed: {len(failures)} check(s): {failures}")
print("All checks passed")
