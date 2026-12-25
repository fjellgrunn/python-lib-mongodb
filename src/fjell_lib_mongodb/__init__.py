"""Full Fjell Items as native BSON documents with guarded writes and direct parent lookups."""

from __future__ import annotations

from typing import Any

from bson import Int64, ObjectId
from fjell_core import Conflict, Duplicate
from fjell_store_codec import Packet, StoreCodec
from fjell_types import Invalid, Item, Key, check
from fjell_validation import same_identity
from pymongo import ReadPreference, WriteConcern
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

Doc = dict[str, Any]
_SIMPLE = {"locale": "simple"}


def _coordinates(p: Packet) -> Doc:
    return {
        "_id": p.address,
        "space": p.space,
        "kind": p.kind,
        "owner": p.owner,
        "token": p.token,
    }


def _document(p: Packet) -> Doc:
    # Keep fields native and visible to authorized MongoDB queries.
    return {**_coordinates(p), "generation": ObjectId(), "item": p.item.to_dict()}


def _plain(v: Any, depth: int = 0) -> Any:
    check(depth <= 64, "nested BSON value")
    if isinstance(v, dict):
        return {k: _plain(x, depth + 1) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain(x, depth + 1) for x in v]
    if isinstance(v, Int64):
        return int(v)
    if v is None or type(v) in (int, str, bool):
        return v
    raise Invalid("unsupported BSON scalar")


class MongoStore:
    """A dedicated collection. The caller owns the driver and permission policy."""

    def __init__(self, collection: Collection[Doc], codec: StoreCodec) -> None:
        self._db = collection.with_options(
            read_preference=ReadPreference.PRIMARY, write_concern=WriteConcern("majority")
        )
        self._codec = codec

    def initialize(self) -> None:
        """Create the direct-child index, only in an approved collection."""
        self._db.create_index(
            [("space", 1), ("kind", 1), ("owner", 1), ("token", 1)],
            name="fjell_children_s1",
            collation=_SIMPLE,
        )

    def _decode(self, doc: Doc) -> Packet:
        check(
            len(doc) == 7 and isinstance(doc.get("generation"), ObjectId),
            "invalid document shape",
        )
        packet = self._codec.pack(Item(_plain(doc.get("item"))))
        check(
            all(doc.get(k) == v for k, v in _coordinates(packet).items()),
            "inconsistent document",
        )
        return packet

    def get(self, key: Key) -> Item | None:
        addr = self._codec.address(key)
        doc = self._db.find_one({"_id": addr}, collation=_SIMPLE)
        if doc is None:
            return None
        p = self._decode(doc)
        check(p.address == addr, "wrong address")
        return p.item

    def create(self, item: Item) -> None:
        packet = self._codec.pack(item)
        try:
            self._db.insert_one(_document(packet))
        except DuplicateKeyError:
            # An application-defined unique index can fail for a different reason.
            if (
                self._db.find_one({"_id": packet.address}, {"_id": 1}, collation=_SIMPLE)
                is not None
            ):
                raise Duplicate from None
            raise

    def _match(self, expected: Item) -> Doc:
        p = self._codec.pack(expected)
        doc = self._db.find_one({"_id": p.address}, collation=_SIMPLE)
        if doc is None or self._decode(doc).body != p.body:
            raise Conflict
        # Use this exact BSON field order even when another runtime did the insert.
        return {
            **_coordinates(p),
            "generation": doc["generation"],
            "item": {"$eq": doc["item"]},
        }

    def replace(self, expected: Item, replacement: Item) -> None:
        check(isinstance(replacement, Item), "full replacement required")
        same_identity(expected, replacement)
        update = _document(self._codec.pack(replacement))
        result = self._db.replace_one(self._match(expected), update, collation=_SIMPLE)
        if result.matched_count != 1:
            raise Conflict

    def remove(self, expected: Item) -> None:
        result = self._db.delete_one(self._match(expected), collation=_SIMPLE)
        if result.deleted_count != 1:
            raise Conflict

    def children(
        self, kt: str, parent: Key | None, *, limit: int = 50, offset: int = 0
    ) -> list[Item]:
        """Return the specified direct children in binary token order."""
        owner = self._codec.group(kt, parent, limit, offset)
        query = {"space": self._codec.space, "kind": kt, "owner": owner}
        result = []
        with (
            self._db.find(query, collation=_SIMPLE)
            .sort("token", 1)
            .skip(offset)
            .limit(limit) as cursor
        ):
            for doc in cursor:
                p = self._decode(doc)
                check(p.owner == owner and p.kind == kt, "wrong group")
                result.append(p.item)
        return result
