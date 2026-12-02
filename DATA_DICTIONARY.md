# Data Dictionary

## Overview

Hand-tagged events from AU Men's Soccer game film. One row per action, one CSV per match

## Event Columns
  - `event_id`: Each event has a unique event_id which consists of the match_id along with a number
    - example: `M1-23` (This represents match 1 and event number 23)
  - `match_id`: The match ID which is unique to each match
  - `half`: first or second half
    - allowed values: `1` or `2`
  - `team`: us or the opposing team
  - `event_type`: what is the event that's being tagged
  - `zone`: where the event took place
  - `to_zone`: where the event ended up at
    - is blank when the event_type is `dribble`, `tackle`, `shot`, `foul` or a `turnover` which wasn't a `bad_pass`
  - `subtype`: a way to describe what exactly happened in the event
    - is blank when the event_type is `dribble`, `tackle` or `breakthrough`
  - `outcome`: how the event turned out
    - is blank when event_type is `breakthrough`
  - `caused_by_event_id`: if possible, what can this event be linked back to. What caused for this to happen
  - `in_box`: was the shot in or outside the box
    - allowed values: `yes` or `no`

## Zones

|att_left|att_center|att_right|
|---|---|---|
|mid_left|mid_center|mid_right|
|def_left|def_center|def_right|

Always viewed from AU's perspective, with AU attacking toward the top row. An opponent shot near our goal is `def_center`

## Event types

|event_type|subtype|outcomes|teams|
|---|---|---|---|
|turnover|bad_pass, bad_touch, dispossessed|in_play, throw_in, goal_kick, corner, offside|both (opponent: bad_pass/bad_touch only)|
|shot|open_play, free_kick, penalty|goal, save, off_target, blocked, post|both|
|cross|open_play, free_kick, corner, throw_in|completed, cleared, blocked, out_of_play, goalie, untouched, offside|both|
|pass|key_pass, buildup_pass, backside_six, progressive|completed, incomplete, out_of_play, offside|us only|
|breakthrough|blank|blank|both|
|dribble|blank|won, lost|us only|
|tackle|blank|won, lost|us only|
|aerial_duel|goal_kick, long_ball, free_kick|won, lost|both|
|foul|push, bad_tackle, hand_ball, other|no_card, yellow, red|both|

## Tagging rules

  - One action is one row
  - Breakthrough is only for a successful line break
  - `key_pass` must be completed and have a shot linked to it
  - An offside pass must be progressive
  - An offside turnover is an opponent bad_pass
  - Aerial duels are won/lost from our view
  - A goal against is an opponent shot with outcome `goal`
  - `buildup_pass` always starts from the defensive half
  - Links don't only apply losses → attacks. It can be passes to passes, shots to passes, crosses to dribbles and set pieces to fouls
    - a corner or set piece links to what put the ball out or caused the foul, including a corner that came from a previous corner

## Derived definitions

  - Possession loss: our turnovers, lost dribbles, passes that ended incomplete, out of play or offside, and crosses that went to the goalie, out of play or offside.
  - What doesn't count: blocked, cleared and untouched crosses, and lost aerial_duels
  - Led to attack: a possession loss is flagged when an opponent `breakthrough`, `cross` or `shot` has that loss as its `caused_by_event_id`
  - Led to a shot: a possession loss is flagged when you can follow the links back from an opponent shot to that loss, even through a cross or breakthrough
    - The chain stops at set pieces (`corner`, `free_kick`, `throw_in`, `goal_kick`, `penalty`)

## matches.csv

It's 8 columns and gives a strength to the opponent based on how "good" the team/program is or has been

  - `match_id`: The match ID 
    - Example: `M1`
  - `date`: Date the match took place
    - Format: `9/1/2026`
  - `opponent`: The opposing teams name
  - `home_away`: Whether our team is home or away
    - Allowed values: `Home` or `Away`
  - `result`: Whether our team won, lost or tied
    - Allowed values: `W`, `L`, `T`
  - `goals_for`: How many goals our team scored
  - `goals_against`: How many goals the opposing team scored
  - `opponent_strength`: Rating based off how these programs are expected to do based on previous years
    - Allowed Values `strong`, `mid`, `weak`

## Known limitations

  - Raw typos are left on purpose so staging can fix them
  - Who got the ball isn't recorded so some losses can't be counted
  - Not tracking most of the opposing team's events can limit specific findings
  - One tagger with no second check
  - Opponent rating is subjective, came from my own opinion from past seasons. strong-vs-weak comparisons depend on it.
