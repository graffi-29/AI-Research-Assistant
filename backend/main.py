from pathlib import Path
import uuid
import os

import fitz

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field

from database import (
    initialize_database,
    insert_paper,
    get_all_papers,
    get_paper,
    get_paper_text,
    delete_paper as delete_database_paper,
    get_paper_count,
    get_total_characters,
    database_health
)

from rag.service import (
    get_indexer,
    remove_paper as remove_indexed_paper
)

from rag.ocr import extract_pdf_text
from rag.assistant import ResearchAssistant
from rag.generator import generate_answer

# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(

    title="ResearchAI API",

    description=(
        "AI-powered research paper assistant "
        "using semantic search, RAG, FAISS, and Gemini-backed generation."
    ),

    version="2.0.0"

)

# ============================================================
# CORS
# ============================================================

app.add_middleware(

    CORSMiddleware,

    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1):\d+$",

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"]

)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(
    __file__
).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"

PAPERS_DIR = DATA_DIR / "papers"

PAPERS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ============================================================
# INITIALIZE
# ============================================================

initialize_database()

research_assistant = ResearchAssistant()

# lightweight config endpoint (non-sensitive)
@app.get("/api/config")
def api_config():

    try:

        groq_api_present = bool(os.getenv("GROQ_API_KEY"))
        gemini_api_present = bool(os.getenv("GEMINI_API_KEY"))
        provider = (os.getenv("LLM_PROVIDER") or "").strip().lower() or (
            "gemini" if gemini_api_present else "groq"
        )

        groq_model = os.getenv("GROQ_MODEL")
        gemini_model = os.getenv("GEMINI_MODEL")
        groq_temperature = os.getenv("GROQ_TEMPERATURE")
        gemini_temperature = os.getenv("GEMINI_TEMPERATURE")
        min_score = os.getenv("MIN_SCORE")

        return {
            "provider": provider,
            "groq_api_key_configured": groq_api_present,
            "gemini_api_key_configured": gemini_api_present,
            "groq_model": groq_model,
            "gemini_model": gemini_model,
            "groq_temperature": (float(groq_temperature) if groq_temperature is not None else None),
            "gemini_temperature": (float(gemini_temperature) if gemini_temperature is not None else None),
            "min_score": (float(min_score) if min_score is not None else None),
            "env_file_loaded": any(Path(path).exists() for path in [
                Path(__file__).resolve().parent / ".env",
                Path(__file__).resolve().parent.parent / ".env",
            ])
        }

    except Exception as error:

        raise HTTPException(status_code=500, detail=f"Could not read configuration: {error}")

@app.get("/api/groq/diagnostics")
def groq_diagnostics():
    key_value = (os.getenv("GROQ_API_KEY") or "").strip()
    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model = (os.getenv("GROQ_MODEL") or "").strip() or "default-fallback"

    return {
        "provider": (os.getenv("LLM_PROVIDER") or "").strip().lower() or ("gemini" if gemini_key else "groq"),
        "groq_api_key_present": bool(key_value),
        "groq_api_key_length": len(key_value),
        "gemini_api_key_present": bool(gemini_key),
        "gemini_api_key_length": len(gemini_key),
        "resolved_model": model,
        "status": "loaded_from_environment",
        "hint": "If the configured provider is Gemini, make sure GEMINI_API_KEY and GEMINI_MODEL are valid in backend/.env. If Groq is used, the key must be active on the Groq account."
    }

# ============================================================
# REQUEST MODELS
# ============================================================


class SearchRequest(BaseModel):

    query: str = Field(

        min_length=1,

        description="Semantic search question"

    )

    top_k: int = Field(

        default=24,

        ge=1,

        le=50

    )

    paper_id: str | None = Field(

        default=None,

        description="Optional paper ID"

    )

    min_score: float | None = Field(

        default=None,

        ge=-1.0,

        le=1.0,

        description="Optional similarity threshold"

    )


