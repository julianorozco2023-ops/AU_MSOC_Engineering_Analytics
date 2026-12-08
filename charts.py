import duckdb
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


con = duckdb.connect("soccer.duckdb", read_only=True)

#Chart 1: Aerial duels (Q7)
q7_rows = con.sql("""
    SELECT team,
    COUNT(*) FILTER (WHERE outcome = 'won') AS won,
    COUNT(*) FILTER (WHERE outcome = 'lost') AS lost
    FROM stg_events
    WHERE event_type = 'aerial_duel'
    GROUP BY team
    ORDER BY team DESC
    """).fetchall()

us = q7_rows[0]
opp = q7_rows[1]

values = [us[1] / (us[1] + us[2]) * 100, opp[2] / (opp[1] + opp[2]) * 100]
labels = ["Our long balls", "Their long balls"]

fig, ax = plt.subplots(figsize=(6, 4))

bars = ax.bar(labels, values, color = "#1f4e79")
ax.set_ylim(0, 100)

ax.axhline(50, linestyle = "--", color = "gray")

ax.bar_label(bars, labels=[f"{values[0]:.0f}% ({us[1]}/{us[1] + us[2]})", f"{values[1]:.0f}% ({opp[2]}/{opp[1] + opp[2]})"])
ax.text(1.45, 51, "even battle", color="gray", ha="right")

ax.set_title("We win under a third of aerial duels")
ax.set_ylabel("Aerial duels won by us (%)")

fig.savefig("charts/aerial_duels.png", dpi=300, bbox_inches='tight')
plt.close(fig)

#Chart 2: Box vs outside shots (Q4)
q4_rows = con.sql("""
    SELECT in_box, 
    COUNT(*) FILTER (WHERE outcome = 'goal'),
    COUNT(*) FILTER (WHERE outcome != 'goal')
    FROM stg_events
    WHERE event_type = 'shot' AND team = 'us'
    GROUP BY in_box
    ORDER BY in_box DESC
    """).fetchall()


inside = q4_rows[0]
outside = q4_rows[1]

labels = ["Inside the box", "Outside the box"]
values = [inside[1] / (inside[1] + inside[2]) * 100, outside[1] / (outside[1] + outside[2]) * 100]

fig, ax = plt.subplots(figsize=(6, 4))
bars = ax.bar(labels, values, color = "#1f4e79")
ax.set_ylim(0, 30)

ax.set_title("All our goals came from inside the box")
ax.set_ylabel("Shots that became goals (%)")

ax.bar_label(bars, labels=[f"{values[0]:.0f}% ({inside[1]}/{inside[1] + inside[2]})", f"{values[1]:.0f}% ({outside[1]}/{outside[1] + outside[2]})"])
fig.savefig("charts/box_shots.png", dpi=300, bbox_inches='tight')
plt.close(fig)

#Chart 3: Where we concede (Q9)
q9_rows = con.sql("""
    SELECT 
    c.event_type,
    c.subtype,
    COUNT(*) AS goals
    FROM stg_events AS g
    LEFT JOIN stg_events AS c ON c.event_id = g.caused_by_event_id
    WHERE g.team = 'opponent' AND g.event_type = 'shot' AND g.outcome = 'goal'
    GROUP BY c.event_type, c.subtype
    ORDER BY c.event_type = 'cross' DESC, goals DESC, c.event_type, c.subtype
    """).fetchall()

labels = []
goals = []
for event_type, subtype, count in q9_rows:
    if subtype is None:
        label = event_type.capitalize()
    else:
        label = f"{event_type.capitalize()} ({subtype.replace('_', ' ')})"
    if event_type == 'shot': label = "Rebound"

    goals.append(count)
    labels.append(label)

fig, ax = plt.subplots(figsize=(6, 4))
colors = ["#1f4e79" if event_type == "cross" else "lightgray" for event_type, subtype, count in q9_rows]
bars = ax.barh(labels, goals, color = colors)
ax.set_xlim(0, 5)
ax.xaxis.set_major_locator(MaxNLocator(integer=True))
ax.bar_label(bars, padding=3)
ax.invert_yaxis()

total = sum(goals)
crosses = sum(count for event_type, subtype, count in q9_rows if event_type == "cross")
ax.set_title(f"{crosses} of {total} goals conceded came from crosses")
ax.set_xlabel("Goals conceded")

fig.savefig( "charts/concede.png", dpi=300, bbox_inches='tight')
plt.close(fig)

#Chart 4: Where we lose the ball (Q1)

q1_rows = con.sql("""
    SELECT third, side, COUNT(*)
    FROM fct_possession_losses
    GROUP BY third, side""").fetchall()

thirds = ["att", "mid", "def"]
sides = ["left", "center", "right"]
grid = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]

total = sum(count for third, side, count in q1_rows)

for third, side, count in q1_rows:
    row = thirds.index(third)
    col = sides.index(side)
    grid[row][col] = count

fig, ax = plt.subplots(figsize=(5, 5))
ax.imshow(grid, cmap="Blues")

for row in range(3):
    for col in range(3):
        count = grid[row][col]
        if count > max(max(r) for r in grid) / 2:
            text_color = 'white'
        else:
            text_color = 'black'
        ax.text(col, row, f"{count}\n{count / total * 100:.0f}%", ha="center", va="center", color=text_color)

ax.set_xticks(range(3), labels=["Left", "Center", "Right"])
ax.set_yticks(range(3), labels=["Attacking third", "Middle third", "Defensive third"])

mid = sum(grid[1])
ax.set_title(f"{mid} of {total} losses ({mid / total * 100:.0f}%) happen in midfield")
fig.savefig("charts/loss_heatmap.png", dpi=300, bbox_inches='tight')
plt.close(fig)
con.close()