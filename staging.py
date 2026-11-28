#Cleans raw values: trims spaces, lowercases text, fixes known typos, turns blanks into NULL, and casts types

import duckdb

con = duckdb.connect("soccer.duckdb")

con.execute("""
    CREATE OR REPLACE TABLE stg_events AS
    SELECT
    NULLIF(TRIM(event_id), '') as event_id,
    NULLIF(TRIM(match_id), '') as match_id,
    TRY_CAST(TRIM(half) AS INTEGER) as half,
    NULLIF(LOWER(TRIM(team)), '') as team,
    NULLIF(LOWER(TRIM(event_type)), '') as event_type,
    NULLIF(LOWER(TRIM(zone)), '') as zone,
    NULLIF(
        CASE LOWER(TRIM(to_zone))
            WHEN 'def_middle' THEN 'def_center'
            WHEN 'att_middle' THEN 'att_center'
            WHEN 'center_att' THEN 'att_center'
            WHEN 'left_att' THEN 'att_left'
            ELSE LOWER(TRIM(to_zone))
        END, '') as to_zone,
   NULLIF( 
        CASE LOWER(TRIM(subtype))
            WHEN 'back_side_six' THEN 'backside_six'
            WHEN 'disposessed' THEN 'dispossessed'
            ELSE LOWER(TRIM(subtype))
        END, '') AS subtype,
    NULLIF(
        CASE LOWER(TRIM(outcome))
            WHEN 'complete' THEN 'completed'
            ELSE LOWER(TRIM(outcome))
        END, '') AS outcome,
    NULLIF(TRIM(caused_by_event_id), '') as caused_by_event_id,
    NULLIF(LOWER(TRIM(in_box)), '') as in_box, filename
    FROM raw_events
    WHERE NULLIF(TRIM(event_id), '') IS NOT NULL
    """)

con.execute("""
    CREATE OR REPLACE TABLE stg_matches AS
    SELECT
    NULLIF(TRIM(match_id), '') AS match_id,
    TRY_STRPTIME(TRIM(date), '%m/%d/%Y') AS match_date,
    NULLIF(TRIM(opponent), '') AS opponent,
    NULLIF(LOWER(TRIM(home_away)), '') AS home_away,
    NULLIF(LOWER(TRIM(result)), '') AS result,
    TRY_CAST(TRIM(goals_for) AS INTEGER) AS goals_for,
    TRY_CAST(TRIM(goals_against) AS INTEGER) AS goals_against,
    NULLIF(LOWER(TRIM(opponent_strength)), '') AS opponent_strength
    FROM raw_matches
    WHERE NULLIF(TRIM(match_id), '') IS NOT NULL
    """)

con.close()