import unittest
from unittest.mock import patch

from feedparser import FeedParserDict

from app import _start_scheduler, create_app
from app.extensions import db
from app.config import Config
from app.models.models import Article
from app.services.ingestion import ingest_rss
from app.services.summarizer import tag_category


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    AUTH0_DOMAIN = "test.auth0.com"
    AUTH0_CLIENT_ID = "test-client-id"
    AUTH0_CLIENT_SECRET = "test-secret"


class IngestionTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # The same article in every feed; real feedparser types, since ingestion
        # uses both entry.get() and attribute access.
        feed = FeedParserDict(
            feed=FeedParserDict(title="TechCrunch"),
            entries=[FeedParserDict(
                link="https://example.com/article-1",
                title="Startup raises $10M",
                summary="A startup raised money.",
                published_parsed=(2024, 1, 15, 12, 0, 0, 0, 0, 0),
            )],
        )
        patcher = patch("app.services.ingestion.feedparser.parse", return_value=feed)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_ingest_rss_adds_articles(self):
        self.assertEqual(ingest_rss(), 1)
        self.assertEqual(Article.query.one().title, "Startup raises $10M")

    def test_ingest_rss_deduplicates(self):
        ingest_rss()
        self.assertEqual(ingest_rss(), 0)

    def test_ingest_rss_tags_without_calling_ai(self):
        with patch("app.services.summarizer.anthropic.Anthropic") as client:
            ingest_rss()
        client.assert_not_called()
        self.assertEqual(Article.query.one().category, "Funding")

    def test_ingest_rss_tags_previously_untagged_articles(self):
        ingest_rss()
        Article.query.one().category = None
        db.session.commit()
        ingest_rss()
        self.assertEqual(Article.query.one().category, "Funding")

    def test_tag_category(self):
        for title, snippet, expected in (
            ("OpenAI ships a new model", "", "AI & ML"),
            ("AI startup raises $35m Series B", "", "Funding"),
            ("Alumni raise $6m for payments startup", "", "Funding"),
            ("Elon Musk loses lawsuit against OpenAI", "", "Policy"),
            ("Get in front of buyers before space runs out", "", "Other"),
            ("He said it again", "", "Other"),  # "ai" inside a word is not AI
            ("A quiet launch", "The bitcoin exchange said", "Crypto & Web3"),
            (None, None, "Other"),
        ):
            with self.subTest(title=title):
                self.assertEqual(tag_category(Article(title=title, content_snippet=snippet)), expected)

    def test_scheduler_ingests_at_boot(self):
        with patch("apscheduler.schedulers.background.BackgroundScheduler") as scheduler:
            _start_scheduler(self.app)
        jobs = {c.kwargs["id"]: c.kwargs for c in scheduler.return_value.add_job.call_args_list}
        self.assertIsNotNone(jobs["ingest"].get("next_run_time"))


if __name__ == "__main__":
    unittest.main()
