"""Tests for the alert rules. Run with:  python3 -m unittest -v
No internet is needed: the website check and the webhook are replaced by fakes."""
import unittest
import site_monitor as m


class AlertRules(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(m.DEFAULTS, sites=["https://site.test"], webhook_url="https://hook.test")
        self.sent = []
        self.site_ok = False
        m.send = lambda cfg, event, site, detail: self.sent.append(event) or True
        m.check = lambda url, timeout: (self.site_ok, "HTTP 200" if self.site_ok else "HTTP 503")
        self.state = {}

    def rounds(self, n):
        for _ in range(n):
            m.run_once(self.cfg, self.state)

    def test_no_alert_after_one_failure(self):
        self.rounds(1)
        self.assertEqual(self.sent, [])

    def test_down_sent_once_after_two_failures(self):
        self.rounds(5)
        self.assertEqual(self.sent, ["DOWN"])

    def test_one_up_message_on_recovery(self):
        self.rounds(2)
        self.site_ok = True
        self.rounds(3)
        self.assertEqual(self.sent, ["DOWN", "UP"])

    def test_single_failure_then_recovery_sends_nothing(self):
        self.rounds(1)
        self.site_ok = True
        self.rounds(1)
        self.assertEqual(self.sent, [])


if __name__ == "__main__":
    unittest.main()