class AskRequest(BaseModel):

    question: str = Field(

        min_length=1,

        description="Research question"

    )

    top_k: int = Field(

        default=24,

        ge=1,

        le=50

    )

    paper_id: str | None = Field(

        default=None,

        description="Optional paper ID"

    )

    min_score: float | None = Field(

        default=None,

        ge=-1.0,

        le=1.0,

        description="Optional similarity threshold"

    )


class SummaryRequest(BaseModel):

    paper_ids: list[str] | None = Field(
        default=None,
        description="Optional list of paper IDs to summarize"
    )

    question: str | None = Field(
        default=None,
        description="Optional custom summary question"
    )


class ComparisonRequest(BaseModel):

    paper_ids: list[str] | None = Field(
        default=None,
        description="List of paper IDs to compare"
    )

    question: str | None = Field(
        default=None,
        description="Optional comparison question"
    )


class EvaluationRequest(BaseModel):

    question: str = Field(
        min_length=1,
        description="Question that produced the answer"
    )

    answer: str = Field(
        min_length=1,
        description="Generated answer to evaluate"
    )

    sources: list[dict] | None = Field(
        default=None,
        description="Retrieved evidence sources"
    )

# ============================================================
# ROOT
# ============================================================

@app.get("/")
def root():

    return {

        "name": "ResearchAI",

        "message": (
            "AI Research Assistant Backend"
        ),

        "status": "running",

        "version": "2.0.0"

    }

# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health_check():

    try:

        indexer = get_indexer()

        vector_store = (
            indexer.vector_store
        )

        return {

            "status": "healthy",

            "service": "ResearchAI API",

            "database": (
                database_health()
            ),

            "vector_store": (
                vector_store.is_healthy()
            ),

            "papers": (
                get_paper_count()
            ),

            "chunks": (
                vector_store.get_total_chunks()
            )

        }

    except Exception as error:

        return {

            "status": "degraded",

            "service": "ResearchAI API",

            "database": (
                database_health()
            ),

            "error": str(error)

        }

# ============================================================
# DASHBOARD STATS
# ============================================================

@app.get("/api/dashboard/stats")
def dashboard_stats():

    try:

        indexer = get_indexer()

        vector_store = (
            indexer.vector_store
        )

        return {

            "papers": (
                get_paper_count()
            ),

            "characters": (
                get_total_characters()
            ),

            "chunks": (
                vector_store.get_total_chunks()
            ),

            "indexed_papers": len(
                vector_store
                .get_indexed_paper_ids()
            ),

            "index_healthy": (
                vector_store.is_healthy()
            )

        }

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not load dashboard "
                f"statistics: {error}"
            )

        )

# ============================================================
# UPLOAD PAPER
# ============================================================

