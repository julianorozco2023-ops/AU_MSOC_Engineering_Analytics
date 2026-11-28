#Loads the data using DuckDB, takes in all raw data
#Create a log to keep track of each unique match to be able to establish incremental loading and keep track of small changes with hash
#Replace new data if old csv was modified or add a match if needed

import duckdb
import glob
import hashlib

con = duckdb.connect("soccer.duckdb")

con.execute("""CREATE TABLE IF NOT EXISTS raw_events(
            event_id VARCHAR, 
            match_id VARCHAR,
            half VARCHAR,
            team VARCHAR,
            event_type VARCHAR,
            zone VARCHAR,
            to_zone VARCHAR,
            subtype VARCHAR,
            outcome VARCHAR,
            caused_by_event_id VARCHAR,
            in_box VARCHAR,
            filename VARCHAR,
            )""")

con.execute("""CREATE TABLE IF NOT EXISTS load_log(
            filename VARCHAR PRIMARY KEY,
            file_hash VARCHAR,
            row_count INTEGER,
            loaded_at TIMESTAMP,
            )""")

for path in sorted(glob.glob("data/raw/events/*.csv")):

    with open(path, "rb") as f:
        file_hash = hashlib.md5(f.read()).hexdigest()

    old = con.execute("SELECT file_hash FROM load_log WHERE filename = ?", [path]).fetchall()

    if old and old[0][0] == file_hash:
        print(f"skip    {path}")
        continue

#Deleted and reinserted in one transaction, so a failed reload never leaves a match half-loaded or duplicated
    con.execute("BEGIN TRANSACTION")
    con.execute("DELETE FROM raw_events WHERE filename = ?", [path])
    con.execute("""
                INSERT INTO raw_events
                SELECT * FROM read_csv(?, all_varchar = true, filename = true)""", [path])
    row_count = con.execute("SELECT COUNT(*) FROM raw_events WHERE filename = ?", [path]).fetchall()[0][0]
    con.execute("INSERT OR REPLACE INTO load_log VALUES (?, ?, ?, now())", [path, file_hash, row_count])
    con.execute("COMMIT")
    print(f"loaded  {path} ({row_count} rows)")

con.execute("""
        CREATE OR REPLACE TABLE raw_matches AS 
        SELECT *
        FROM read_csv('data/raw/matches.csv', all_varchar = true)
        """)

con.close()
