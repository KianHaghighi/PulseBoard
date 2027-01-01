import re

import anthropic
from flask import current_app
from ..models.models import Article
from ..extensions import db

# Checked in order, so the more specific topics come before broad ones like AI.
_CATEGORY_RULES = [(name, re.compile(rf"\b(?:{pattern})\b", re.IGNORECASE)) for name, pattern in [
    ("Crypto & Web3", r"crypto\w*|bitcoin|ethereum|blockchain|web3|stablecoins?|nfts?|defi|coinbase|binance"),
    ("Funding", r"raises|raised|raising|(?:secures?|raise) \W?\d\S*|funding|fundrais\w*|series [a-h]|pre-seed|seed round|"
                r"valuation|valued at|ipo|venture capital|new fund|(?:first|second|third) fund|"
                r"\d+(?:\.\d+)?\s?(?:m|bn|b|million|billion) (?:raise|round|fund|superfund)"),
    ("Policy", r"regulat\w*|lawsuits?|sues|sued|suing|court|judge|antitrust|congress|senate|senators?|"
               r"white house|pentagon|ftc|doj|sec|fcc|eu commission|ai act|legislation|lawmakers?|"
               r"tariffs?|bans?|banned|trial|supreme court|export controls?"),
    ("Science", r"scientists?|physics|quantum|nasa|spacex|starship|rockets?|satellites?|fusion|biotech\w*|genom\w*|"
                r"clinical|medical|climate"),
    ("AI & ML", r"ai|a\.i\.|artificial intelligence|machine learning|llms?|gpt\S*|chatgpt|openai|anthropic|claude|"
                r"gemini|mistral|deepseek|deepmind|copilot|chatbots?|agentic|neural|robotics|robots?|nvidia"),
    ("Enterprise", r"enterprises?|saas|cloud|salesforce|oracle|sap|servicenow|workday|snowflake|databricks|"
                   r"cybersecurity|hack(?:ers?|ed)|ransomware|data breach|data cent(?:er|re)s?|aws|azure|microsoft|b2b"),
    ("Startups", r"start-?ups?|founders?|unicorns?|accelerators?|y combinator|yc|entrepreneurs?|scale-?ups?"),
]]


def tag_category(article: Article) -> str:
    """Pick a category by keyword, so ingesting articles has no AI cost. The
    title decides if it can; the snippet is only a fallback."""
    for text in (article.title, article.content_snippet):
        for name, pattern in _CATEGORY_RULES:
            if pattern.search(text or ""):
                return name
    return "Other"


def summarize_article(article: Article) -> str:
    if article.ai_summary:
        return article.ai_summary

    client = anthropic.Anthropic(api_key=current_app.config["ANTHROPIC_API_KEY"])
    prompt = (
        f"Summarize this article in 2-3 sentences for a tech professional. "
        f"Focus on the key insight or event.\n\n"
        f"Title: {article.title}\n\n"
        f"{article.content_snippet or ''}"
    )

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )

    summary = message.content[0].text
    article.ai_summary = summary
    db.session.commit()
    return summary
