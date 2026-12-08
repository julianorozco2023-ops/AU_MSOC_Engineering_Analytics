#Runs analysis questions on the pipeline tables
#paired t-tests are two-sided
#alpha = 0.05

import duckdb
from scipy.stats import fisher_exact, chisquare, chi2_contingency, ttest_rel

con = duckdb.connect("soccer.duckdb", read_only=True)

#Q1: Where do we lose the ball? (Describe)
#Counts every kind of loss, not just turnovers
#Losses by third
print("Q1 Tables")
con.sql("""
    SELECT third,
        COUNT(*) AS losses,
        ROUND(COUNT(*) * 100 / SUM(COUNT(*)) OVER (), 1) AS pct
        FROM fct_possession_losses
        GROUP BY third
        ORDER BY losses DESC
        """).show()

#Losses by each of the 9 zones
con.sql("""
    SELECT zone,
        COUNT(*) AS losses,
        ROUND(COUNT(*) * 100 / SUM(COUNT(*)) OVER (), 1) AS pct
        FROM fct_possession_losses
        GROUP BY zone
        ORDER BY losses DESC
        """).show()

#Q2: Are losses in our own third more dangerous? (Fisher's exact)
#Use Fisher's exact instead of Chi-square since one cell's expected count is under 5 which breaks chi-square's rule
#CASE splits losses into our own third vs everywhere else
q2_rows = con.sql("""
    SELECT
    CASE WHEN third = 'def' THEN 'def' ELSE 'other' END AS area,
    COUNT(*) FILTER (WHERE led_to_attack) AS led,
    COUNT(*) FILTER (WHERE NOT led_to_attack) AS not_led
    FROM fct_possession_losses
    GROUP BY area
    ORDER BY area
    """).fetchall()

q2_table = [[q2_rows[0][1], q2_rows[0][2]],
            [q2_rows[1][1], q2_rows[1][2]]]
q2_result = fisher_exact(q2_table)

print(f"Q2 table: {q2_table}")
print(f"Q2 p-value = {q2_result.pvalue:.6f}")

if q2_result.pvalue < 0.05:
    print("Q2 p-value below 0.05")
else:
    print("Q2 p-value not significant")

#Q3: Do we lose the ball more in the 2nd half? (Paired t-test)
#ORDER by match_id in both queries to keep pairs aligned
#The two-query approach is safe because agg_half_summary has a row for every half
q3_rows1 = con.sql("""
    SELECT match_id, losses
    FROM agg_half_summary
    WHERE half = 1
    ORDER BY match_id""").fetchall()

q3_rows2 = con.sql("""
    SELECT match_id, losses
    FROM agg_half_summary
    WHERE half = 2
    ORDER BY match_id""").fetchall()

q3_first = [r[1] for r in q3_rows1]
q3_second = [r[1] for r in q3_rows2]

q3_result = ttest_rel(q3_first, q3_second)

print(f"Q3 1st half losses: {q3_first}")
print(f"Q3 2nd half losses: {q3_second}")
print(f"Q3 p-value = {q3_result.pvalue:.6f}")

if q3_result.pvalue < 0.05:
    print("Q3 p-value below 0.05")
else:
    print("Q3 p-value not significant")

#Q4: Do shots from inside the box matter? (Fisher's Exact)
#Use Fisher's again since there's a 0 cell (no goals from outside the box)
#Only counts our shots
#DESC puts 'yes' first, so row 0 is inside the box
q4_rows = con.sql("""
    SELECT in_box, 
    COUNT(*) FILTER (WHERE outcome = 'goal'),
    COUNT(*) FILTER (WHERE outcome != 'goal')
    FROM stg_events
    WHERE event_type = 'shot' AND team = 'us'
    GROUP BY in_box
    ORDER BY in_box DESC
    """).fetchall()

q4_table = [[q4_rows[0][1], q4_rows[0][2]],
            [q4_rows[1][1], q4_rows[1][2]]]
q4_result = fisher_exact(q4_table)

print(f"Q4 table: {q4_table}")
print(f"Q4 p-value = {q4_result.pvalue:.6f}")

if q4_result.pvalue < 0.05:
    print("Q4 p-value below 0.05")
else:
    print("Q4 p-value not significant")

#Q5: Which side do we cross from? (Chi-square)
#No expected counts, chisquare defaults to an even split
#Center is excluded since all we want is to differentiate left from right, plus not many center to center crosses
q5_rows = con.sql("""
    SELECT
    COUNT(*) FILTER (WHERE zone LIKE '%left') AS left_crosses,
    COUNT(*) FILTER (WHERE zone LIKE '%right') AS right_crosses
    FROM stg_events
    WHERE event_type = 'cross' AND team = 'us' AND subtype = 'open_play'
    """).fetchall()[0]

q5_table = [q5_rows[0], q5_rows[1]]

q5_result = chisquare(q5_table)

