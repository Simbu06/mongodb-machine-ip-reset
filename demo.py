"""Verify the reset filter and report counts without connecting to MongoDB."""
from unittest.mock import MagicMock, patch
import automation as app

for name, matched, modified in [("east", 25, 19), ("west", 14, 0)]:
    client = MagicMock()
    collection = client[app.DATABASE_NAME][app.COLLECTION_NAME]
    result = collection.update_many.return_value
    result.matched_count, result.modified_count = matched, modified
    with patch.object(app, "MongoClient", return_value=client):
        report = app.reset_machine_ip(name, "mock")
    collection.update_many.assert_called_once_with(
        {"status": 0}, {"$set": {"machineip": None}}
    )
    assert report["success"] and report["modified"] == modified
    client.close.assert_called_once()
