import tempfile
import unittest
from pathlib import Path

import multyrobotblockcybra as module


class BlockchainTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_file = module.BLOCKCHAIN_FILE
        module.BLOCKCHAIN_FILE = Path(self.temp_dir.name) / "blockchain.json"

    async def asyncTearDown(self):
        module.BLOCKCHAIN_FILE = self.original_file
        self.temp_dir.cleanup()

    async def test_initialize_creates_valid_genesis(self):
        chain = module.Blockchain()
        await chain.initialize()

        self.assertEqual(len(chain.chain), 1)
        self.assertTrue(chain.validate())
        self.assertTrue(module.BLOCKCHAIN_FILE.is_file())

    async def test_add_block_persists_and_reloads(self):
        chain = module.Blockchain()
        await chain.initialize()
        block = await chain.add_block({"kind": "test", "value": 7})

        self.assertEqual(block.index, 1)
        self.assertTrue(chain.validate())

        restored = module.Blockchain()
        await restored.initialize()
        self.assertEqual(len(restored.chain), 2)
        self.assertEqual(restored.chain[1].data["value"], 7)
        self.assertTrue(restored.validate())

    async def test_validation_detects_tampering(self):
        chain = module.Blockchain()
        await chain.initialize()
        await chain.add_block({"kind": "test"})
        chain.chain[1].data["kind"] = "changed"

        self.assertFalse(chain.validate())

    async def test_corrupt_file_is_preserved_and_recovered(self):
        module.BLOCKCHAIN_FILE.write_text("{invalid json", encoding="utf-8")

        chain = module.Blockchain()
        await chain.initialize()

        self.assertEqual(len(chain.chain), 1)
        self.assertTrue(chain.validate())
        backups = list(Path(self.temp_dir.name).glob("blockchain.json.corrupt-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "{invalid json")

    async def test_chat_limit_zero_returns_no_messages(self):
        chat = module.ChatCybraParlament()
        await chat.add_message("tester", "hello")

        self.assertEqual(await chat.get_recent_messages(0), [])
        self.assertEqual(len(await chat.get_recent_messages(1)), 1)

    def test_hash_data_is_deterministic(self):
        self.assertEqual(module.hash_data("cybra"), module.hash_data(b"cybra"))


if __name__ == "__main__":
    unittest.main()
