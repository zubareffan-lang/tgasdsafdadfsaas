"""
tests/test_ai_content.py — Unit tests for AI content generation
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_generate_comment_returns_string():
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Отличный пост!"))]

    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from app.services.ai_content import generate_comment
        result = await generate_comment(
            post_text="Новость о рынке",
            channel_title="Финансы",
            persona="friendly",
        )
        assert isinstance(result, str)
        assert len(result) > 0


@pytest.mark.asyncio
async def test_generate_comment_truncates_at_max_length():
    long_text = "А" * 500
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content=long_text))]

    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from app.services.ai_content import generate_comment
        result = await generate_comment(
            post_text="test", channel_title="test",
            persona="expert", max_length=280,
        )
        assert len(result) <= 280


@pytest.mark.asyncio
async def test_generate_comment_handles_api_error():
    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(side_effect=Exception("API error"))

        from app.services.ai_content import generate_comment
        result = await generate_comment("test", "test")
        assert result == ""  # Returns empty string on failure


@pytest.mark.asyncio
async def test_score_channel_within_bounds():
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="78"))]

    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from app.services.ai_content import score_channel
        score = await score_channel(
            title="Test Channel",
            description="A great channel",
            member_count=10000,
            avg_views=5000,
            post_frequency=2.0,
        )
        assert 0.0 <= score <= 100.0


@pytest.mark.asyncio
async def test_score_channel_fallback_on_error():
    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(side_effect=Exception("API down"))

        from app.services.ai_content import score_channel
        # Should not raise, return heuristic score
        score = await score_channel("Test", "desc", 10000, 2000, 1.5)
        assert isinstance(score, float)
        assert 0.0 <= score <= 100.0


@pytest.mark.asyncio
async def test_all_personas_produce_different_prompts():
    """Each persona should generate a distinct system prompt."""
    from app.services.ai_content import PERSONA_PROMPTS
    prompts = list(PERSONA_PROMPTS.values())
    assert len(set(prompts)) == len(prompts), "All persona prompts should be unique"


@pytest.mark.asyncio
async def test_generate_bio_truncates():
    long_bio = "X" * 200
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content=long_bio))]

    with patch("app.services.ai_content._client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

        from app.services.ai_content import generate_profile_bio
        result = await generate_profile_bio("old bio", "Ivan", "friendly")
        assert len(result) <= 70
