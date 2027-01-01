import os
import time
import requests
import sqlite3
from dotenv import load_dotenv

load_dotenv("token.env")
conn = sqlite3.connect("database.db")
cursor = conn.cursor()
cookie=os.getenv("COOKIE")
userAgent = os.getenv("USERAGENT")

headers = {"Cookie": cookie, "User-Agent": userAgent,}
r = requests.get(f"https://crossroads.hackclub.com/api/shop/items", headers=headers)

cursor.execute("""
    DELETE FROM items
    WHERE rowid NOT IN (
        SELECT MIN(rowid)
        FROM items
        GROUP BY name, program, type, COALESCE(description, '')
    )
""")

cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_items_unique
    ON items (name, program, type, COALESCE(description, ''))
""")


#here I activate hat programs I wanna update MANUALLY
crossroads = 1



cursor.execute("SELECT * FROM items")
if crossroads == 1:
    if isinstance(r.json(), list):
        for item in r.json():
                name = item.get("name")
                price = item.get("price")
                kind = item.get("kind")
                program = "Crossroads"
                description = item.get("description")
                cursor.execute(
        """
        INSERT INTO items (name, price, program, type, description)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
            price = MIN(items.price, excluded.price)
        """,
        (name, price, program, kind, description),
    )

                print(item.get("name"))
    else:
        print("Data is not a list:", type(r.json()), r.json())

    conn.commit()
