# fjell-lib-mongodb · Python

Use a MongoDB collection for conditional writes and point reads. Page through direct children by full parent key and child kind.

[Source release 0.1.0](https://github.com/fjellgrunn/python-lib-mongodb/tree/18330d1c7edcd58ba718f96b8cda55d97447c3c2) · [Tests](tests) · [Integration checks](docs/playbooks.md)

## Read direct children

Select entries by kind and the entire parent token. Sort by complete identity before applying a page limit. With entry `0` under each of two accounts, a page for account `A` must exclude the entry under `B`.

**Public API** · `MongoStore`

## Install in an application

Use Python 3.11 or later with Git. Run this in a virtual environment.

```sh
python -m pip install 'fjell-lib-mongodb @ git+https://github.com/fjellgrunn/python-lib-mongodb@18330d1c7edcd58ba718f96b8cda55d97447c3c2'
```

[API reference](https://getfjell.com/lib-mongodb.html?language=python) · [Diagram](https://getfjell.com/diagrams.html?language=python#flow-lib-mongodb) · [Dependencies](https://getfjell.com/architecture.html?language=python#part-lib-mongodb)

## Run the example

This is a v0.1.0 source project. Start in a clean checkout with Python 3.11+ in a virtual environment.
Use an isolated local MongoDB server with permission to create and drop test collections in `fjell_test`. CI uses MongoDB 8. The example runs on a disposable collection named with a random suffix. It removes that collection when finished.

```sh
export FJELL_MONGO_URL=mongodb://127.0.0.1:27017
python -m pip install . && python examples/demo.py
```

The direct-child page returns four field values in key order, 7, 1, 9 and 4. It includes historical records under the selected parent.

<details>
<summary>Sample application · fixture values and source</summary>

The first team’s 2026 season returns shirts 7, 1, 9 and 4 in token order. This page includes historical registrations, including ones that have ended.

```python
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
```

</details>

## When to use it

Use this collection for primary and contained Items, direct-child pages, insert-only creates and conditional whole-document replacements and removals. The application supplies permissions and lifecycle policy. Calling initialize creates the direct-child index explicitly.

If writes must update multiple records atomically, design the application transaction with the driver. If a point lookup with expiry is sufficient, consider Redis. For aggregates over a frozen export, use a reporting store.

## Document layout

| Field | Purpose |
| --- | --- |
| `_id` | [Store Codec](https://github.com/fjellgrunn/python-store-codec) address for one scope and typed key |
| `space` | Domain, version and authorized scope |
| `kind` · `owner` · `token` | Indexed coordinate, immediate-parent token and complete typed identity |
| `generation` | Fresh BSON ObjectId for each successful write |
| `item` | Full native document with `key`, `events`, declared scalar fields and independent reference keys |

Use an application-owned collection with simple binary collation, default driver BSON codecs, and ordinary acknowledged writes. The adapter requests primary reads, majority writes and simple read and mutation comparisons. Initialize the compound index once with a migration identity, then remove index management from ordinary runtime work. A child query constrains `space`, `kind` and `owner` and sorts by `token`. Offset pages may shift across concurrent changes. A primary listing uses a null or absent parent. Valid limits are 1–1000 at offsets 0–1,000,000.

`create` inserts. An occupied address raises a duplicate. A different unique constraint error is propagated. `replace` and `remove` compare the full logical snapshot, then match the generation and original BSON in a single conditional mutation. This second check closes the race between the read and the mutation. A body that changed and returned to the expected values **before** that read compares equal. Carry a domain revision when every intervening edit matters.

Use a new collection for this layout. If a collection already has documents, stage a verified import in a separate collection. Use one database connection pool per application lifecycle outside the standalone demo. Keep identifiers and body data out of error reports. Authorize all reads and mutations, including references to other Items. No parent creation, cascade or multi-document transaction is implicit.

## Verify a change

```sh
export FJELL_MONGO_URL=mongodb://127.0.0.1:27017
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

Use the pinned revisions in this repository. See the [playbooks](docs/playbooks.md)
for failure cases and the [Apache 2.0 license](LICENSE) for terms.
