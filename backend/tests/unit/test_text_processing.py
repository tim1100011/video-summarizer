from app.application.text_processing import chunk_text, slugify, strip_thinking


class TestSlugify:
    def test_basic(self):
        assert slugify("Hello, World! This is a Test") == "hello-world-this-is-a-test"

    def test_empty_falls_back(self):
        assert slugify("!!!") == "summary"

    def test_truncates_to_max_length(self):
        long_title = "word " * 50
        assert len(slugify(long_title, max_length=20)) <= 20


class TestChunkText:
    def test_short_text_returns_single_chunk(self):
        assert chunk_text("short text", chunk_size=100, overlap=10) == ["short text"]

    def test_splits_long_text_into_multiple_chunks(self):
        text = ("Sentence one. " * 500).strip()
        chunks = chunk_text(text, chunk_size=1000, overlap=50)
        assert len(chunks) > 1
        # Reassembling (ignoring overlap) should not lose content from the start/end.
        assert text.startswith(chunks[0][:20])
        assert chunks[-1].endswith(text[-20:])

    def test_chunks_overlap_or_break_at_sentence_boundary(self):
        text = "A. " * 2000
        chunks = chunk_text(text, chunk_size=500, overlap=20)
        assert all(len(c) > 0 for c in chunks)


class TestStripThinking:
    def test_removes_closed_think_block(self):
        assert strip_thinking("<think>reasoning here</think>answer") == "answer"

    def test_removes_unclosed_think_block(self):
        assert strip_thinking("preface <think>unfinished reasoning") == "preface"

    def test_passthrough_when_no_think_tags(self):
        assert strip_thinking("plain answer") == "plain answer"
