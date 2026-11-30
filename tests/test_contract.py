import json
import unittest
from host import Host, Map

HOST = Host()
Q = HOST.load("contracts/quake_dispatch.py")
WALLETS = ["0x" + c * 40 for c in "abcd"]


class QuakeTest(unittest.TestCase):
    def setUp(self):
        HOST.proposed = None
        HOST.responses.clear()
        HOST.message.sender_address = WALLETS[0]
        self.contract = Q.QuakeDispatch()
        self.contract.records = Map()
        self.key = self.contract.open_case("us00001", json.dumps(WALLETS[1:]))

    def record(self, mag=7.5, status="reviewed"):
        event = {"id": "us00001", "properties": {"type": "earthquake", "mag": mag,
                 "status": status, "time": 1234, "updated": 1235}}
        HOST.responses[Q.SOURCE + "us00001"] = (200, json.dumps(event).encode())

    def state(self):
        return json.loads(self.contract.get_case(self.key))

    def test_unreviewed_can_retry_and_severity_selects_roles(self):
        self.record(7.8, "automatic")
        self.contract.activate(self.key)
        self.assertEqual(self.state()["state"], "UNREVIEWED")
        self.record(7.8)
        self.contract.activate(self.key)
        self.assertEqual(set(self.state()["tasks"]), set(Q.ROLES))

    def test_below_policy_cannot_open_tasks(self):
        self.record(7.19)
        self.contract.activate(self.key)
        self.assertEqual(self.state()["state"], "BELOW_POLICY")
        self.assertEqual(self.state()["tasks"], {})
        with self.assertRaisesRegex(ValueError, "ALREADY_DECIDED"):
            self.contract.activate(self.key)

    def test_forged_magnitude_rejected_by_independent_fetch(self):
        self.record(7.0)
        truthful = Q.event_record("us00001")
        HOST.proposed = Q.pack({**truthful, "milli": 7900})
        with self.assertRaisesRegex(ValueError, "NO_CONSENSUS"):
            self.contract.activate(self.key)
        self.assertEqual(self.state()["state"], "PENDING")

    def test_unknown_event_and_duplicate_roster_fail_closed(self):
        HOST.responses[Q.SOURCE + "us00001"] = (404, b"")
        with self.assertRaisesRegex(ValueError, "CATALOG_UNAVAILABLE"):
            self.contract.activate(self.key)
        with self.assertRaisesRegex(ValueError, "INVALID_ROSTER"):
            self.contract.open_case("us00002", json.dumps([WALLETS[1]]*3))
        self.assertEqual(self.state()["state"], "PENDING")

    def test_revision_permissions_and_closure(self):
        self.record()
        self.contract.activate(self.key)
        role, other = Q.ROLES[:2]
        with self.assertRaisesRegex(ValueError, "ASSIGNEE_ONLY"):
            self.contract.submit(self.key, role, "1"*64)
        HOST.message.sender_address = WALLETS[1]
        self.contract.submit(self.key, role, "1"*64)
        with self.assertRaisesRegex(ValueError, "OWNER_ONLY"):
            self.contract.review(self.key, role, 1, True)
        HOST.message.sender_address = WALLETS[0]
        self.contract.review(self.key, role, 1, False)
        HOST.message.sender_address = WALLETS[1]
        with self.assertRaisesRegex(ValueError, "REUSE_REPORT"):
            self.contract.submit(self.key, role, "1"*64)
        self.contract.submit(self.key, role, "2"*64)
        HOST.message.sender_address = WALLETS[2]
        self.contract.submit(self.key, other, "3"*64)
        HOST.message.sender_address = WALLETS[0]
        with self.assertRaisesRegex(ValueError, "STALE_REPORT"):
            self.contract.review(self.key, role, 1, True)
        self.contract.review(self.key, role, 2, True)
        self.assertEqual(self.state()["state"], "ACTIVE")
        self.contract.review(self.key, other, 1, True)
        self.assertEqual(self.state()["state"], "CLOSED")
