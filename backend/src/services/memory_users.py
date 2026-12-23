"""
Stand-in for the MongoDB users collection when no connection string is set.

ponytail: accounts live in this process and vanish on restart; set
MONGO_CONNECTION_STRING to keep them.
"""

import uuid


class MemoryUsers:
    def __init__(self) -> None:
        self._users: dict[str, dict] = {}

    async def find_one(self, query: dict) -> dict | None:
        return self._users.get(query["email"])

    async def update_one(self, query: dict, update: dict, upsert: bool = False) -> None:
        user = self._users.get(query["email"])
        if user is None:
            if not upsert:
                return
            user = self._users[query["email"]] = {"_id": uuid.uuid4().hex, **update.get("$setOnInsert", {})}
        user.update(update.get("$set", {}))

    async def find_one_and_update(self, query: dict, update: dict, **_: object) -> dict | None:
        await self.update_one(query, update)
        return await self.find_one(query)
