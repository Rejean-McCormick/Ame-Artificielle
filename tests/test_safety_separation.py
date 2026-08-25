from src import safety


def test_safety_has_no_personality_argument():
    text, info = safety.mediate(text="hello", stimulus="hello")
    assert text == "hello"
    assert info["action"] == "none"
