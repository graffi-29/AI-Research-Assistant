from pathlib import Path
import json

import faiss
import numpy as np

from rag.embedding import EMBEDDING_DIMENSION

# ============================================================
# PATHS
# ============================================================

BASE_DIR = (
    Path(__file__)
    .resolve()
    .parent
    .parent
    .parent
)

VECTOR_DIR = (
    BASE_DIR /
    "data" /
    "vector_store"
)

INDEX_PATH = (
    VECTOR_DIR /
    "index.faiss"
)

METADATA_PATH = (
    VECTOR_DIR /
    "metadata.json"
)

VECTOR_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ============================================================
# VECTOR STORE
# ============================================================


class VectorStore:

    def __init__(
        self,
        dimension=EMBEDDING_DIMENSION
    ):
        self.dimension = dimension

        self.index = None

        self.metadata = []

        self._load()

    # ========================================================
    # LOAD
    # ========================================================

    def _load(self):

        # ----------------------------------------------------
        # Create empty FAISS index first
        # ----------------------------------------------------

        self.index = faiss.IndexFlatIP(
            self.dimension
        )

        self.metadata = []

        # ----------------------------------------------------
        # Load FAISS index
        # ----------------------------------------------------

        if INDEX_PATH.exists():

            try:

                loaded_index = faiss.read_index(
                    str(INDEX_PATH)
                )

                if (
                    loaded_index.d
                    == self.dimension
                ):

                    self.index = loaded_index

                else:

                    print(
                        "Warning: FAISS dimension "
                        "mismatch. Creating a "
                        "fresh index."
                    )
                    self.index = faiss.IndexFlatIP(
                        self.dimension
                    )
                    self.metadata = []
                    self.save()

            except Exception as error:

                print(
                    "Warning: Could not load "
                    f"FAISS index: {error}"
                )

        # ----------------------------------------------------
        # Load metadata
        # ----------------------------------------------------

        if METADATA_PATH.exists():

            try:

                with open(
                    METADATA_PATH,
                    "r",
                    encoding="utf-8"
                ) as file:

                    data = json.load(file)

                if isinstance(
                    data,
                    list
                ):

                    self.metadata = data

            except Exception as error:

                print(
                    "Warning: Could not load "
                    f"metadata: {error}"
                )

                self.metadata = []

        # ----------------------------------------------------
        # Validate index / metadata synchronization
        # ----------------------------------------------------

        if (
            self.index.ntotal
            != len(self.metadata)
        ):

            print(
                "Warning: FAISS index and "
                "metadata are out of sync."
            )

            print(
                f"FAISS vectors: "
                f"{self.index.ntotal}"
            )

            print(
                f"Metadata records: "
                f"{len(self.metadata)}"
            )

            common_count = min(
                self.index.ntotal,
                len(self.metadata)
            )

            if common_count == 0:

                self._create_empty_index()

    # ========================================================
    # CREATE EMPTY INDEX
    # ========================================================

    def _create_empty_index(self):

        self.index = faiss.IndexFlatIP(
            self.dimension
        )

        self.metadata = []

    # ========================================================
    # ADD EMBEDDINGS
    # ========================================================

    def add(
        self,
        embeddings,
        metadata
    ):

        if embeddings is None:
            return 0

        if len(embeddings) == 0:
            return 0

        if len(embeddings) != len(metadata):

            raise ValueError(
                "Number of embeddings must "
                "match metadata records."
            )

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32
        )

        if embeddings.ndim != 2:

            raise ValueError(
                "Embeddings must be 2D."
            )

        if (
            embeddings.shape[1]
            != self.dimension
        ):

            raise ValueError(
                "Embedding dimension mismatch. "
                f"Expected {self.dimension}, "
                f"received "
                f"{embeddings.shape[1]}."
            )

        # ----------------------------------------------------
        # Normalize vectors.
        #
        # Inner product on normalized vectors
        # is equivalent to cosine similarity.
        # ----------------------------------------------------

        faiss.normalize_L2(
            embeddings
        )

        self.index.add(
            embeddings
        )

        self.metadata.extend(
            metadata
        )

        self.save()

        return len(embeddings)

    # ========================================================
    # GET PAPER CHUNK COUNT
    # ========================================================

    def get_paper_chunk_count(
        self,
        paper_id
    ):
        """
        Return the number of indexed chunks
        belonging to a specific research paper.
        """

        if not paper_id:
            return 0

        target_id = str(
            paper_id
        )

        count = 0

        for item in self.metadata:

            current_id = item.get(
                "paper_id"
            )

            if current_id is None:
                continue

            if str(
                current_id
            ) == target_id:

                count += 1

        return count

    # ========================================================
    # DELETE PAPER
    # ========================================================

    def delete_paper(
        self,
        paper_id
    ):

        if not paper_id:
            return 0

        if self.index.ntotal == 0:
            return 0

        keep_indices = []

        removed_count = 0

        # ----------------------------------------------------
        # Determine which metadata/vectors should remain
        # ----------------------------------------------------

        for index, item in enumerate(
            self.metadata
        ):

            current_id = item.get(
                "paper_id"
            )

            if (
                current_id is not None
                and str(current_id)
                == str(paper_id)
            ):

                removed_count += 1

            else:

                keep_indices.append(
                    index
                )

        if removed_count == 0:
            return 0

        # ----------------------------------------------------
        # Reconstruct all vectors
        # ----------------------------------------------------

        all_vectors = (
            self.index.reconstruct_n(
                0,
                self.index.ntotal
            )
        )

        # ----------------------------------------------------
        # Keep vectors that don't belong
        # to the deleted paper
        # ----------------------------------------------------

        if keep_indices:

            remaining_vectors = (
                all_vectors[
                    keep_indices
                ]
            )

        else:

            remaining_vectors = None

        old_metadata = list(
            self.metadata
        )

        # ----------------------------------------------------
        # Rebuild index
        # ----------------------------------------------------

        self._create_empty_index()

        if remaining_vectors is not None:

            remaining_vectors = np.asarray(
                remaining_vectors,
                dtype=np.float32
            )

            faiss.normalize_L2(
                remaining_vectors
            )

            self.index.add(
                remaining_vectors
            )

        # ----------------------------------------------------
        # Rebuild metadata
        # ----------------------------------------------------

        self.metadata = [
            old_metadata[index]
            for index in keep_indices
        ]

        self.save()

        return removed_count

    # ========================================================
    # CLEAR EVERYTHING
    # ========================================================

    def clear(self):

        self._create_empty_index()

        self.save()

    # ========================================================
    # SAVE
    # ========================================================

    def save(self):

        VECTOR_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        # ----------------------------------------------------
        # Save FAISS index
        # ----------------------------------------------------

        faiss.write_index(
            self.index,
            str(INDEX_PATH)
        )

        # ----------------------------------------------------
        # Save metadata atomically
        # ----------------------------------------------------

        temporary_path = (
            METADATA_PATH.with_suffix(
                ".tmp"
            )
        )

        with open(
            temporary_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.metadata,
                file,
                ensure_ascii=False,
                indent=2
            )

        temporary_path.replace(
            METADATA_PATH
        )

    # ========================================================
    # SEARCH
    # ========================================================

    def search(
        self,
        query_embedding,
        top_k=5,
        paper_id=None,
        min_score=None
    ):

        # ----------------------------------------------------
        # Empty index
        # ----------------------------------------------------

        if self.index.ntotal == 0:
            return []

        if not self.metadata:
            return []

        # ----------------------------------------------------
        # Normalize top_k
        # ----------------------------------------------------

        try:

            top_k = int(
                top_k
            )

        except Exception:

            top_k = 5

        top_k = max(
            1,
            min(
                top_k,
                100
            )
        )

        # ----------------------------------------------------
        # Convert query to numpy
        # ----------------------------------------------------

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32
        )

        # ----------------------------------------------------
        # Convert 1D query to 2D
        # ----------------------------------------------------

        if query_embedding.ndim == 1:

            query_embedding = (
                query_embedding.reshape(
                    1,
                    -1
                )
            )

        if query_embedding.ndim != 2:

            raise ValueError(
                "Query embedding must be "
                "1D or 2D."
            )

        # ----------------------------------------------------
        # Validate embedding dimension
        # ----------------------------------------------------

        if (
            query_embedding.shape[1]
            != self.dimension
        ):

            raise ValueError(
                "Query embedding dimension "
                "mismatch."
            )

        # ----------------------------------------------------
        # Normalize query
        # ----------------------------------------------------

        faiss.normalize_L2(
            query_embedding
        )

        # ----------------------------------------------------
        # Determine search size
        #
        # If a specific paper is selected, search the
        # complete index first and then filter by paper.
        #
        # This prevents the selected paper's chunks from
        # being excluded simply because chunks from another
        # paper scored higher globally.
        # ----------------------------------------------------

        if paper_id is not None:

            search_k = (
                self.index.ntotal
            )

        else:

            search_k = min(
                max(
                    top_k * 4,
                    top_k
                ),
                self.index.ntotal
            )

        # ----------------------------------------------------
        # FAISS search
        # ----------------------------------------------------

        scores, indices = (
            self.index.search(
                query_embedding,
                search_k
            )
        )

        candidates = []

        # ----------------------------------------------------
        # Process results
        # ----------------------------------------------------

        for score, index in zip(
            scores[0],
            indices[0]
        ):

            if index < 0:
                continue

            if (
                index >=
                len(self.metadata)
            ):
                continue

            item = self.metadata[
                index
            ]

            # ------------------------------------------------
            # Paper filter
            # ------------------------------------------------

            if paper_id is not None:

                item_paper_id = (
                    item.get(
                        "paper_id"
                    )
                )

                if (
                    item_paper_id is None
                    or str(item_paper_id)
                    != str(paper_id)
                ):

                    continue

            score = float(
                score
            )

            candidates.append({
                **item,
                "score": score
            })

        # ----------------------------------------------------
        # Sort by similarity
        # ----------------------------------------------------

        candidates.sort(
            key=lambda item:
                item.get(
                    "score",
                    0.0
                ),
            reverse=True
        )

        # ----------------------------------------------------
        # Apply minimum similarity score
        # ----------------------------------------------------

        results = []

        for item in candidates:

            if (
                min_score is not None
                and item["score"]
                < float(min_score)
            ):

                continue

            results.append(
                item
            )

            if len(results) >= top_k:
                break

        return results

    # ========================================================
    # TOTAL CHUNKS
    # ========================================================

    def get_total_chunks(
        self
    ):

        return int(
            self.index.ntotal
        )

    # ========================================================
    # INDEXED PAPER IDS
    # ========================================================

    def get_indexed_paper_ids(
        self
    ):

        paper_ids = set()

        for item in self.metadata:

            paper_id = item.get(
                "paper_id"
            )

            if paper_id:

                paper_ids.add(
                    str(paper_id)
                )

        return paper_ids

    # ========================================================
    # HEALTH CHECK
    # ========================================================

    def is_healthy(
        self
    ):

        if self.index is None:
            return False

        return (
            self.index.ntotal
            == len(self.metadata)
        )

    # ========================================================
    # STATUS
    # ========================================================

    def get_status(
        self
    ):

        return {
            "healthy":
                self.is_healthy(),

            "vectors":
                int(
                    self.index.ntotal
                ),

            "metadata":
                len(
                    self.metadata
                ),

            "dimension":
                self.dimension,

            "indexed_papers":
                len(
                    self.get_indexed_paper_ids()
                )
        }

    # ========================================================
    # REBUILD
    # ========================================================

    def rebuild(
        self,
        embeddings,
        metadata
    ):

        # ----------------------------------------------------
        # Start from completely empty index
        # ----------------------------------------------------

        self._create_empty_index()

        if (
            embeddings is None
            or len(embeddings) == 0
        ):

            self.save()

            return 0

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32
        )

        if embeddings.ndim != 2:

            raise ValueError(
                "Embeddings must be 2D."
            )

        if (
            embeddings.shape[1]
            != self.dimension
        ):

            raise ValueError(
                "Embedding dimension mismatch. "
                f"Expected {self.dimension}, "
                f"received "
                f"{embeddings.shape[1]}."
            )

        if len(embeddings) != len(
            metadata
        ):

            raise ValueError(
                "Number of embeddings must "
                "match metadata records."
            )

        # ----------------------------------------------------
        # Normalize embeddings
        # ----------------------------------------------------

        faiss.normalize_L2(
            embeddings
        )

        # ----------------------------------------------------
        # Add vectors
        # ----------------------------------------------------

        self.index.add(
            embeddings
        )

        # ----------------------------------------------------
        # Replace metadata
        # ----------------------------------------------------

        self.metadata = list(
            metadata
        )

        # ----------------------------------------------------
        # Persist
        # ----------------------------------------------------

        self.save()

        return len(
            embeddings
        )
