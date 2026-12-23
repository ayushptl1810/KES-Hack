from src.services.voice_analyzer import analyze_transcript


def test_keywords_match_whole_words_only():
    assert analyze_transcript("this is the first time I went shopping by taxi")["risk_score"] == 0


def test_scam_phrases_still_match():
    assert analyze_transcript("share your OTP immediately")["risk_score"] == 65
