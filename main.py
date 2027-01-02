import os
import time
import requests
import sqlite3
from dotenv import load_dotenv

load_dotenv("token.env")
conn = sqlite3.connect("database.db")
cursor = conn.cursor()
cookie=os.getenv("COOKIE")
Mcookie=os.getenv("MCOOKIE")
Bcookie=os.getenv("BCOOKIE")
Tcookie=os.getenv("TCOOKIE")
Ccookie=os.getenv("CCOOKIE")
Jcookie=os.getenv("JCOOKIE")
PRcookie=os.getenv("PRCOOKIE")
userAgent = os.getenv("USERAGENT")

headers = {"Cookie": cookie, "User-Agent": userAgent,}
Mheaders = {"Cookie": Mcookie, "User-Agent": userAgent,}
Bheaders = {"Cookie": Bcookie, "User-Agent": userAgent,}
Theaders = {"Cookie": Tcookie, "User-Agent": userAgent,}
Cheaders = {"Cookie": Ccookie, "User-Agent": userAgent,}
Jheaders = {"Cookie": Jcookie, "User-Agent": userAgent,}
PRheaders = {"Cookie": PRcookie, "User-Agent": userAgent,}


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

#here I activate programs I wanna update MANUALLY, 1 = update
crossroads = 0
phantom = 0
molten = 0
#survive = 0
#cq = 0
#coral = 0
#schredder = 0
#upkink = 0
#voyage = 0
bashed = 0
taiyaki = 0
cupid = 0
jusStudy = 0
prizepool = 0




cursor.execute("SELECT * FROM items")
if crossroads == 1:
    r = requests.get(f"https://crossroads.hackclub.com/api/shop/items", headers=headers)
    if isinstance(r.json(), list):
        for item in r.json():
                name = item.get("name")
                price = item.get("price")
                kind = item.get("kind")
                program = "Crossroads"
                description = item.get("description")
                imageURL = item.get("image_url")
                cursor.execute(
        """
        INSERT INTO items (name, price, program, type, description, imageURL)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
            price = MIN(items.price, excluded.price)
        """,
        (name, price, program, kind, description,imageURL),
    )

                print(item.get("name"))
    conn.commit()

if phantom == 1:
    r = requests.get(f"https://phantom.hackclub.com/api/shop", headers=headers)
    for item in r.json().get("products", []):
            name = item.get("name")
            us_hours = ((item.get("prices") or {}).get("us") or {}).get("priceHours")
            price = 10 * us_hours if us_hours is not None else None
            kind = item.get("kind")
            program = "Phantom"
            description = item.get("description")
            imageURL = item.get("imageUrl")
            cursor.execute(
    """
    INSERT INTO items (name, price, program, type, description, imageURL)
    VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
        price = MIN(items.price, excluded.price)
    """,
    (name, price, program, kind, description, imageURL),
)

            print(item.get("name"))

    conn.commit()

if molten == 1:
    r = requests.get(f"https://molten.hackclub.com/api/shop", headers=Mheaders)
    if isinstance(r.json(), list):
        for item in r.json():
            name = item.get("name")
            price = item.get("price")
            if item.get("digital") == True:
                kind = "digital"
            else:
              kind = "physical"
            program = "Molten"
            description = item.get("description")
            url = item.get("imageUrl")
            if url:
                imageURL = f"https://molten.hackclub.com/{url.lstrip('/')}"
            else:
                imageURL = None  

            cursor.execute(
      """
       INSERT INTO items (name, price, program, type, description, imageURL)
       VALUES (?, ?, ?, ?, ?, ?)
       ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
       price = MIN(items.price, excluded.price)
        """,
        (name, price, program, kind, description, imageURL),
    )
            print(item.get("name"))
    conn.commit()

if  bashed == 1:
    r = requests.get("https://bashed.hackclub.com/api/shop", headers=Bheaders)
    for item in r.json():
        name = item.get("name")
        price = item.get("price")
        kind = "Nothing provided"
        program = "Bashed"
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
        print(name)

    conn.commit()

if  taiyaki == 1:
    r = requests.get("https://taiyaki.hackclub.com/api/shop/items", headers=Theaders)
    for item in r.json():
        name = item.get("name")
        price = item.get("cost")
        if item.get("digital") == True:
            kind = "digital"
        else:
            kind = "physical"
        program = "Taiyaki"
        description = item.get("description")
        imageURL = item.get("imageUrl")
        cursor.execute(
            """
            INSERT INTO items (name, price, program, type, description, imageURL)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
                price = MIN(items.price, excluded.price)
            """,
            (name, price, program, kind, description, imageURL),
        )
        print(name)

    conn.commit()



if cupid == 1:
    r = requests.get("https://cupid.hackclub.com/api/shop", headers=Cheaders)
    for item in r.json().get("items", []):
        name = item.get("name")
        price = item.get("price")
        kind = "Nothing provided"
        program = "Cupid"
        description = item.get("description")
        imageURL = item.get("image")
        cursor.execute(
            """
            INSERT INTO items (name, price, program, type, description, imageURL)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
                price = MIN(items.price, excluded.price)
            """,
            (name, price, program, kind, description, imageURL),
        )
        print(name)

    conn.commit()

if jusStudy == 1:
    r = requests.get("https://jus-study.hackclub.com/api/shop/regions/36cf1795-d95b-43ae-b566-6e3ae80ccfaa/items", headers=Jheaders)
    print("Request failed:", r.status_code, r.text[:200])
    for item in r.json().get("items", []):
        name = item.get("name")
        price = item.get("price")
        kind = "Nothing provided"
        program = "Jus-study"
        description = item.get("description")
        imageURL = item.get("image")
        cursor.execute(
            """
            INSERT INTO items (name, price, program, type, description, imageURL)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
                price = MIN(items.price, excluded.price)
            """,
            (name, price, program, kind, description, imageURL),
        )
        print(name)

    conn.commit()

if prizepool == 1:
    r = requests.get(f"https://prizepool.hackclub.com/api/shop", headers=PRheaders)
    for item in r.json().get("products", []):
            name = item.get("name")
            us_hours = ((item.get("prices") or {}).get("us") or {}).get("priceHours")
            price = 10 * us_hours if us_hours is not None else None
            kind = item.get("kind")
            program = "Prizepool"
            description = item.get("description")
            imageURL = item.get("imageUrl")
            cursor.execute(
    """
    INSERT INTO items (name, price, program, type, description, imageURL)
    VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT(name, program, type, COALESCE(description, '')) DO UPDATE SET
        price = MIN(items.price, excluded.price)
    """,
    (name, price, program, kind, description, imageURL),
)

            print(item.get("name"))

    conn.commit()