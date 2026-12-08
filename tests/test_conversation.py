from backend.conversation import small_talk_reply


def test_hi_is_polite_greeting():
    assert "Hello!" in small_talk_reply("hi")


def test_good_morning_is_handled():
    assert "Good day" in small_talk_reply("Good morning!")


def test_thanks_is_handled():
    assert "welcome" in small_talk_reply("Thank you")


def test_document_question_goes_to_rag():
    assert small_talk_reply("Explain supervised learning") is None


def test_greeting_inside_real_question_is_not_swallowed():
    assert small_talk_reply("Hello, explain chapter 2") is None
