"""Unit tests for the BalletAnalyzer class."""

import os
import sys

import pytest

# Make sure the project root is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ballet_analyzer import BalletAnalyzer

TEST_IMAGE = os.path.expanduser(
    "~/Documents/WorkSpace/scripts/ballet_estimate/ballet.png"
)
TEST_VIDEO = os.path.expanduser(
    "~/Documents/WorkSpace/scripts/ballet_estimate/10s.mp4"
)


@pytest.fixture(scope="module")
def analyzer():
    return BalletAnalyzer()


def test_analyzer_creates():
    a = BalletAnalyzer()
    assert a is not None


def test_analyze_image_returns_dict(analyzer):
    result = analyzer.analyze_image(TEST_IMAGE)
    assert isinstance(result, dict)
    assert "detected" in result


def test_analyze_image_has_required_keys(analyzer):
    result = analyzer.analyze_image(TEST_IMAGE)
    for key in ("detected", "feedback", "suggestions", "score"):
        assert key in result, f"Missing key: {key}"


def test_analyze_image_score_in_range(analyzer):
    result = analyzer.analyze_image(TEST_IMAGE)
    score = result.get("score", -1)
    assert 0 <= score <= 100


def test_analyze_image_missing_file(analyzer):
    result = analyzer.analyze_image("/tmp/does_not_exist.png")
    assert result["detected"] is False
    assert result["score"] == 0


def test_analyze_video_returns_dict(analyzer):
    result = analyzer.analyze_video(TEST_VIDEO)
    assert isinstance(result, dict)
    assert "detected" in result


def test_analyze_video_has_required_keys(analyzer):
    result = analyzer.analyze_video(TEST_VIDEO)
    for key in ("detected", "feedback", "suggestions", "score", "consistency", "frame_count", "frames_analyzed"):
        assert key in result, f"Missing key: {key}"


def test_angle_3pts():
    # Straight line should give 180°
    angle = BalletAnalyzer._angle_3pts((0, 0), (1, 0), (2, 0))
    assert abs(angle - 180.0) < 0.01

    # Right angle
    angle90 = BalletAnalyzer._angle_3pts((0, 0), (0, 1), (1, 1))
    assert abs(angle90 - 90.0) < 0.1
