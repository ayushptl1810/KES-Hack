"""
Tests for the Fusion Engine
"""

from src.services.fusion_engine import fuse_scores


def test_high_risk():
    result = fuse_scores(rule_based_score=90, model_score=95)
    assert result["fused_score"] >= 80
    assert result["verdict"] == "Critical Risk"
    assert result["key_factors"]


def test_safe():
    result = fuse_scores(rule_based_score=5, model_score=3)
    assert result["fused_score"] < 40
    assert result["verdict"] == "Low Risk"


def test_history_boost_is_capped_at_100():
    result = fuse_scores(rule_based_score=100, model_score=100, user_history_boost=50)
    assert result["fused_score"] == 100
    assert result["component_scores"]["history_boost"] == 50