print(f"Q5 crosses left: {q5_table[0]}, right: {q5_table[1]}")

print(f"Q5 p-value = {q5_result.pvalue:.6f}")

if q5_result.pvalue < 0.05:
    print("Q5 p-value below 0.05")
else:
    print("Q5 p-value not significant")

#Q6: Which side do we shoot from? (Describe)
print("Q6 Table")
con.sql("""
    SELECT split_part(zone, '_', 2) AS side,
    COUNT(*) AS shots,
    ROUND(COUNT(*) * 100 / SUM(COUNT(*)) OVER (), 1) AS pct,
    COUNT(*) FILTER (WHERE outcome = 'goal') AS goals
    FROM stg_events
    WHERE event_type = 'shot' AND team = 'us'
    GROUP BY side
    ORDER BY shots DESC
    """).show()

#Q7: Do we lose the aerial battle? (Chi-square)
#Adding the team to SELECT to determine who played the long ball
#chi2_contingency applies Yates' correction on 2x2 tables
#DESC order to put 'us' first
q7_rows = con.sql("""
    SELECT team,
    COUNT(*) FILTER (WHERE outcome = 'won') AS won,
    COUNT(*) FILTER (WHERE outcome = 'lost') AS lost
    FROM stg_events
    WHERE event_type = 'aerial_duel'
    GROUP BY team
    ORDER BY team DESC
    """).fetchall()

q7_table = [[q7_rows[0][1], q7_rows[0][2]],
            [q7_rows[1][1], q7_rows[1][2]]]
q7_result = chi2_contingency(q7_table)

print(f"Q7 table: {q7_table}")
print(f"Q7 p-value = {q7_result.pvalue:.6f}")

if q7_result.pvalue < 0.05:
    print("Q7 p-value below 0.05")
else:
    print("Q7 p-value not significant")

#Q8: Do we foul more in the 2nd half? (Paired t-test)
#One query with FILTER counts, so a half with 0 fouls shows 0 and can't drop out
q8_rows = con.sql("""
    SELECT match_id,
    COUNT(*) FILTER (WHERE half = 1) AS first_half_fouls,
    COUNT(*) FILTER (WHERE half = 2) AS second_half_fouls
    FROM stg_events
    WHERE event_type = 'foul' AND team = 'us'
    GROUP BY match_id
    ORDER BY match_id
    """).fetchall()

q8_first = [r[1] for r in q8_rows]
q8_second = [r[2] for r in q8_rows]

q8_result = ttest_rel(q8_first, q8_second)

print(f"Q8 first half fouls: {q8_first}")
print(f"Q8 second half fouls: {q8_second}")
print(f"Q8 p-value = {q8_result.pvalue:.6f}")

if q8_result.pvalue < 0.05:
    print("Q8 p-value below 0.05")
else:
    print("Q8 p-value not significant")

#Q9: How do we concede goals? (Describe)
#Use LEFT JOIN to show a goal with no linked cause still shows up
#c.team shows the penalty came from our foul
print("Q9 Tables")
con.sql("""
    SELECT 
    g.event_id,
    c.event_type,
    c.subtype,
    c.team
    FROM stg_events AS g
    LEFT JOIN stg_events AS c ON c.event_id = g.caused_by_event_id
    WHERE g.team = 'opponent' AND g.event_type = 'shot' AND g.outcome = 'goal'
    """).show()

con.sql("""
    SELECT 
    c.event_type,
    c.subtype,
    COUNT(*) AS goals
    FROM stg_events AS g
    LEFT JOIN stg_events AS c ON c.event_id = g.caused_by_event_id
    WHERE g.team = 'opponent' AND g.event_type = 'shot' AND g.outcome = 'goal'
    GROUP BY c.event_type, c.subtype
    ORDER BY goals DESC
    """).show()

#Q10: Are our crosses worth it? (Describe)
#Part 1 is the outcome of our open-play crosses
#Part 2 uses the Q9 self-join on our shots, to compare crosses with key_passes
print("Q10 Tables")
con.sql("""
    SELECT 
    outcome,
    COUNT(*) AS crosses,
    ROUND(COUNT(*) * 100 / SUM(COUNT(*)) OVER (), 1) AS pct
    FROM stg_events
    WHERE team = 'us' AND event_type = 'cross' AND subtype = 'open_play'
    GROUP BY outcome
    ORDER BY crosses DESC
    """).show()

con.sql("""
    SELECT
    c.event_type,
    c.subtype,
    COUNT(*) AS shots,
    COUNT(*) FILTER (WHERE g.outcome = 'goal') AS goals
    FROM stg_events AS g
    LEFT JOIN stg_events AS c ON c.event_id = g.caused_by_event_id
    WHERE g.team = 'us' AND g.event_type = 'shot'
    GROUP BY c.event_type, c.subtype
    ORDER BY shots DESC
    """).show()

con.close()
