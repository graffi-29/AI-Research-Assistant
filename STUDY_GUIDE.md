# AI Research Assistant Study Guide

This document is a practical study guide for understanding the AI Research Assistant project in this repository. It explains the app’s architecture, major components, data flow, and the concepts you should learn while studying it.

## 1. Project overview

This project is an AI-powered research assistant for reading, indexing, searching, and asking questions about academic PDFs. It combines:

- FastAPI backend for APIs and business logic
- React + Vite frontend for the user interface
- SQLite for metadata storage
- FAISS for vector search
- SentenceTransformer embeddings for semantic retrieval
- LLM integration (Gemini/Groq) for answer generation
- PDF extraction and OCR fallback

The goal is to let a user upload research papers, process their text, search relevant passages semantically, and ask questions grounded in the loaded documents.

## 2. What the app does

The application workflow is:

1. User uploads a PDF
2. Backend validates and stores the file
3. PDF text is extracted using PyMuPDF and OCR fallback if needed
4. Metadata is saved to SQLite
5. The text is chunked into smaller passages
6. Passages are embedded using a SentenceTransformer model
7. Embeddings are stored in a FAISS vector index
8. The user asks a question
9. The system retrieves the most relevant chunks
10. It passes those chunks to an LLM
11. The LLM produces an answer grounded in the document context

This is a classic RAG (Retrieval-Augmented Generation) system.

## 3. Core technology stack

### Backend
- Python
- FastAPI
- SQLite
- FAISS
- SentenceTransformers
- PyMuPDF (fitz)
- Tesseract OCR (optional fallback)
- Gemini/Groq LLM provider

### Frontend
- React
- Vite
- React Router
- Lucide icons
- CSS-based theming

### Key dependencies
See the backend requirements and frontend package manifest:

- backend/requirements.txt
- frontend/package.json

## 4. Folder structure and responsibilities

```text
AI-Research-Assistant/
├── backend/
│   ├── main.py                  # FastAPI app and API endpoints
│   ├── database.py              # SQLite operations
│   ├── rag/
│   │   ├── assistant.py         # Research assistant orchestration
│   │   ├── chunker.py           # text-chunking logic
│   │   ├── embedding.py         # embedding model wrapper
│   │   ├── generator.py         # LLM answer generation
│   │   ├── groq_client.py       # Groq integration
│   │   ├── gemini_client.py     # Gemini integration
│   │   ├── indexer.py           # chunking + embeddings + FAISS search
│   │   ├── llm.py               # provider abstraction layer
│   │   ├── ocr.py               # PDF OCR fallback
│   │   ├── retrieval_eval.py    # retrieval evaluation helpers
│   │   ├── service.py           # shared indexer service
│   │   ├── vector_store.py      # FAISS persistence and metadata
│   │   └── __init__.py
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── data/
│   ├── papers/
│   └── vector_store/
├── README or docs if added later
├── STUDY_GUIDE.md
└── .gitignore
```

## 5. Backend architecture

### main.py
This is the main FastAPI application. It is responsible for:

- app initialization
- CORS setup
- environment config exposure
- API routes for upload, search, ask, summarize, comparison, library listing, and health checks
- PDF upload processing and indexing triggers

Important endpoints include:

- GET /api/health
- GET /api/dashboard/stats
- POST /api/papers/upload
- GET /api/papers
- GET /api/papers/{paper_id}
- POST /api/search
- POST /api/ask
- POST /api/summary
- POST /api/compare

The backend uses Pydantic models such as SearchRequest, AskRequest, SummaryRequest, and ComparisonRequest to validate incoming requests.

### database.py
This module handles SQLite persistence. It creates and manages the papers table and stores:

- paper id
- filename
- stored filename
- title
- pages
- total characters
- extracted text
- created time

This is where the app stores source documents and metadata for the library.

### rag/service.py
This module exposes a singleton-style shared indexer. It avoids reloading the embedding model repeatedly by storing one global indexer instance in memory.

This is an important design pattern in the project:

- expensive model initialization happens once
- the vector store and embedding model remain reusable across requests

## 6. Retrieval and indexing pipeline

### rag/indexer.py
This is one of the most important modules. It coordinates the full indexing pipeline:

1. Accepts paper_id, title, and text.
2. Deletes any prior vectors for that paper to avoid duplicates.
3. Splits the paper into chunks using chunker.py.
4. Converts chunks to embeddings with EmbeddingModel.
5. Stores chunk metadata such as paper_id, title, chunk_id, and text.
6. Adds vectors to FAISS.