@app.post("/api/papers/upload")
async def upload_paper(
    file: UploadFile = File(...)
):

    # --------------------------------------------------------
    # Validate filename
    # --------------------------------------------------------

    if not file.filename:

        raise HTTPException(

            status_code=400,

            detail="No file selected."

        )

    # --------------------------------------------------------
    # Validate PDF
    # --------------------------------------------------------

    if not file.filename.lower().endswith(
        ".pdf"
    ):

        raise HTTPException(

            status_code=400,

            detail="Only PDF files are supported."

        )

    # --------------------------------------------------------
    # Read file
    # --------------------------------------------------------

    try:

        file_content = await file.read()

    except Exception as error:

        raise HTTPException(

            status_code=400,

            detail=(
                f"Could not read uploaded file: "
                f"{error}"
            )

        )

    if not file_content:

        raise HTTPException(

            status_code=400,

            detail="The uploaded file is empty."

        )

    # --------------------------------------------------------
    # Generate ID
    # --------------------------------------------------------

    paper_id = str(
        uuid.uuid4()
    )

    safe_filename = Path(
        file.filename
    ).name

    stored_filename = (
        f"{paper_id}_{safe_filename}"
    )

    file_path = (
        PAPERS_DIR /
        stored_filename
    )

    # --------------------------------------------------------
    # Save PDF
    # --------------------------------------------------------

    try:

        with open(
            file_path,
            "wb"
        ) as output_file:

            output_file.write(
                file_content
            )

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not save PDF: "
                f"{error}"
            )

        )

    # --------------------------------------------------------
    # Extract text
    # --------------------------------------------------------

    try:

        document = fitz.open(
            file_path
        )

        page_count = len(
            document
        )

        metadata = (
            document.metadata or {}
        )

        document.close()

        full_text = extract_pdf_text(
            file_path
        )

    except Exception as error:

        if file_path.exists():

            file_path.unlink()

        raise HTTPException(

            status_code=400,

            detail=(
                f"Could not process PDF: "
                f"{error}"
            )

        )

    # --------------------------------------------------------
    # Check extracted text
    # --------------------------------------------------------

    if not full_text.strip():

        if file_path.exists():

            file_path.unlink()

        raise HTTPException(

            status_code=400,

            detail=(
                "The PDF does not contain extractable text even after OCR fallback. "
                "It may be an image-only PDF with no readable text."
            )

        )

    # --------------------------------------------------------
    # Determine title
    # --------------------------------------------------------

    title = metadata.get(
        "title"
    )

    if not title or not title.strip():

        title = Path(
            safe_filename
        ).stem

    title = title.strip()

    # --------------------------------------------------------
    # Save database record
    # --------------------------------------------------------

    try:

        insert_paper(

            paper_id=paper_id,

            filename=safe_filename,

            stored_filename=stored_filename,

            title=title,

            pages=page_count,

            characters=len(full_text),

            text=full_text

        )

    except Exception as error:

        if file_path.exists():

            file_path.unlink()

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not save paper "
                f"to database: {error}"
            )

        )

    # --------------------------------------------------------
    # Index paper
    # --------------------------------------------------------

    chunk_count = 0

    indexing_error = None

    try:

        indexer = get_indexer()

        chunk_count = (
            indexer.index_paper(

                paper_id=paper_id,

                title=title,

                text=full_text

            )
        )

    except Exception as error:

        indexing_error = str(
            error
        )

        print(
            f"Paper indexing failed: "
            f"{error}"
        )

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    response = {

        "message": (
            "Research paper uploaded successfully."
        ),

        "paper": {

            "id": paper_id,

            "filename": safe_filename,

            "stored_filename": stored_filename,

            "title": title,

            "pages": page_count,

            "characters": len(full_text),

            "chunks": chunk_count,

            "text_preview": (
                full_text[:1000]
            ),

            "indexed": (
                chunk_count > 0
            )

        }

    }

    if indexing_error:

        response["warning"] = (
            "Paper was saved, but indexing failed."
        )

        response["indexing_error"] = (
            indexing_error
        )

    return response

# ============================================================
# LIST PAPERS
# ============================================================

@app.get("/api/papers")
def list_papers():

    papers = get_all_papers()

    indexer = get_indexer()

    vector_store = (
        indexer.vector_store
    )

    # Add indexing information
    for paper in papers:

        paper["indexed"] = (
            vector_store
            .get_paper_chunk_count(
                paper["id"]
            ) > 0
        )

        paper["chunks"] = (
            vector_store
            .get_paper_chunk_count(
                paper["id"]
            )
        )

    return {

        "papers": papers,

        "count": len(
            papers
        )

    }

# ============================================================
# GET SINGLE PAPER
# ============================================================

@app.get("/api/papers/{paper_id}")
def get_single_paper(
    paper_id: str
):

    paper = get_paper(
        paper_id
    )

    if not paper:

        raise HTTPException(

            status_code=404,

            detail=(
                "Research paper not found."
            )

        )

    indexer = get_indexer()

    paper["chunks"] = (
        indexer.vector_store
        .get_paper_chunk_count(
            paper_id
        )
    )

    paper["indexed"] = (
        paper["chunks"] > 0
    )

    return {

        "paper": paper

    }

# ============================================================
# GET PAPER TEXT
# ============================================================

