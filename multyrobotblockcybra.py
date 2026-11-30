import asyncio
import json
import time
import logging
import os
import hashlib
from pathlib import Path

import aiofiles

logging.basicConfig(level=logging.INFO)

BLOCKCHAIN_FILE = Path("blockchain.json")


def hash_data(data):
    """Return a deterministic double-SHA256 hex digest."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    elif not isinstance(data, (bytes, bytearray)):
        data = str(data).encode("utf-8")

    first_hash = hashlib.sha256(data).digest()
    return hashlib.sha256(first_hash).hexdigest()


class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        payload = json.dumps(
            {
                "index": self.index,
                "timestamp": self.timestamp,
                "data": self.data,
                "previous_hash": self.previous_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hash_data(payload)

    def to_dict(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "hash": self.hash,
        }

    @staticmethod
    def from_dict(data):
        block = Block(
            data["index"],
            data["timestamp"],
            data["data"],
            data["previous_hash"],
        )
        block.hash = data["hash"]
        return block


class Blockchain:
    def __init__(self):
        self.chain = []
        self.lock = asyncio.Lock()

    async def initialize(self):
        await self.load_chain()
        logging.info("Blockchain initialized with %s blocks", len(self.chain))

    def genesis(self):
        return Block(0, time.time(), {"type": "genesis"}, "0")

    def latest(self):
        return self.chain[-1] if self.chain else self.genesis()

    async def add_block(self, data):
        async with self.lock:
            if not self.chain:
                self.chain = [self.genesis()]
            if not self.validate():
                raise ValueError("Cannot append to an invalid blockchain")

            block = Block(len(self.chain), time.time(), data, self.chain[-1].hash)
            self.chain.append(block)

            if not await self.save_chain():
                self.chain.pop()
                raise OSError("Block was not persisted; in-memory chain rolled back")

            logging.info("Added and persisted block %s", block.index)
            return block

    def validate(self):
        if not self.chain:
            logging.warning("Blockchain is empty")
            return False

        genesis = self.chain[0]
        if (
            genesis.index != 0
            or genesis.previous_hash != "0"
            or genesis.hash != genesis.calculate_hash()
        ):
            logging.warning("Blockchain genesis block is invalid")
            return False

        for expected_index, current in enumerate(self.chain[1:], start=1):
            previous = self.chain[expected_index - 1]
            if (
                current.index != expected_index
                or current.previous_hash != previous.hash
                or current.hash != current.calculate_hash()
            ):
                logging.warning("Blockchain invalid at block %s", current.index)
                return False

        return True

    async def save_chain(self):
        temp_file = Path(f"{BLOCKCHAIN_FILE}.tmp")
        try:
            payload = json.dumps(
                [block.to_dict() for block in self.chain],
                indent=2,
                sort_keys=True,
            )
            async with aiofiles.open(temp_file, "w", encoding="utf-8") as file:
                await file.write(payload)
            os.replace(temp_file, BLOCKCHAIN_FILE)
            return True
        except Exception:
            logging.exception("Failed to save blockchain")
            try:
                temp_file.unlink(missing_ok=True)
            except OSError:
                logging.exception("Could not remove temporary blockchain file")
            return False

    async def load_chain(self):
        if not BLOCKCHAIN_FILE.exists():
            self.chain = [self.genesis()]
            if not await self.save_chain():
                raise OSError("Could not persist the initial genesis block")
            return

        try:
            async with aiofiles.open(BLOCKCHAIN_FILE, "r", encoding="utf-8") as file:
                content = await file.read()

            raw_chain = json.loads(content)
            if not isinstance(raw_chain, list) or not raw_chain:
                raise ValueError("Blockchain file must contain a non-empty list")

            loaded_chain = [Block.from_dict(item) for item in raw_chain]
            self.chain = loaded_chain
            if not self.validate():
                raise ValueError("Stored blockchain failed integrity validation")
        except Exception:
            logging.exception("Stored blockchain is invalid; preserving it before recovery")
            backup_file = Path(f"{BLOCKCHAIN_FILE}.corrupt-{int(time.time())}")
            try:
                os.replace(BLOCKCHAIN_FILE, backup_file)
            except OSError:
                logging.exception("Could not preserve the invalid blockchain file")
            self.chain = [self.genesis()]
            if not await self.save_chain():
                raise OSError("Could not create a replacement genesis blockchain")


class ChatCybraParlament:
    def __init__(self):
        self.messages = []
        self.lock = asyncio.Lock()

    async def add_message(self, sender, content):
        async with self.lock:
            message = {
                "timestamp": time.time(),
                "sender": str(sender),
                "content": str(content),
            }
            self.messages.append(message)
            logging.info("New chat message from %s", message["sender"])
            return message

    async def get_recent_messages(self, limit=10):
        if limit <= 0:
            return []
        async with self.lock:
            return self.messages[-limit:]


async def main():
    blockchain = Blockchain()
    await blockchain.initialize()
    await blockchain.add_block({"type": "transaction", "amount": 100})

    chat = ChatCybraParlament()
    await chat.add_message("Alice", "Hello Cybra Parliament!")
    recent = await chat.get_recent_messages()
    logging.info("Recent messages: %s", recent)


if __name__ == "__main__":
    asyncio.run(main())
