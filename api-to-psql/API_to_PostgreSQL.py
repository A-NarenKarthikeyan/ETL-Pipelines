import requests
import json
from dotenv import load_dotenv
import os
import pg8000 
from pathlib import Path
import pandas as pd

load_dotenv()
CHECKPOINT_FILE = Path("data/checkpoint.json")

def read_checkpoint():
    if CHECKPOINT_FILE.exists():
        with open(CHECKPOINT_FILE) as f:
            return json.load(f)['last_page']
    return 0

def write_checkpoint(page):
            with open(CHECKPOINT_FILE,'w') as f:
                json.dump({'last_page':page},f)
            # if page == 2:
            #    raise RuntimeError("simulated crash")

url =os.getenv("API_URL")
def extract(page,limit =3):
    response =requests.get(url,params={'_page':page ,'_limit':limit},timeout= 10 )
    response.raise_for_status()
    return response.json()

def transform(users):
    rows=[]
    for u in users:
        rows.append((u['id'],
                     u['name'],
                     u['email'],
                     u['address']['street'],
                     u['address']['city']
                     ))
    return rows

def connect_db():
    conn = pg8000.connect(
        host= os.getenv("HOST"),
        database=os.getenv("DB_NAME"),
        password=os.getenv("PASSWORD"),
        user=os.getenv("USER"),
        port=os.getenv('PORT')
    )
    return conn

def load(conn,rows):
    cursor = conn.cursor()
    sql =""" INSERT INTO users(id,name,email,street,city) VALUES (%s,%s,%s,%s,%s) ON CONFLICT (id) DO UPDATE SET 
                                name = EXCLUDED.name,
                                email =EXCLUDED.email,
                                street = EXCLUDED.street,
                                city = EXCLUDED.city"""
    try:
        cursor.executemany(sql,rows)
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("Data base opetartion failes",e)
        raise
    
    finally:
        cursor.close()
        
    
conn = connect_db()
cursor = conn.cursor()
cursor.execute("DROP TABLE IF EXISTS users")
cursor.execute("""
                CREATE TABLE IF NOT EXISTS users(
                    id INTEGER PRIMARY KEY ,
                    name VARCHAR(30),
                    email VARCHAR(35),
                    street VARCHAR(20),
                    city VARCHAR(20)
                )
                """)
conn.commit()
page = read_checkpoint()+1
try:

    while True:
        
        data = extract(page)
        if not data:
            break
        rows = transform(data)
        load(conn,rows)
        write_checkpoint(page)
        print(f"page {page} loaded:{len(rows)} rows")
        page += 1
finally:
    #conn.close() # if this line is un-commented then the following execute will not be performed as the connection is closed
    pass
cursor.execute("SELECT COUNT(*) FROM users ;")
d=cursor.fetchall()
print(d)
cursor.execute("SELECT * FROM users ;")
data=cursor.fetchall()
print(data)
# to re - run the program just delete the checkpoint.json and run it so the intial page fect sends 0 else it send 4 and the run stops 
# this api_url has only 10 records  
        