import re

from rag.chunker import chunk_text, DEFAULT_CHUNK_SIZE, DEFAULT_OVERLAP
from rag.embedding import EmbeddingModel
from rag.vector_store import VectorStore


class PaperIndexer:
    """
    Coordinates:

        PDF text
            ↓
        Chunking
            ↓
        Embeddings
            ↓
        FAISS
    """

    def __init__(self):

        self.embedding_model = EmbeddingModel()

        self.vector_store = VectorStore()

    # ========================================================
    # INDEX SINGLE PAPER
    # ========================================================

    def index_paper(
        self,
        paper_id,
        title,
        text
    ):
        """
        Index a research paper.

        Returns:
            Number of indexed chunks.
        """

        if not paper_id:

            raise ValueError(
                "paper_id is required."
            )

        if not text or not text.strip():

            return 0

        # ----------------------------------------------------
        # Remove existing vectors for this paper
        # ----------------------------------------------------
        #
        # This prevents duplicate chunks when a paper is
        # re-indexed.
        #

        self.vector_store.delete_paper(
            paper_id
        )

        # ----------------------------------------------------
        # Chunk paper
        # ----------------------------------------------------

        chunks = chunk_text(
            text,
            chunk_size=DEFAULT_CHUNK_SIZE,
            overlap=DEFAULT_OVERLAP
        )

        if not chunks:

            return 0

        # ----------------------------------------------------
        # Generate embeddings
        # ----------------------------------------------------

        embeddings = (
            self.embedding_model.encode(
                chunks
            )
        )

        if embeddings is None:

            return 0

        if len(embeddings) == 0:

            return 0

        # ----------------------------------------------------
        # Create metadata
        # ----------------------------------------------------

        metadata = []

        for chunk_id, chunk in enumerate(
            chunks
        ):

            metadata.append(

                {

                    "paper_id": str(
                        paper_id
                    ),

                    "title": (
                        title
                        or "Untitled Paper"
                    ),

                    "chunk_id": chunk_id,

                    "text": chunk

                }

            )

        # ----------------------------------------------------
        # Store
        # ----------------------------------------------------

        indexed_count = (
            self.vector_store.add(
                embeddings,
                metadata
            )
        )

        return indexed_count

    # ========================================================
    # REMOVE PAPER
    # ========================================================

    def remove_paper(
        self,
        paper_id
    ):
        """
        Remove all indexed chunks belonging to a paper.
        """

        return self.vector_store.delete_paper(
            paper_id
        )

    # ========================================================
    # SEARCH QUERY IMPROVEMENT
    # ========================================================

    def _expand_query(self, query):
        """Build an acronym-aware query family for stronger paper-grounded retrieval."""
        if not query or not query.strip():
            return []

        raw = query.strip()
        variants = []
        seen = set()

        def add_variant(value):
            value = " ".join(str(value).split())
            if not value:
                return
            lowered = value.lower()
            if lowered not in seen:
                seen.add(lowered)
                variants.append(value)

        add_variant(raw)
        add_variant(raw.lower())

        lowered = raw.lower()
        if any(token in lowered for token in ["full form", "stands for", "abbreviation", "acronym", "meaning", "what is"]):
            acronyms = re.findall(r"\b[A-Z]{2,}\b", raw)
            for acronym in acronyms:
                add_variant(f"{acronym} stands for")
                add_variant(f"{acronym} abbreviation")
                add_variant(f"{acronym} full form")
                add_variant(f"{acronym} meaning")

        tokens = re.findall(r"[A-Za-z0-9]+", raw.lower())
        if len(tokens) > 1:
            add_variant(" ".join(tokens[: min(6, len(tokens))]))
            add_variant(" ".join(tokens[: min(12, len(tokens))]))

        if any(ch.isupper() for ch in raw):
            add_variant(raw.title())
            add_variant(" ".join(re.findall(r"[A-Za-z0-9]+", raw)))

        return variants

    def _lexical_score(self, text, title, query):
        combined = f"{title or ''} {text or ''}".lower()
        query_tokens = re.findall(r"[A-Za-z0-9]+", query.lower())
        if not query_tokens:
            return 0.0

        unique_tokens = set(query_tokens)
        token_hits = sum(1 for token in unique_tokens if token and token in combined)
        phrase_hits = 0
        query_phrase = " ".join(query_tokens)
        if query_phrase and query_phrase in combined:
            phrase_hits += 1

        for token in query_tokens:
            if token and len(token) > 2 and token in combined:
                phrase_hits += 0.2

        return float(token_hits * 0.05 + phrase_hits * 0.08)

    def _rerank_results(self, results, query):
        """Boost exact and keyword-heavy matches so grounded research answers stay relevant."""
        if not results:
            return []

        query_lower = query.lower().strip()
        query_tokens = re.findall(r"[A-Za-z0-9]+", query_lower)
        query_phrase = " ".join(query_tokens)

        reranked = []

        for item in results:
            text = str(item.get("text", "") or "")
            title = str(item.get("title", "") or "")
            combined = f"{title} {text}".lower()

            semantic_score = float(item.get("score", 0.0))
            lexical_score = self._lexical_score(text, title, query)
            title_boost = 0.06 if title and query_lower and query_lower in title.lower() else 0.0
            exact_phrase_boost = 0.10 if query_phrase and query_phrase in combined else 0.0
            exact_word_boost = 0.04 if query_lower and query_lower in combined else 0.0

            item["_ranking_boost"] = semantic_score + lexical_score + title_boost + exact_phrase_boost + exact_word_boost
            reranked.append(item)

        reranked.sort(key=lambda item: item.get("_ranking_boost", 0.0), reverse=True)
        for item in reranked:
            item.pop("_ranking_boost", None)

        return reranked

    # ========================================================
    # SEARCH
    # ========================================================

    def search(
        self,
        query,
        top_k=5,
        paper_id=None,
        min_score=None
    ):
        """
        Perform high-quality hybrid retrieval: semantic search + lexical boosting.
        """

        if not query or not query.strip():

            raise ValueError(
                "Search query cannot be empty."
            )

        variants = self._expand_query(query)
        base_query = query.strip()
        final_variants = []
        seen = set()

        for variant in [base_query, *variants]:
            cleaned = " ".join(str(variant).split())
            if cleaned and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                final_variants.append(cleaned)

        deduplicated = []
        seen_keys = set()

        for variant in final_variants:
            query_embedding = self.embedding_model.encode_query(variant)
            variant_results = self.vector_store.search(
                query_embedding,
                top_k=max(top_k * 2, top_k),
                paper_id=paper_id,
                min_score=min_score
            )

            for item in variant_results:
                key = (
                    str(item.get("paper_id", "")),
                    str(item.get("chunk_id", "")),
                    str(item.get("text", ""))
                )
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                deduplicated.append(item)

        if not deduplicated:
            query_embedding = self.embedding_model.encode_query(base_query)
            deduplicated = self.vector_store.search(
                query_embedding,
                top_k=max(top_k * 3, top_k),
                paper_id=paper_id,
                min_score=min_score
            )

        reranked = self._rerank_results(deduplicated, base_query)
        if len(reranked) > top_k:
            return reranked[:top_k]
        return reranked

    # ========================================================
    # REBUILD
    # ========================================================

    def rebuild(
        self,
        papers
    ):
        """
        Completely rebuild the vector index.

        papers should contain dictionaries with:

            id
            title
            text
        """

        if papers is None:

            papers = []

        all_chunks = []

        all_metadata = []

        # ----------------------------------------------------
        # Prepare chunks
        # ----------------------------------------------------

        for paper in papers:

            paper_id = paper.get(
                "id"
            )

            title = paper.get(
                "title",
                "Untitled Paper"
            )

            text = paper.get(
                "text",
                ""
            )

            if not paper_id:

                continue

            if not text or not text.strip():

                continue

            chunks = chunk_text(

                text,

                chunk_size=DEFAULT_CHUNK_SIZE,

                overlap=DEFAULT_OVERLAP

            )

            if not chunks:

                continue

            # ------------------------------------------------
            # Metadata
            # ------------------------------------------------

            for chunk_id, chunk in enumerate(
                chunks
            ):

                all_chunks.append(
                    chunk
                )

                all_metadata.append(

                    {

                        "paper_id": str(
                            paper_id
                        ),

                        "title": (
                            title
                            or "Untitled Paper"
                        ),

                        "chunk_id": chunk_id,

                        "text": chunk

                    }

                )

        # ----------------------------------------------------
        # No chunks
        # ----------------------------------------------------

        if not all_chunks:

            self.vector_store.clear()

            return {

                "papers": 0,

                "chunks": 0

            }

        # ----------------------------------------------------
        # Generate embeddings
        # ----------------------------------------------------

        embeddings = (
            self.embedding_model.encode(
                all_chunks
            )
        )

        # ----------------------------------------------------
        # Replace entire index
        # ----------------------------------------------------

        chunk_count = (
            self.vector_store.rebuild(

                embeddings,

                all_metadata

            )
        )

        indexed_paper_ids = (
            self.vector_store
            .get_indexed_paper_ids()
        )

        return {

            "papers": len(
                indexed_paper_ids
            ),

            "chunks": chunk_count

        }

    # ========================================================
    # STATUS
    # ========================================================

    def get_status(self):

        return (
            self.vector_store.get_stats()
        )

    # ========================================================
    # HEALTH
    # ========================================================

    def is_healthy(self):

        return (
            self.vector_store.is_healthy()
        )