### rag/chunker.py
Chunking matters because semantic search works better on small, coherent units of text than on whole documents. The project likely splits long papers into passages with overlap to preserve context between chunks.

Study questions:
- Why do chunk size and overlap matter?
- What happens if a paper is too long or too short?
- How does overlap improve retrieval quality?

### rag/embedding.py
This module wraps SentenceTransformer and loads the embedding model. It also normalizes the embeddings used in vector similarity search.

Key idea:
- Text chunks are transformed into high-dimensional embeddings
- Similar meaning chunks are closer in embedding space
- FAISS retrieves nearest neighbors

### rag/vector_store.py
This file is the vector database layer. It:

- creates a FAISS index (`IndexFlatIP`)
- stores metadata JSON for the vectors
- loads index and metadata from disk if available
- checks synchronization between vector count and metadata count
- supports add/search/delete operations

Important concept:
- FAISS supports efficient similarity search using inner-product similarity on normalized embeddings.

## 7. Semantic search logic

The retrieval flow is implemented across the assistant and indexer layers.

### rag/assistant.py
This file defines ResearchAssistant, the main orchestration logic for query answering. It performs:

- validation for empty questions
- default retrieval settings
- semantic search using the vector index
- paper-scoped filtering if a single paper is selected
- fallback retrieval when initial threshold filtering removes all results
- reranking of retrieved results
- evidence context building for answer generation

Important study idea:
- The assistant does not answer from the whole paper directly.
- It retrieves only key chunks that match the query and then asks the model to answer from those passages.

### Retrieval behavior
The assistant includes adaptive fallback behavior:

- If the user’s min_score threshold filters everything out, it retries without the threshold
- It then keeps only reasonably meaningful results above 0.10 score

This is a good pattern to study because it improves resilience and avoids empty retrievals.

## 8. Answer generation

### rag/generator.py
This file creates grounded answers from research context.

It uses a system prompt that instructs the model to:

- answer only from the source context
- not invent facts
- not use non-source information
- ask for more context if needed
- use structured sections like Key findings and Limitations

A typical answer pipeline is:

- question + retrieved passages -> build source context
- pass to LLM via Groq/Gemini client
- return final answer with supporting evidence

This is the LLM portion of the app. It is designed to be grounded in the document passages rather than general knowledge.

### rag/groq_client.py and rag/gemini_client.py
These modules are provider adapters for LLM calls. The project supports different backends for answer generation.

You should study:
- how the provider is selected
- how model names and temperature are configured via environment variables
- how errors are handled at the API layer

## 9. PDF extraction and OCR

### rag/ocr.py
This file is responsible for extracting text from uploaded PDFs.

The process is:

- Try PyMuPDF text extraction first
- If the extracted text is empty, attempt OCR
- Use Tesseract if available
- Return the cleaned text

This is critical because many academic PDFs have poor text layers or scanned pages.

## 10. Frontend architecture

The frontend is built in React and organized around several pages.

### Main app shell
- frontend/src/App.jsx

This file defines the app layout and navigation. It includes:

- sidebar navigation
- theme switching
- command palette
- route definitions for:
  - dashboard
  - upload
  - library
  - paper detail
  - assistant
  - search

### Key UI pages
- Dashboard: overview of papers and stats
- Upload: PDF upload experience
- Library: searchable list of paper records
- Paper: paper details and extraction status
- Assistant: chat-like question answering interface
- Search: semantic query exploration

### Frontend API layer
- frontend/src/lib/api.js

This file centralizes the HTTP requests to the backend. It sets the API base URL and handles:

- JSON responses
- error parsing
- timeout handling
- form-data uploads

This is a good module to review for API integration patterns.

## 11. Data flow inside the app

Study this sequence carefully:

### Upload flow
```text
User Selects PDF
   -> frontend upload form
   -> POST /api/papers/upload
   -> backend validates PDF
   -> save file to data/papers/
   -> extract text
   -> store database record in SQLite
   -> build vector index using FAISS
   -> return paper metadata and indexing status
```

### Query flow
```text
User asks a question
   -> POST /api/ask
   -> ResearchAssistant.ask()
   -> get_indexer()
   -> vector_store search
   -> retrieve relevant chunks
   -> rerank and build evidence context
   -> LLM answer generation
   -> return answer + sources
```

