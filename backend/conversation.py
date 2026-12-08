"""Deterministic handling for greetings and common conversational phrases."""
from __future__ import annotations

import re


_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^(hi|hello|hey|hiya|heya)( there)?[.!\s]*$", re.I),
     "Hello! 😊 How can I help you today? You can ask me questions about your uploaded documents."),
    (re.compile(r"^(good morning|good afternoon|good evening)[.!\s]*$", re.I),
     "Good day! 😊 What would you like to learn or find in your documents?"),
    (re.compile(r"^(how are you|how are you doing|how is it going)[?!.\s]*$", re.I),
     "I'm doing well, thank you for asking! 😊 I'm ready to help you explore your study materials."),
    (re.compile(r"^(thanks|thank you|thanks a lot|many thanks)[!.\s]*$", re.I),
     "You're very welcome! 😊 Feel free to ask another question whenever you're ready."),
    (re.compile(r"^(bye|goodbye|see you|see you later)[!.\s]*$", re.I),
     "Goodbye! 😊 Good luck with your studies. I'll be here when you need help again."),
    (re.compile(r"^(who are you|what can you do|what do you do)[?!.\s]*$", re.I),
     "I'm ASTU Study Companion. I can chat with you, search the documents you upload, explain relevant passages, and show the sources used in my answers."),
)


def small_talk_reply(message: str) -> str | None:
    """Return a friendly reply for standalone small-talk messages, else None."""
    normalized = re.sub(r"\s+", " ", (message or "").strip())
    if not normalized:
        return None
    for pattern, reply in _RULES:
        if pattern.fullmatch(normalized):
            return reply
    return None