@app.get("/api/papers/{paper_id}/text")
def get_single_paper_text(
    paper_id: str
):

    paper = get_paper_text(
        paper_id
    )

    if not paper:

        raise HTTPException(

            status_code=404,

            detail=(
                "Research paper not found."
            )

        )

    return {

        "paper": paper

    }


@app.get("/api/papers/{paper_id}/passages/{chunk_id}")
def get_paper_passage(
    paper_id: str,
    chunk_id: int,
):
    indexer = get_indexer()

    for passage in indexer.vector_store.metadata:
        if (
            str(passage.get("paper_id")) == str(paper_id)
            and int(passage.get("chunk_id", -1)) == chunk_id
        ):
            return {
                "paper_id": paper_id,
                "chunk_id": chunk_id,
                "title": passage.get("title", "Untitled Paper"),
                "text": passage.get("text", ""),
            }

    raise HTTPException(
        status_code=404,
        detail="Research passage not found."
    )

# ============================================================
# DELETE PAPER
# ============================================================

@app.delete("/api/papers/{paper_id}")
def remove_paper(
    paper_id: str
):

    # --------------------------------------------------------
    # Check database
    # --------------------------------------------------------

    paper = get_paper(
        paper_id
    )

    if not paper:

        raise HTTPException(

            status_code=404,

            detail=(
                "Research paper not found."
            )

        )

    # --------------------------------------------------------
    # Remove vectors
    # --------------------------------------------------------

    vector_count = 0

    try:

        vector_count = (
            remove_indexed_paper(
                paper_id
            )
        )

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not remove paper "
                f"from search index: {error}"
            )

        )

    # --------------------------------------------------------
    # Remove database record
    # --------------------------------------------------------

    try:

        deleted_paper = (
            delete_database_paper(
                paper_id
            )
        )

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not delete paper "
                f"from database: {error}"
            )

        )

    # --------------------------------------------------------
    # Remove physical PDF
    # --------------------------------------------------------

    pdf_deleted = False

    stored_filename = paper.get(
        "stored_filename"
    )

    if stored_filename:

        pdf_path = (
            PAPERS_DIR /
            Path(stored_filename).name
        )

        if pdf_path.exists():

            try:

                pdf_path.unlink()

                pdf_deleted = True

            except Exception as error:

                print(
                    f"Warning: Could not delete "
                    f"PDF file: {error}"
                )

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {

        "message": (
            "Research paper deleted successfully."
        ),

        "paper_id": paper_id,

        "title": paper.get(
            "title"
        ),

        "vectors_removed": vector_count,

        "pdf_deleted": pdf_deleted,

        "database_deleted": (
            deleted_paper is not None
        )

    }

# ============================================================
# SEMANTIC SEARCH
# ============================================================

@app.post("/api/search")
def semantic_search(
    request: SearchRequest
):

    query = request.query.strip()

    if not query:

        raise HTTPException(

            status_code=400,

            detail=(
                "Search query cannot be empty."
            )

        )

    try:

        indexer = get_indexer()

        results = indexer.search(

            query=query,

            top_k=request.top_k,

            paper_id=request.paper_id,

            min_score=request.min_score

        )

        return {

            "query": query,

            "paper_id": request.paper_id,

            "top_k": request.top_k,

            "min_score": request.min_score,

            "results": results,

            "count": len(
                results
            )

        }

    except Exception as error:

        print(
            f"Semantic search failed: "
            f"{error}"
        )

        raise HTTPException(

            status_code=500,

            detail=(
                f"Semantic search failed: "
                f"{error}"
            )

        )

# ============================================================
# SEARCH STATUS
# ============================================================

@app.get("/api/search/status")
def search_status():

    try:

        indexer = get_indexer()

        vector_store = (
            indexer.vector_store
        )

        return {

            "total_chunks": (
                vector_store
                .get_total_chunks()
            ),

            "indexed_papers": len(
                vector_store
                .get_indexed_paper_ids()
            ),

            "paper_ids": (
                vector_store
                .get_indexed_paper_ids()
            ),

            "metadata_records": len(
                vector_store.metadata
            ),

            "healthy": (
                vector_store.is_healthy()
            )

        }

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not read vector "
                f"store: {error}"
            )

        )

