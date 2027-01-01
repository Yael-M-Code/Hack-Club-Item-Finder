import os
import time
import requests
import sqlite3
from dotenv import load_dotenv

load_dotenv("token.env")
conn = sqlite3.connect("database.db")
cursor = conn.cursor
cookie=os.getenv("COOKIE")
userAgent = os.getenv("USERAGENT")

headers = {"Cookie": cookie, "User-Agent": userAgent,}
r = requests.get(f"https://crossroads.hackclub.com/api/shop/items", headers=headers)

cursor.execute("SELECT * FROM items")
if isinstance(r.json(), list):
    for item in r.json():
        if isinstance(item, dict):
            print(item.get("name"))
        else:
            print("A problem occured")
else:
    print("Data is not a list:", type(r.json()), r.json())

