from rag.indexer import PaperIndexer

# ============================================================
# GLOBAL INDEXER
# ============================================================

_indexer = None

# ============================================================
# GET INDEXER
# ============================================================


def get_indexer():
    """
    Return the shared PaperIndexer instance.

    The embedding model is expensive to load, so we create
    the indexer only once and reuse it for the lifetime of
    the backend process.
    """

    global _indexer

    if _indexer is None:

        _indexer = PaperIndexer()

    return _indexer

# ============================================================
# RESET INDEXER
# ============================================================


def reset_indexer():
    """
    Reset the global indexer.

    Useful during development/testing if the vector store
    needs to be reloaded from disk.
    """

    global _indexer

    _indexer = None

# ============================================================
# INDEX PAPER
# ============================================================


def index_paper(
    paper_id,
    title,
    text
):
    """
    Convenience wrapper for indexing a paper.
    """

    indexer = get_indexer()

    return indexer.index_paper(

        paper_id=paper_id,

        title=title,

        text=text

    )

# ============================================================
# REMOVE PAPER
# ============================================================


def remove_paper(
    paper_id
):
    """
    Remove a paper from the vector index.
    """

    indexer = get_indexer()

    return indexer.remove_paper(
        paper_id
    )

# ============================================================
# SEARCH
# ============================================================


def search(
    query,
    top_k=5,
    paper_id=None,
    min_score=None
):
    """
    Perform semantic search.
    """

    indexer = get_indexer()

    return indexer.search(

        query=query,

        top_k=top_k,

        paper_id=paper_id,

        min_score=min_score

    )

# ============================================================
# REBUILD
# ============================================================


def rebuild_index(
    papers
):
    """
    Completely rebuild the vector index.
    """

    indexer = get_indexer()

    return indexer.rebuild(
        papers
    )

# ============================================================
# STATUS
# ============================================================


def get_index_status():

    indexer = get_indexer()

    return indexer.get_status()

# ============================================================
# HEALTH
# ============================================================


def is_index_healthy():

    indexer = get_indexer()

    return indexer.is_healthy()
