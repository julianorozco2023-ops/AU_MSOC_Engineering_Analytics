# AU_MSOC_Engineering_Analytics
Currently working to create valid insights to improve and analyze different gameplay statistics for the AU Men's Soccer team! 

While the use of soccer game statistics that are always shown on a website like goals, goals conceded, possession %, etc., could be used. Those stats aren't always a true determination of how the game could be depicted. There's more to a soccer game than just static stats. The goal with this project is to acknowledge the different details and plays that go on in a game unnoticed or unannounced that are complete game changers. Then, marking down these stats and then using them to find patterns for the AU Soccer team. This data that is then gathered could be used for analysis to then ask and answer questions like:
  - Which side of the field tends to get more crosses off? 
  - Which side get more shots off?
  - Where does the team tend to lose the ball?
  - What can be done to improve this issue? 
  - Do we lose the ball more towards the end of the game? is it fatigue that plays a part?

There are a lot more questions that can be answered with the data that is going to be gathered, but that will be figured out as the project goes on.

## Preliminary findings (3 matches)
These are counts from 3 tagged matches. No statistical tests yet. Those come once more matches are tagged.

What counts: our turnovers, lost dribbles, passes that ended incomplete, out of play or offside, and crosses that went to the goalie, out of play or offside.

What doesn't count: blocked, cleared and untouched crosses, and lost aerial_duels
  - Where we lose the ball
    - The mid-third (52%), att-third (30%), def-third (18%)
    - Center mid is the top zone with 53 possession losses of the 216
  - How we lose it
    - 157 turnovers (102 bad passes, 49 bad touches, 6 dispossessed), 37 failed passes, 18 lost dribbles, 4 bad crosses
  - Losses in our own third are the most dangerous
    - 15% led straight to an opponent attack (breakthrough, cross, or shot came from opponent right after this loss), vs. 4-5% elsewhere
  - All 10 of our goals came from inside the box
    - 10/37 box shots scored; 0/21 from outside
  - Shots and crosses by side
    - Shots: 41 center, 9 left, 8 right
    - Open-play crosses: 20 left, 21 right so it's relatively even on both sides
  - Losses by half
    - More after halftime in 2 of 3 matches (M2 33->47, M3 34->43), fewer in M1 (31->28)

## Pipeline
`run_pipeline.py` runs these four steps in order and stops if any step fails.

1. **load.py** -> `raw_events`, `raw_matches`, `load_log`
   - Reads every match CSV as plain text, exactly as tagged. Unchanged files are skipped by comparing file hashes; changed files are reloaded.
2. **staging.py** -> `stg_events`, `stg_matches`
   - Cleans the raw values from load.py. Such as, trims spaces, lowercases text, fixes known typos, turns blanks into NULLs, and casts types.
3. **validate.py** -> no tables
   - Checks that each column has valid values and that related columns agree with each other
   - Checks if every match tagged is in matches.csv
   - Checks if the goals tagged match the official score
4. **transform.py** -> `fct_possession_losses`, `agg_half_summary`
   - Builds fct_possession_losses. One row per lost ball with led_to_attack and led_to_shot.
   - Builds agg_half_summary. One row per match half.

## How to run

1. **Requirements**
   - Python 3 and git
2. **Get the code**
```bash
git clone https://github.com/julianorozco2023-ops/AU_MSOC_Engineering_Analytics.git
cd AU_MSOC_Engineering_Analytics
```
3. **Set up the environment**
```bash 
python3 -m venv .venv 
source .venv/bin/activate 
pip install -r requirements.txt
```
4. **Add data**
   - Put match CSVs in data/raw/events/, named like match_01.csv
   - The event data isn't public for the time being, so the folder has to be created first
```bash
mkdir -p data/raw/events
```
5. **Run it**
```bash
python run_pipeline.py
```
6. **What you get**
   - soccer.duckdb file with the tables raw_events, raw_matches, stg_events, stg_matches, fct_possession_losses, agg_half_summary and load_log.
   - Failed checks stop the pipeline, so bad data never reaches the analysis tables

## Data
| Column               | Meaning                                                                                |Example|
|----------------------|----------------------------------------------------------------------------------------|---|
| `event_id`           | Unique ID, starts with the match ID                                                    |M1-47|
| `match_id`           | Which match                                                                            |M1|
| `half`               | 1 or 2                                                                                 |2|
| `team`               | Who did the action: us or opponent                                                     |us|
| `event_type`         | turnover, shot, cross, pass, breakthrough, dribble, tackle, aerial_duel or foul        |pass|
| `zone`               | Where it happened, on a 9-zone grid (def/mid/att x left, center, right)                |mid_center|
| `to_zone`            | Where the ball went (passes, crosses, breakthroughs, aerial duels, bad-pass turnovers) |att_left|
| `subtype`            | What kind of event; allowed values depend on event_type                                |progressive|
| `outcome`            | How it ended; allowed values depend on event_type                                      |offside|
| `caused_by_event_id` | The event that directly led to this one, if any                                        |M1-46|
| `in_box`             | Shots only: yes or no                                                                  |yes|

  - See [DATA_DICTIONARY.md](DATA_DICTIONARY.md) for all allowed values and tagging rules.
  - One row is one action, tagged by hand using game film
  - Blank means it doesn't apply. A tackle doesn't need a to_zone
  - Zones are always in my team's perspective. def is always AU's defensive third.
  - matches.csv has one row per match
  - The data is held back for now, due to potential unwanted public data.
