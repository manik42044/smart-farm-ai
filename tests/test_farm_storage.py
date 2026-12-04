"""Tests for private, session-scoped farm storage used by hosted demos."""
import os
import sys
import types
import unittest
from unittest.mock import patch

from smartfarm import farms


class FarmSessionStorageTests(unittest.TestCase):
    def setUp(self):
        self.state = {}
        self.fake_streamlit = types.SimpleNamespace(session_state=self.state)
        self.streamlit_patch = patch.dict(sys.modules, {"streamlit": self.fake_streamlit})
        self.streamlit_patch.start()
        self.env_patch = patch.dict(os.environ, {"SMARTFARM_SESSION_STORAGE": "true"})
        self.env_patch.start()

    def tearDown(self):
        self.env_patch.stop()
        self.streamlit_patch.stop()

    def test_session_storage_is_per_session_and_saves_profile(self):
        farm = {"farm_name": "Demo Farm", "land_area": 2, "area_unit": "acres"}
        farms.save_farm(farm)
        self.assertIn("Demo Farm", farms.load_farms())
        self.assertEqual(farms.load_farms()["Demo Farm"]["land_area"], 2)

    def test_journal_updates_session_storage(self):
        farms.save_farm({"farm_name": "Demo Farm", "journal": []})
        result = farms.add_activity("Demo Farm", "Irrigation", "2026-12-05", "Test entry")
        self.assertEqual(len(result), 1)
        self.assertEqual(farms.load_farms()["Demo Farm"]["journal"][0]["activity"], "Irrigation")

    def test_delete_removes_only_current_session_profile(self):
        farms.save_farm({"farm_name": "Demo Farm"})
        farms.delete_farm("Demo Farm")
        self.assertEqual(farms.load_farms(), {})


if __name__ == "__main__":
    unittest.main()
