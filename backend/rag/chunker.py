import re

DEFAULT_CHUNK_SIZE = 1100
DEFAULT_OVERLAP = 220


def clean_text(text: str) -> str:
    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"\n+", "\n", text)
    return text.strip()


def _chunk_words(words, chunk_size, overlap):
    if not words:
        return []

    chunks = []
    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])

        if chunk:
            chunks.append(chunk)

        if end >= len(words):
            break

        start = end - overlap if overlap > 0 else end

    return chunks


def _looks_like_heading(line: str) -> bool:
    if not line or len(line.strip()) > 120:
        return False
    candidate = line.strip()
    if len(candidate.split()) > 12:
        return False
    if candidate.endswith((":", ".", "?", "!")):
        return True
    if re.fullmatch(r"[A-Z0-9][A-Za-z0-9 /&()\-:.,]+", candidate):
        return True
    return False


def _split_paragraphs(text: str):
    cleaned = clean_text(text)
    if not cleaned:
        return []

    lines = [line.strip() for line in cleaned.splitlines() if line and line.strip()]
    blocks = []
    current = []

    for line in lines:
        if _looks_like_heading(line):
            if current:
                block = " ".join(current).strip()
                if block:
                    blocks.append(block)
                current = []
            current.append(line)
            continue

        if current and (len(current) >= 2 or len(line.split()) > 16):
            current.append(line)
        elif current:
            current.append(line)
        else:
            current.append(line)

    if current:
        block = " ".join(current).strip()
        if block:
            blocks.append(block)

    if blocks:
        return blocks

    paragraphs = [
        part.strip()
        for part in re.split(r"\n\s*\n+", cleaned)
        if part and part.strip()
    ]

    if not paragraphs:
        paragraphs = [
            part.strip()
            for part in re.split(r"(?<=[.!?])\s+|\n+", cleaned)
            if part and part.strip()
        ]

    return paragraphs


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_OVERLAP,
) -> list[str]:
    text = clean_text(text)

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0.")

    if overlap < 0:
        raise ValueError("overlap cannot be negative.")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size.")

    paragraphs = _split_paragraphs(text)
    if not paragraphs:
        return []

    chunks = []
    current = []
    current_word_count = 0

    for paragraph in paragraphs:
        paragraph_words = paragraph.split()

        if len(paragraph_words) > chunk_size:
            if current:
                chunks.append(" ".join(current))
                current = []
                current_word_count = 0

            chunks.extend(
                _chunk_words(paragraph_words, chunk_size, overlap)
            )
            continue

        if current_word_count + len(paragraph_words) <= chunk_size:
            current.extend(paragraph_words)
            current_word_count += len(paragraph_words)
            continue

        if current:
            chunks.append(" ".join(current))
            overlap_words = (
                current[-min(overlap, len(current)):] if overlap > 0 else []
            )
            current = overlap_words + paragraph_words
            current_word_count = len(current)
        else:
            current = paragraph_words
            current_word_count = len(paragraph_words)

    if current:
        chunks.append(" ".join(current))

    return [chunk for chunk in chunks if chunk.strip()]