### Library flow
```text
GET /api/papers
   -> read SQLite entries
   -> check if each paper has index entries
   -> return metadata with chunk counts and indexing status
```

## 12. Important study concepts to learn

### A. RAG
Learn the difference between:
- retrieval
- generation
- grounding
- source-based answers

This project is one of the clearest practical examples of RAG because it retrieves chunks before generating text.

### B. Embeddings and semantic search
Understand:
- how embeddings map text meaning to vectors
- how similarity search works
- why normalized vectors and cosine-like similarity are useful

### C. FAISS
Study:
- why vector indexes are needed for large document collections
- how nearest-neighbor retrieval works
- why metadata and vectors must stay synchronized

### D. PDF processing
Learn:
- why extracted text may be missing from PDFs
- how OCR helps with scanned documents
- why document chunking matters for long scientific texts

### E. Prompt engineering and grounding
Read the system prompt in rag/generator.py and understand:
- how the app restricts the model
- how it avoids hallucinations
- how structured answer formats are enforced

## 13. Study roadmap

### Phase 1: Understand the application
Read these files first:

- backend/main.py
- backend/database.py
- frontend/src/App.jsx
- frontend/src/lib/api.js

Focus on: API endpoints, routing, and how the frontend communicates with the backend.

### Phase 2: Learn the retrieval stack
Read:

- backend/rag/embedding.py
- backend/rag/vector_store.py
- backend/rag/indexer.py
- backend/rag/service.py

Focus on:
- embedding model loading
- FAISS index construction
- metadata synchronization
- global singleton pattern

### Phase 3: Understand the assistant logic
Read:

- backend/rag/assistant.py
- backend/rag/generator.py
- backend/rag/groq_client.py
- backend/rag/gemini_client.py

Focus on:
- retrieval filtering
- fallback logic
- context construction
- grounded LLM generation

### Phase 4: Study the UI and user experience
Read:

- frontend/src/pages/Dashboard.jsx
- frontend/src/pages/Assistant.jsx
- frontend/src/pages/Upload.jsx
- frontend/src/pages/Paper.jsx

Focus on:
- state handling
- request flow
- user interactions
- how answers and sources are displayed

## 14. Common project ideas to explore

These are useful extension topics if you want to deepen your understanding:

- add document summarization for all PDFs in a library
- add topical clustering or keyword extraction
- improve reranking to prioritize the best retrieval matches
- add authentication and user-specific document libraries
- add multi-document comparison features
- add citations with page numbers and source locations
- support different embedding models and model switching
- add async background processing for large uploads
- add evaluation metrics for retrieval quality

## 15. Suggested questions to test your understanding

1. Why is the backend using both SQLite and FAISS?
2. What is the purpose of chunking before embedding?
3. Why does the app reindex a paper when it is uploaded again?
4. What is the difference between metadata storage and vector storage?
5. Why does the assistant apply a fallback retrieval when the initial search returns no results?
6. How does the backend avoid hallucinated answers?
7. Why is OCR used as a fallback instead of only direct PDF text extraction?
8. How does the frontend know if a paper was indexed successfully?
9. What are the differences between the app’s search and ask flows?
10. Which parts of the project are closest to production-grade RAG design?

## 16. Best practice learning notes

When studying this repository, do not just read files in isolation. Try to connect modules in this order:

- upload PDF
- extract text
- save metadata
- chunk and embed
- retrieve nearest chunks
- build context
- ask LLM
- return answer

Once you understand that pipeline, the project becomes much easier to reason about.

## 17. Quick summary

This project is a complete end-to-end AI research assistant built as a RAG application. It demonstrates:

- document ingestion
- semantic retrieval
- grounding with source evidence
- LLM-powered question answering
- PDF extraction and OCR fallback
- modern frontend-backend integration

It is an excellent project for studying:

- AI application architecture
- retrieval-based systems
- vector databases
- practical LLM integration
- production-oriented web app design

## 18. Recommended next step

Start by reading the following sequence in order:

1. backend/main.py
2. backend/database.py
3. backend/rag/indexer.py
4. backend/rag/assistant.py
5. backend/rag/generator.py
6. frontend/src/App.jsx
7. frontend/src/lib/api.js

Then review the rest of the modules based on the questions you have after reading the core pipeline.

This is the minimum path to understand how the project works end-to-end.
