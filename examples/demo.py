import json
import os
import re
from pathlib import Path
from uuid import uuid4

from fjell_store_codec import StoreCodec
from fjell_types import loads
from pymongo import MongoClient

from fjell_lib_mongodb import MongoStore

url = os.environ["FJELL_MONGO_URL"]
if not re.fullmatch(r"mongodb://(?:127\.0\.0\.1|localhost|\[::1\]):[0-9]{1,5}/?", url):
    raise SystemExit("Use an isolated local MongoDB server")
fixtures = Path(__file__).resolve().parents[1] / "fixtures"
codec = StoreCodec(json.loads((fixtures / "cup.json").read_text()), "demo")
rows = codec.snapshot(loads((fixtures / "cup-items.json").read_text()))
season = next(row for row in rows if row.key.kt == "season")
with MongoClient(url, serverSelectionTimeoutMS=5000, directConnection=True) as client:
    db = client.fjell_test["demo_" + uuid4().hex]
    try:
        store = MongoStore(db, codec)
        store.initialize()
        for row in rows:
            store.create(row)
        roster = store.children("registration", season.key)
        print(
            json.dumps(
                {"season": season.key.pk, "shirts": [r.to_dict()["shirt"] for r in roster]}
            )
        )
    finally:
        db.drop()
