import unittest

from flask import Flask

from app.services.edgar import _extract, _flow_entries, sec_headers


def annual(year, val):
    return {"start": f"{year}-01-01", "end": f"{year}-12-31", "val": val, "form": "10-K"}


def facts(**concepts):
    return {name: {"units": {"USD": entries}} for name, entries in concepts.items()}


def values(gaap):
    return [e["val"] for e in _flow_entries(_extract(gaap, ["First", "Second"]), "10-K")]


class ExtractTestCase(unittest.TestCase):
    def test_prefers_concept_with_newest_data(self):
        gaap = facts(
            First=[annual(2023, 1), annual(2024, 2)],
            Second=[annual(2024, 20), annual(2025, 30)],
        )
        self.assertEqual(values(gaap), [30, 20, 1])

    def test_listed_order_breaks_ties(self):
        gaap = facts(First=[annual(2025, 1)], Second=[annual(2025, 10)])
        self.assertEqual(values(gaap), [1])

    def test_no_data(self):
        self.assertEqual(_extract({}, ["First", "Second"]), [])


class HeadersTestCase(unittest.TestCase):
    def test_contact_comes_from_config(self):
        app = Flask(__name__)
        with app.app_context():
            self.assertEqual(sec_headers()["User-Agent"], "PulseBoard/1.0")
            app.config["SEC_CONTACT_EMAIL"] = "contact@example.test"
            self.assertEqual(sec_headers()["User-Agent"], "PulseBoard contact@example.test")


if __name__ == "__main__":
    unittest.main()
