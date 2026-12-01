"""Offline tests for scout.py. Run: python test_scout.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scout import is_affiliate, recency_score, strip_contacts, video_id_from_url  # noqa: E402

SCOUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scout.py")


def iso(days_ago):
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Helpers(unittest.TestCase):
    def test_same_video_id_from_every_url_shape(self):
        urls = ["https://www.youtube.com/watch?v=iq9nJ3RLzhw", "https://youtu.be/iq9nJ3RLzhw",
                "https://www.youtube.com/shorts/iq9nJ3RLzhw"]
        self.assertEqual({video_id_from_url(u) for u in urls}, {"iq9nJ3RLzhw"})

    def test_email_and_phone_are_stripped(self):
        out = strip_contacts("Business: hello@example.com or call +1 (555) 123-4567 or wa.me/15551234567 today")
        for gone in ("hello@example.com", "555", "wa.me"):
            self.assertNotIn(gone, out)
        self.assertIn("today", out)

    def test_affiliate_link_is_flagged_for_the_profile_domain_only(self):
        doms = ["acme.com"]
        self.assertTrue(is_affiliate("Try it: https://acme.com/?ref=abc", doms, resolve=False))
        self.assertTrue(is_affiliate("Try it: https://www.acme.com/pricing?fpr=jo", doms, resolve=False))
        self.assertFalse(is_affiliate("Try it: https://acme.com", doms, resolve=False))
        self.assertFalse(is_affiliate("Try it: https://rival.com/?ref=abc", doms, resolve=False))
        self.assertFalse(is_affiliate("Try it: https://acme.com/?ref=abc", [], resolve=False))
        self.assertTrue(is_affiliate("x https://www.acme.com/?utm_source=affiliate&ps_partner_key=Zm9v", doms, resolve=False))
        self.assertFalse(is_affiliate("x https://acme.com/?utm_source=youtube", doms, resolve=False))

    def test_product_subdomain_links_are_resolved(self):
        from scout import short_link_re
        found = short_link_re((), ["acme.com"]).findall("a https://get.acme.com/jo b https://www.acme.com/pricing c https://bit.ly/x")
        self.assertEqual(sorted(found), ["https://bit.ly/x", "https://get.acme.com/jo"])

    @unittest.skipUnless(os.environ.get("SCOUT_ONLINE"), "set SCOUT_ONLINE=1 to test live short links")
    def test_affiliate_behind_tolt_link(self):
        self.assertTrue(is_affiliate("Get it: https://tolt.link/socialmagic", ["blotato.com"]))

    @unittest.skipUnless(os.environ.get("SCOUT_ONLINE"), "set SCOUT_ONLINE=1 to test live short links")
    def test_affiliate_behind_product_subdomain(self):
        self.assertTrue(is_affiliate("Try it: https://get.descript.com/kris", ["descript.com"]))

    def test_recency_buckets(self):
        self.assertEqual([recency_score(iso(d)) for d in (5, 45, 75, 120)], [3, 2, 1, 0])


class Pipeline(unittest.TestCase):
    def run_scout(self, *args):
        return subprocess.run([sys.executable, SCOUT, *args], cwd=self.dir, capture_output=True,
                              text=True, encoding="utf-8")

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        out = os.path.join(self.dir, "partner-scout-out")
        os.makedirs(os.path.join(out, "drafts"))
        base = {"channel_url": "https://www.youtube.com/channel/x", "views": 10, "retrieved_at": iso(0),
                "found_by_query": "Acme tutorial", "language": "en", "description": "Acme demo"}
        self.cands = [
            {**base, "video_id": "AAAAAAAAAAA", "url": "https://www.youtube.com/watch?v=AAAAAAAAAAA", "title": "A",
             "channel": "Alpha", "subscribers": 100, "published_at": iso(10), "existing_affiliate": True, "do_not_invite": False},
            {**base, "video_id": "BBBBBBBBBBB", "url": "https://www.youtube.com/watch?v=BBBBBBBBBBB", "title": "B",
             "channel": "Beta", "subscribers": 50, "published_at": iso(40), "existing_affiliate": False, "do_not_invite": False},
        ]
        with open(os.path.join(out, "candidates.json"), "w", encoding="utf-8") as f:
            json.dump(self.cands, f)
        with open(os.path.join(self.dir, "partner-scout.json"), "w", encoding="utf-8") as f:
            json.dump({"product": "Acme", "website": "https://www.acme.com", "best_customers": "agencies",
                       "competitors": ["Rival"], "queries": ["Acme tutorial"]}, f)
        self.out = out

    def write_scores(self, n):
        s = [{"video_id": c["video_id"], "scores": {"product_fit": 3, "reproducible": 2, "audience_fit": 3},
              "reasons": {"product_fit": "x", "reproducible": "y", "audience_fit": "z"}, "note": ""} for c in self.cands[:n]]
        with open(os.path.join(self.out, "scores.json"), "w", encoding="utf-8") as f:
            json.dump(s, f)

    def test_rank_refuses_missing_scores(self):
        self.write_scores(1)
        r = self.run_scout("rank")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("NOT_SCORED", r.stderr)

    def test_rank_picks_the_non_affiliate_and_report_builds(self):
        self.write_scores(2)
        r = self.run_scout("rank")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("INVITE_PICK: BBBBBBBBBBB", r.stdout)
        ranked = json.load(open(os.path.join(self.out, "ranked.json"), encoding="utf-8"))
        self.assertEqual(ranked["rows"][0]["total"], 22)  # 3*3 + 2*2 + 3*2 + recency 3*1
        self.assertEqual(ranked["rows"][1]["total"], 21)  # same, recency 2*1 at 40 days
        r = self.run_scout("report")
        self.assertEqual(r.returncode, 0, r.stderr)
        page = open(os.path.join(self.out, "report.html"), encoding="utf-8").read()
        self.assertNotIn("/*__SCOUT_DATA__*/", page)

    def test_profile_fills_defaults(self):
        r = self.run_scout("profile")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PROFILE_OK", r.stdout)
        self.assertIn("Keep videos that mention: Acme, Rival", r.stdout)
        self.assertIn("Affiliate links checked on: acme.com", r.stdout)

    def test_missing_and_bad_profile_stop_the_run(self):
        os.remove(os.path.join(self.dir, "partner-scout.json"))
        r = self.run_scout("profile")
        self.assertIn("NO_PROFILE", r.stderr)
        self.assertIn("blotato", r.stderr)  # the preset list
        with open(os.path.join(self.dir, "partner-scout.json"), "w", encoding="utf-8") as f:
            json.dump({"product": "Acme"}, f)
        r = self.run_scout("profile")
        self.assertIn("BAD_PROFILE", r.stderr)
        self.assertIn("best_customers", r.stderr)
        self.assertIn("queries", r.stderr)

    def test_preset_is_copied_but_never_overwrites(self):
        r = self.run_scout("profile", "--preset", "blotato")
        self.assertIn("PROFILE_EXISTS", r.stderr)
        r = self.run_scout("profile", "--preset", "blotato", "--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Product: Blotato", r.stdout)

    def test_check_blocks_unsafe_drafts(self):
        with open(os.path.join(self.out, "drafts", "beta.md"), "w", encoding="utf-8") as f:
            f.write("Hi! We pay 30% commission.")
        r = self.run_scout("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("DRAFT, NOT SENT", r.stderr)
        self.assertIn("commission", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
