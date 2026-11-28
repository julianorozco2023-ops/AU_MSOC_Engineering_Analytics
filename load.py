import duckdb
import glob
import hashlib

#con is the connection, not the database
#duckdb.connet(...) opens the file
#soccer.duckdb hold all the tables, raw_events, stg_events and load_log
con = duckdb.connect("soccer.duckdb")


#Has to accept everything, even bad data
#Defines columns, no data inserted
#filename was added at the end because read_csv(..., filename = true) adds that column last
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

#A primary key belongs here: each file gets exactly one row in the log
#Defines the columns
#Gets information during the transaction
con.execute("""CREATE TABLE IF NOT EXISTS load_log(
            filename VARCHAR PRIMARY KEY,
            file_hash VARCHAR,
            row_count INTEGER,
            loaded_at TIMESTAMP,
            )""")

#glob.glob(...) lists file names that match a pattern
#the * means "anything" so this matches every name ending in .csv in that folder
#glob doesn't guarantee any order, so sorted() puts the paths in alphabetical order
for path in sorted(glob.glob("data/raw/events/*.csv")):

    #from here down, path is one file, like "data/raw/events/match_01.csv"
    #open(path, "rb") opens the file
    #r means read only
    #b means binary
    #this reads the raw bytes exactly as saved, a hash needs the exact bytes
    #as f names the open file f
    #with, closes the file automatically once the indented block ends, even if an error happens
    #f.read() reads the entire file as bytes
    #hashlib.md5(...) computes the fingerprint of those bytes
    #.hexdigest() turns the fingerprint into a 32-character string. That string is what is stored in load_log
    #If I change even 1 character in the CSV and export again, the string comes out completely different
    with open(path, "rb") as f:
        file_hash = hashlib.md5(f.read()).hexdigest()

    #Look up this file's previous hash
    #This the hash saved from the last load
    #The query asks load_log what fingerprint is recorded for this file
    #Fetchall returns the rows of that query's result, not the file's contents
    old = con.execute("SELECT file_hash FROM load_log WHERE filename = ?", [path]).fetchall()

    #Same hash means unchanged, so skip it
    #This compares 2 hashes, not the files.
    #continue skips the rest of the loop for this file and moves on to the next one
    #[0][0] is the first rows column, [0] is just the first row
    if old and old[0][0] == file_hash:
        print(f"skip    {path}")
        continue

    #5. BEGIN TRANSACTION
    #Makes changes pending until commit
    con.execute("BEGIN TRANSACTION")
    #Delete this file's old rows. Without this, a reload would add a second copy of the match
    con.execute("DELETE FROM raw_events WHERE filename = ?", [path])
    #Insert the current file's current rows, read as text, with filename added
    con.execute("""
                INSERT INTO raw_events
                SELECT * FROM read_csv(?, all_varchar = true, filename = true)""", [path])
    #Counts what was just inserted
    row_count = con.execute("SELECT COUNT(*) FROM raw_events WHERE filename = ?", [path]).fetchall()[0][0]
    #Logging. INSERT OR REPLACE either adds a new row for this file or overwrites the old one, because filename is the primary key
    con.execute("INSERT OR REPLACE INTO load_log VALUES (?, ?, ?, now())", [path, file_hash, row_count])
    #Commits changes
    con.execute("COMMIT")
    print(f"loaded  {path} ({row_count} rows)")

con.execute("""
        CREATE OR REPLACE TABLE raw_matches AS 
        SELECT *
        FROM read_csv('data/raw/matches.csv', all_varchar = true)
        """)

#Close the connection when the loop finishes so the next script can open the database without a lock error
con.close()