# ============================================================
# SEARCH HEALTH
# ============================================================

@app.get("/api/search/health")
def search_health():

    try:

        indexer = get_indexer()

        stats = (
            indexer.get_status()
        )

        return {

            "healthy": (
                indexer.is_healthy()
            ),

            "stats": stats

        }

    except Exception as error:

        raise HTTPException(

            status_code=500,

            detail=(
                f"Could not check search "
                f"health: {error}"
            )

        )

# ============================================================
# REBUILD SEARCH INDEX
# ============================================================

@app.post("/api/search/rebuild")
def rebuild_search_index():

    try:

        indexer = get_indexer()

        # ----------------------------------------------------
        # Load complete papers
        # ----------------------------------------------------

        library_papers = (
            get_all_papers()
        )

        papers = []

        failures = []

        # ----------------------------------------------------
        # Retrieve text for every paper
        # ----------------------------------------------------

        for paper in library_papers:

            paper_id = paper.get(
                "id"
            )

            if not paper_id:

                continue

            try:

                paper_data = (
                    get_paper_text(
                        paper_id
                    )
                )

                if not paper_data:

                    failures.append({

                        "paper_id": paper_id,

                        "error": (
                            "Paper text not found."
                        )

                    })

                    continue

                text = paper_data.get(
                    "text",
                    ""
                )

                if not text.strip():

                    failures.append({

                        "paper_id": paper_id,

                        "error": (
                            "Paper contains no "
                            "extracted text."
                        )

                    })

                    continue

                papers.append({

                    "id": paper_id,

                    "title": paper.get(
                        "title",
                        "Untitled Paper"
                    ),

                    "text": text

                })

            except Exception as error:

                failures.append({

                    "paper_id": paper_id,

                    "error": str(error)

                })

        # ----------------------------------------------------
        # Full rebuild
        # ----------------------------------------------------

        rebuild_result = (
            indexer.rebuild(
                papers
            )
        )

        vector_store = (
            indexer.vector_store
        )

        return {

            "message": (
                "Search index rebuild completed."
            ),

            "database_papers": len(
                library_papers
            ),

            "indexed_papers": (
                rebuild_result.get(
                    "papers",
                    0
                )
            ),

            "total_chunks": (
                vector_store
                .get_total_chunks()
            ),

            "stored_paper_ids": (
                vector_store
                .get_indexed_paper_ids()
            ),

            "failures": failures,

            "healthy": (
                vector_store.is_healthy()
            )

        }

    except Exception as error:

        print(
            f"Index rebuild failed: "
            f"{error}"
        )

        raise HTTPException(

            status_code=500,

            detail=(
                f"Index rebuild failed: "
                f"{error}"
            )

        )

# ============================================================
# AI RESEARCH ASSISTANT
# ============================================================

@app.post("/api/assistant/ask")
def ask_research_assistant(
    request: AskRequest
):

    question = request.question.strip()

    if not question:

        raise HTTPException(

            status_code=400,

            detail=(
                "Question cannot be empty."
            )

        )

    try:

        result = (
            research_assistant.ask(

                question=question,

                top_k=request.top_k,

                paper_id=request.paper_id,

                min_score=request.min_score

            )
        )

        return result

    except Exception as error:

        print(
            f"AI Assistant failed: "
            f"{error}"
        )

        err_text = str(error)

        # Provide a clearer error when the Groq model is not available
        if (
            "model_not_found" in err_text
            or "does not exist" in err_text
            or "not available" in err_text
            or "unavailable or inaccessible" in err_text
            or "invalid model" in err_text.lower()
        ):
            configured_model = os.getenv("GROQ_MODEL")
            raise HTTPException(
                status_code=502,
                detail=(
                    "AI backend error: the configured Groq model is unavailable or not accessible with this API key. "
                    f"Configured GROQ_MODEL: {configured_model}. "
                    "Update backend/.env to a model that is currently available on your Groq account, such as 'openai/gpt-oss-20b', 'qwen/qwen3.6-27b', or 'groq/compound'. You can also remove the setting to let the app auto-pick a supported model."
                )
            )

        # Generic failure
        raise HTTPException(
            status_code=500,
            detail=(
                f"AI Assistant failed: {err_text}"
            )
        )

