# tests/test_import_script.py
# Unit tests for scripts/import_to_mariadb.py.

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "import_to_mariadb.py"
_spec = importlib.util.spec_from_file_location("import_to_mariadb", _SCRIPT)
import_script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(import_script)


def _channel_inserts(db):
    """Params (guild_id, channel_id, significance) of each channel insert."""
    return [
        c.args[1]
        for c in db.execute.await_args_list
        if "INSERT INTO guild_known_channels" in c.args[0]
    ]


@pytest.fixture
def import_db():
    db = MagicMock()
    db.execute = AsyncMock(return_value={"id": 1})
    return db


@pytest.mark.asyncio
async def test_import_guilds_channel_significance_list(import_db):
    """Legacy Mongo stores channel significance as a list, as it does for roles."""
    guilds = [
        {
            "_id": "245189311681527808",
            "name": "Networking",
            "known_roles": [
                {
                    "id": "581525850646904845",
                    "name": "Members",
                    "significance": ["Member"],
                },
            ],
            "known_channels": [
                {
                    "id": "245189311681527808",
                    "name": "general",
                    "significance": ["greeting"],
                },
                {
                    "id": "773376291519856640",
                    "name": "periphery-administrative",
                    "significance": ["periphery_greeting"],
                },
            ],
        }
    ]

    assert await import_script.import_guilds(import_db, guilds) == 1
    assert _channel_inserts(import_db) == [
        ("245189311681527808", "245189311681527808", "greeting"),
        ("245189311681527808", "773376291519856640", "periphery_greeting"),
    ]


@pytest.mark.asyncio
async def test_import_guilds_channel_significance_forms(import_db):
    """A string still works; a list gives one row per value; empty or null, none."""
    guilds = [
        {
            "_id": "1",
            "name": "g",
            "known_roles": [],
            "known_channels": [
                {"id": 10, "significance": "greeting"},
                {"id": 11, "significance": ["log", "mirror"]},
                {"id": 12, "significance": []},
                {"id": 13, "significance": None},
                {"id": 14},
            ],
        }
    ]

    await import_script.import_guilds(import_db, guilds)
    assert _channel_inserts(import_db) == [
        ("1", "10", "greeting"),
        ("1", "11", "log"),
        ("1", "11", "mirror"),
    ]
