import pg8000 
from pipeline import config
def create_connections():
    conn = pg8000.connect(**config.DB_SETTINGS)
    return conn

def create_db_photos(): 
    conn = create_connections()
    cursor = conn.cursor()
    try:
        cursor.execute("""CREATE TABLE IF NOT EXISTS photos (
                            id INTEGER PRIMARY KEY ,
                            albumid INTEGER ,
                            title TEXT ,
                            url TEXT 
                            ) """)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("Table creation has failed",e)
        raise 

    finally:
        cursor.close()
        conn.close()
        
def load(rows, conn): # method c multi row insertions for fast inserting
    cursor = conn.cursor()
    unique_rows = list({row[0]: row for row in rows}.values())   # one row per id
    placeholders = ", ".join(["(%s, %s, %s, %s)"] * len(unique_rows))
    flat_values = [value for row in unique_rows for value in row]
    sql = f"""
        INSERT INTO photos (id, albumid, title, url)
        VALUES {placeholders}
        ON CONFLICT (id) DO UPDATE SET
            albumid = EXCLUDED.albumid,
            title   = EXCLUDED.title,
            url     = EXCLUDED.url
    """
    try:
        cursor.execute(sql, flat_values)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("Load failed:", e)
        raise
    finally:
        cursor.close()