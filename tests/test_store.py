import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import pytest
from bson import ObjectId
from fjell_core import Conflict, Duplicate, Store, copy_verified
from fjell_store_codec import StoreCodec
from fjell_types import Invalid, loads
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

from fjell_lib_mongodb import MongoStore

fix = Path(__file__).resolve().parents[1] / "fixtures"
domain = json.loads((fix / "ledger.json").read_text())
rows = loads((fix / "ledger-items.json").read_text())
entry = rows[2]
changed = entry.with_fields(category="adjustment")


@pytest.fixture()
def env():
    url = os.environ["FJELL_MONGO_URL"]
    assert re.fullmatch(r"mongodb://(?:127\.0\.0\.1|localhost|\[::1\]):[0-9]{1,5}/?", url)
    scope = "a" + uuid4().hex
    with MongoClient(url, serverSelectionTimeoutMS=5000, directConnection=True) as client:
        db = client.fjell_test[scope]
        try:
            yield db, StoreCodec(domain, scope), StoreCodec(domain, scope.upper())
        finally:
            db.drop()


def test_store(env):
    db, c, d = env
    store: Store = MongoStore(db, c)
    other = MongoStore(db, d)
    assert store.get(entry.key) is None
    for row in rows:
        store.create(row)
        assert store.get(row.key) == row
        assert other.get(row.key) is None
    with pytest.raises(Duplicate):
        store.create(changed)
    assert copy_verified(store, other, entry.key)
    assert not copy_verified(store, other, entry.key)
    with pytest.raises(Invalid):
        store.replace(entry, rows[3])
    with pytest.raises(Invalid):
        store.replace(entry, None)
    with pytest.raises(ValueError):
        store.replace(entry, entry.with_fields(extra=True))
    assert store.get(entry.key) == entry
    store.replace(entry, changed)
    with pytest.raises(Conflict):
        store.remove(entry)
    with pytest.raises(Conflict):
        store.replace(entry, changed)
    assert store.get(entry.key) == changed
    assert other.get(entry.key) == entry
    store.remove(changed)
    assert store.get(entry.key) is None
    with pytest.raises(Conflict):
        store.replace(changed, entry)
    with pytest.raises(Conflict):
        store.remove(entry)


def test_races(env):
    db, c, _ = env
    store = MongoStore(db, c)

    def race(action, error, prefix):
        gate = Barrier(6)

        def run(i):
            gate.wait(timeout=10)
            try:
                row = entry.with_fields(category=prefix + str(i))
                action(row)
                return row
            except error:
                return None

        with ThreadPoolExecutor(max_workers=6) as pool:
            winners = list(filter(None, pool.map(run, range(6))))
        assert len(winners) == 1
        assert store.get(entry.key) == winners[0]
        return winners[0]

    initial = race(store.create, Duplicate, "op")
    race(lambda row: store.replace(initial, row), Conflict, "revision")


def test_direct_children(env):
    db, c, d = env
    store = MongoStore(db, c)
    store.initialize()
    store.initialize()
    assert "fjell_children_s1" in db.index_information()
    for row in reversed(rows):
        store.create(row)
    MongoStore(db, d).create(entry)
    assert store.children("account", None) == rows[:1]
    assert store.children("entry", rows[1].key) == rows[2:4]
    assert store.children("entry", rows[1].key, limit=1, offset=1) == rows[3:4]
    assert store.children("entry", rows[1].key, limit=1, offset=2) == []
    assert store.children("entry", rows[0].key.child("statement", "else")) == []
    with pytest.raises(Invalid):
        store.children("entry", None)
    with pytest.raises(Invalid):
        store.children("entry", rows[0].key)
    with pytest.raises(Invalid):
        store.children("entry", rows[1].key, limit=0)
    with pytest.raises(Invalid):
        store.children("entry", rows[1].key, offset=-1)
    assert (
        db.find_one({"_id": c.address(entry.key)})["item"]["refs"]["merchant"]["key"]["pk"]
        == "m-9"
    )


def test_rejects_misplaced_and_damaged_records(env):
    db, c, d = env
    store = MongoStore(db, c)
    store.create(entry)
    query = {"_id": c.address(entry.key)}
    raw = db.find_one(query)
    for updates in [
        {"space": d.space},
        {"owner": "bad"},
        {"token": "bad"},
        {"kind": "wrong"},
        {"extra": 1},
        {"generation": "bad"},
        {"item": changed.to_dict() | {"amountMinor": 1.25}},
        {"item": rows[3].to_dict()},
    ]:
        db.replace_one(query, raw | updates)
        with pytest.raises(ValueError):
            store.get(entry.key)
        with pytest.raises(ValueError):
            store.remove(entry)
        with pytest.raises(ValueError):
            store.replace(entry, changed)
        assert db.find_one(query) == raw | updates
    with pytest.raises(ValueError):
        store.children("entry", rows[1].key)


def test_native_int64_and_other_indexes(env):
    db, c, _ = env
    store = MongoStore(db, c)
    db.create_index("item.currency", unique=True)
    huge = entry.with_fields(amountMinor=2**53 - 1)
    store.create(huge)
    assert store.get(entry.key) == huge
    assert db.count_documents({"item.amountMinor": {"$type": "long"}}) == 1
    with pytest.raises(DuplicateKeyError):
        store.create(rows[3])
    store.replace(huge, entry)
    assert store.get(entry.key) == entry


@pytest.mark.parametrize("method", ["replace_one", "delete_one"])
def test_write_guard_closes_read_write_gap(env, monkeypatch, method):
    db, c, _ = env
    store = MongoStore(db, c)
    store.create(entry)
    original = getattr(type(db), method)

    def interleave(collection, query, *args, **kw):
        db.update_one({"_id": c.address(entry.key)}, {"$set": {"generation": ObjectId()}})
        return original(collection, query, *args, **kw)

    monkeypatch.setattr(type(db), method, interleave)
    with pytest.raises(Conflict):
        if method == "replace_one":
            store.replace(entry, changed)
        else:
            store.remove(entry)
    assert store.get(entry.key) == entry