# ============================================================
# MULTI-PAPER SUMMARY
# ============================================================

@app.post("/api/assistant/summarize")
def summarize_papers(request: SummaryRequest):
    selected_ids = request.paper_ids or []

    if selected_ids:
        selected = []
        for paper_id in selected_ids:
            paper = get_paper(paper_id)
            if paper:
                selected.append(paper)
    else:
        selected = get_all_papers()

    if not selected:
        raise HTTPException(
            status_code=404,
            detail="No research papers are available to summarize."
        )

    combined_context = []
    paper_titles = []

    for paper in selected[:10]:
        paper_id = paper.get("id")
        if not paper_id:
            continue

        paper_record = get_paper_text(paper_id)
        if not paper_record:
            continue

        text = paper_record.get("text", "")
        if not text.strip():
            continue

        preview = text[:3500]
        title = paper.get("title", "Untitled Paper")
        combined_context.append(f"[PAPER: {title}]\n{preview}")
        paper_titles.append(title)

    if not combined_context:
        raise HTTPException(
            status_code=400,
            detail="No extractable paper text was found for the selected papers."
        )

    summary_question = (
        request.question
        or "Summarize the main objectives, methods, findings, and limitations of these research papers."
    )

    try:
        summary = generate_answer(
            question=summary_question,
            context="\n\n".join(combined_context)
        )

        answer = summary.get("answer", "") if isinstance(summary, dict) else str(summary)
        model = summary.get("model") if isinstance(summary, dict) else None

        return {
            "question": summary_question,
            "summary": answer.strip(),
            "papers": paper_titles,
            "paper_count": len(paper_titles),
            "model": model,
            "grounded": bool(answer.strip()),
        }
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Multi-paper summary failed: {error}"
        )

@app.post("/api/assistant/compare")
def compare_papers(request: ComparisonRequest):
    if not request.paper_ids:
        raise HTTPException(
            status_code=400,
            detail="Please select at least one paper to compare."
        )

    try:
        result = research_assistant.compare_papers(
            paper_ids=request.paper_ids,
            question=request.question,
        )
        return result
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Paper comparison failed: {error}"
        )

@app.post("/api/assistant/evaluate")
def evaluate_answer(request: EvaluationRequest):
    try:
        evaluation = research_assistant.evaluate_answer(
            question=request.question,
            answer=request.answer,
            sources=request.sources or [],
        )
        return evaluation
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Answer evaluation failed: {error}"
        )

# ============================================================
# API INFORMATION
# ============================================================

@app.get("/api")
def api_information():

    return {

        "name": "ResearchAI API",

        "version": "2.0.0",

        "endpoints": {

            "health":
                "GET /api/health",

            "dashboard":
                "GET /api/dashboard/stats",

            "papers":
                "GET /api/papers",

            "upload":
                "POST /api/papers/upload",

            "paper":
                "GET /api/papers/{paper_id}",

            "paper_text":
                "GET /api/papers/{paper_id}/text",

            "delete":
                "DELETE /api/papers/{paper_id}",

            "search":
                "POST /api/search",

            "search_status":
                "GET /api/search/status",

            "search_health":
                "GET /api/search/health",

            "rebuild":
                "POST /api/search/rebuild",

            "assistant":
                "POST /api/assistant/ask",

            "summarize":
                "POST /api/assistant/summarize",

            "compare":
                "POST /api/assistant/compare",

            "evaluate":
                "POST /api/assistant/evaluate"

        }

    }
