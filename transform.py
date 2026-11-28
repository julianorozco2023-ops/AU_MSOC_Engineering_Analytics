import duckdb

con = duckdb.connect("soccer.duckdb")

#Creating or replacing a table called fct_possession_losses
#has columns event_id, match_id, half, and zone as is
#has column loss_type which gives each kept row a label based on its event_type
#have columns third and side to section the losses on portions of the field
#att_left would be third: att, side: left
#takes data from stg_events
#keeps only our events that count as possession loss
con.execute("""
    CREATE OR REPLACE TABLE fct_possession_losses AS
    WITH RECURSIVE chain AS (
        SELECT event_id AS step_id, subtype, caused_by_event_id AS parent_id
        FROM stg_events
        WHERE event_type = 'shot' AND team = 'opponent'
        UNION ALL
        SELECT e.event_id, e.subtype, e.caused_by_event_id
        FROM chain c
        JOIN stg_events e ON e.event_id = c.parent_id
        WHERE c.subtype IS NULL
            OR c.subtype NOT IN ('corner', 'free_kick', 'throw_in', 'goal_kick', 'penalty')
    )
    SELECT 
    event_id,
    match_id,
    half,
    zone,
    CASE event_type
        WHEN 'turnover' THEN 'turnover'
        WHEN 'dribble' THEN 'bad_dribble'
        WHEN 'pass' THEN 'pass_turnover'
        WHEN 'cross' THEN 'bad_cross'
    END AS loss_type,
    split_part(zone, '_', 1) AS third,
    split_part(zone, '_', 2) AS side,
    event_id IN (SELECT step_id FROM chain) AS led_to_shot,
    event_id IN (SELECT caused_by_event_id FROM stg_events WHERE event_type IN ('breakthrough', 'cross', 'shot') AND team = 'opponent' AND caused_by_event_id IS NOT NULL) AS led_to_attack
    FROM stg_events
    WHERE team = 'us' AND (
        event_type = 'turnover'
        OR (event_type = 'dribble' AND outcome = 'lost')
        OR (event_type = 'pass' AND outcome IN ('incomplete', 'out_of_play', 'offside'))
        OR (event_type = 'cross' AND outcome IN ('goalie', 'out_of_play', 'offside')))
    """)

con.execute("""
    CREATE OR REPLACE TABLE agg_half_summary AS WITH loss_counts AS (
        SELECT match_id, half, 
            COUNT(*) AS losses, 
            COUNT(*) FILTER (WHERE third = 'def') AS losses_def,
            COUNT(*) FILTER (WHERE third = 'mid') AS losses_mid,
            COUNT(*) FILTER (WHERE third = 'att') AS losses_att,
            COUNT(*) FILTER (WHERE led_to_attack) AS losses_led_to_attack
            FROM fct_possession_losses 
            GROUP BY match_id, half
    ),
    event_counts AS (
        SELECT match_id, half,
            COUNT(*) FILTER (WHERE event_type = 'shot' AND team = 'us') AS shots_for,
            COUNT(*) FILTER (WHERE event_type = 'shot' AND team = 'opponent') AS shots_against,
            COUNT(*) FILTER (WHERE event_type = 'shot' AND outcome = 'goal' AND team = 'us') AS goals_for,
            COUNT(*) FILTER (WHERE event_type = 'shot' AND outcome = 'goal' AND team = 'opponent') AS goals_against
        FROM stg_events
        GROUP BY match_id, half
    )
    SELECT
        ev.match_id,
        ev.half,
        m.opponent_strength,
        COALESCE(l.losses, 0) AS losses,
        COALESCE(l.losses_def, 0) AS losses_def,
        COALESCE(l.losses_mid, 0) AS losses_mid,
        COALESCE(l.losses_att, 0) AS losses_att,
        COALESCE(l.losses_led_to_attack, 0) AS losses_led_to_attack,
        ev.shots_for,
        ev.shots_against,
        ev.goals_for,
        ev.goals_against
    FROM event_counts ev
    LEFT JOIN loss_counts l ON ev.match_id = l.match_id AND l.half = ev.half
    JOIN stg_matches m ON ev.match_id = m.match_id
    ORDER BY ev.match_id, ev.half
    """)


con.close()

