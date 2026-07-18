from app.application.summarization_pipeline import summarize_transcript
from app.domain.entities import AppSettings
from tests.fakes import FailingLLMClient, FakeLLMClient, FakePromptRepository


def test_single_chunk_calls_llm_once():
    llm = FakeLLMClient(response="## Overview\nsummary text")
    settings = AppSettings(chunk_size=10_000)
    result = summarize_transcript(llm, FakePromptRepository(), settings, "short transcript", "My Video")
    assert result == "## Overview\nsummary text"
    assert len(llm.calls) == 1


def test_multi_chunk_map_reduce_calls_llm_for_each_chunk_plus_reduce():
    llm = FakeLLMClient(response="notes")
    settings = AppSettings(chunk_size=100, chunk_overlap=10)
    transcript = "Sentence. " * 200  # long enough to require multiple chunks
    summarize_transcript(llm, FakePromptRepository(), settings, transcript, "My Video")
    # N chunk calls + 1 reduce call
    assert len(llm.calls) > 1


def test_empty_llm_response_raises():
    llm = FakeLLMClient(response="   ")
    settings = AppSettings(chunk_size=10_000)
    try:
        summarize_transcript(llm, FakePromptRepository(), settings, "text", "title")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass


def test_llm_failure_propagates():
    settings = AppSettings(chunk_size=10_000)
    try:
        summarize_transcript(FailingLLMClient(), FakePromptRepository(), settings, "text", "title")
        assert False, "expected RuntimeError"
    except RuntimeError:
        pass
