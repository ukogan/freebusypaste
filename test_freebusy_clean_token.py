"""Tests that the Google OAuth token file is written owner-only (0600).

Run: python3 -m unittest test_freebusy_clean_token
The Google client libraries are stubbed so the test runs without them.
"""

import os
import stat
import sys
import tempfile
import types
import unittest
from unittest import mock

# Stub the Google libraries so freebusy_clean imports without them installed.
for name in [
    "google", "google.auth", "google.auth.transport", "google.auth.transport.requests",
    "google.oauth2", "google.oauth2.credentials", "google_auth_oauthlib",
    "google_auth_oauthlib.flow", "googleapiclient", "googleapiclient.discovery",
    "googleapiclient.errors",
]:
    sys.modules.setdefault(name, mock.MagicMock())

import freebusy_clean  # noqa: E402


def mode_of(path):
    return stat.S_IMODE(os.stat(path).st_mode)


class TokenPermissionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "token.json")
        self.old_umask = os.umask(0o022)

    def tearDown(self):
        os.umask(self.old_umask)
        self.tmp.cleanup()

    def test_new_token_file_is_owner_only(self):
        freebusy_clean.save_token('{"token": "FAKE_TOKEN"}', self.path)
        self.assertEqual(mode_of(self.path), 0o600)
        with open(self.path) as f:
            self.assertEqual(f.read(), '{"token": "FAKE_TOKEN"}')

    def test_existing_world_readable_token_is_tightened(self):
        with open(self.path, "w") as f:
            f.write("old")
        os.chmod(self.path, 0o644)
        freebusy_clean.save_token('{"token": "FAKE_TOKEN"}', self.path)
        self.assertEqual(mode_of(self.path), 0o600)

    def test_existing_token_is_tightened_on_load(self):
        with open(self.path, "w") as f:
            f.write("{}")
        os.chmod(self.path, 0o644)
        with mock.patch.object(freebusy_clean, "TOKEN_FILE", self.path), \
             mock.patch.object(freebusy_clean, "Credentials") as creds_cls, \
             mock.patch.object(freebusy_clean, "build"):
            creds_cls.from_authorized_user_file.return_value.valid = True
            freebusy_clean.authenticate_google_calendar()
        self.assertEqual(mode_of(self.path), 0o600)


if __name__ == "__main__":
    unittest.main()
