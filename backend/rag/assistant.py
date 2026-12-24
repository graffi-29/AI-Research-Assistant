import re

from database import get_all_papers, get_paper, get_paper_text
from rag.service import get_indexer
from rag.generator import generate_answer


class ResearchAssistant:
    """
    Production-grade RAG research assistant.

    Pipeline:

        Question
            ↓
        Query embedding
            ↓
        FAISS semantic retrieval
            ↓
        Paper scope filtering
            ↓
        Relevance filtering
            ↓
        Adaptive fallback retrieval
            ↓
        Evidence context
            ↓
        Groq
            ↓
        Grounded answer
    """

    def __init__(
        self,
        default_top_k=24,
        default_min_score=0.06
    ):
        self.default_top_k = default_top_k
        self.default_min_score = default_min_score

    # ========================================================
    # ASK
    # ========================================================

    def ask(
        self,
        question,
        top_k=None,
        paper_id=None,
        min_score=None
    ):
        if not question or not question.strip():
            raise ValueError(
                "Question cannot be empty."
            )

        question = question.strip()

        # ----------------------------------------------------
        # Defaults
        # ----------------------------------------------------

        if top_k is None:
            top_k = self.default_top_k

        if min_score is None:
            min_score = self.default_min_score

        try:
            top_k = int(top_k)
        except Exception:
            top_k = self.default_top_k

        top_k = max(
            1,
            min(top_k, 50)
        )

        try:
            min_score = float(min_score)
        except Exception:
            min_score = self.default_min_score

        min_score = max(
            -1.0,
            min(min_score, 1.0)
        )

        # ----------------------------------------------------
        # Index
        # ----------------------------------------------------

        indexer = get_indexer()

        vector_store = (
            indexer.vector_store
        )

        total_chunks = (
            vector_store.get_total_chunks()
        )

        if total_chunks == 0:
            return {
                "question": question,
                "answer": (
                    "No research paper passages are "
                    "currently indexed. Please upload "
                    "a research paper and make sure "
                    "indexing completed successfully."
                ),
                "sources": [],
                "source_count": 0,
                "grounded": False,
                "model": None,
                "retrieval": {
                    "total_chunks": 0,
                    "requested_min_score": min_score,
                    "fallback_used": False,
                }
            }

        # ----------------------------------------------------
        # Primary semantic retrieval
        # ----------------------------------------------------

        try:
            results = indexer.search(
                query=question,
                top_k=top_k,
                paper_id=paper_id,
                min_score=min_score
            )

        except Exception as error:
            raise RuntimeError(
                f"Research retrieval failed: {error}"
            )

        fallback_used = False

        # ----------------------------------------------------
        # Adaptive retrieval fallback
        #
        # If a threshold accidentally eliminates every
        # passage, retrieve the strongest passages without
        # applying the threshold.
        # ----------------------------------------------------

        if not results:

            fallback_used = True

            try:
                fallback_results = (
                    indexer.search(
                        query=question,
                        top_k=top_k,
                        paper_id=paper_id,
                        min_score=None
                    )
                )

            except Exception as error:
                raise RuntimeError(
                    "Fallback research retrieval failed: "
                    f"{error}"
                )

            # ------------------------------------------------
            # Keep only reasonably meaningful similarities.
            #
            # This protects against completely unrelated
            # chunks while avoiding an overly aggressive
            # fixed threshold.
            # ------------------------------------------------

            results = [
                item
                for item in fallback_results
                if float(
                    item.get(
                        "score",
                        0.0
                    )
                ) >= 0.10
            ]

        # ----------------------------------------------------
        # Still nothing?
        # ----------------------------------------------------

        if not results:

            scope_message = (
                "the selected research paper"
                if paper_id
                else "the indexed research papers"
            )

            return {
                "question": question,

                "answer": (
                    "No sufficiently relevant research "
                    f"passages were found in "
                    f"{scope_message}. "
                    "Try a more specific research question "
                    "or verify that the PDF contains "
                    "extractable text."
                ),

                "sources": [],

                "source_count": 0,

                "grounded": False,

                "model": None,

                "retrieval": {
                    "total_chunks": total_chunks,
                    "requested_min_score": min_score,
                    "fallback_used": fallback_used,
                    "paper_id": paper_id,
                }
            }

        results = self._rerank_results(
            results,
            question
        )

        # ----------------------------------------------------
        # Build evidence context
        # ----------------------------------------------------

        context_parts = []

        for number, result in enumerate(
            results,
            start=1
        ):

            title = result.get(
                "title",
                "Untitled Paper"
            )

            text = result.get(
                "text",
                ""
            )

            score = float(
                result.get(
                    "score",
                    0.0
                )
            )

            chunk_id = result.get(
                "chunk_id",
                number
            )

            context_parts.append(
                f"[SOURCE {number}]\n"
                f"Paper: {title}\n"
                f"Chunk: {chunk_id}\n"
                f"Similarity: {score:.4f}\n"
                f"Passage:\n{text}"
            )

        context = "\n\n".join(
            context_parts
        )

        # ----------------------------------------------------
        # Generate grounded answer
        # ----------------------------------------------------

        try:

            generated = generate_answer(
                question=question,
                context=context
            )

        except Exception as error:

            raise RuntimeError(
                f"AI generation failed: {error}"
            )

        # ----------------------------------------------------
        # Normalize generator response
        # ----------------------------------------------------

        if isinstance(
            generated,
            dict
        ):

            answer = generated.get(
                "answer",
                ""
            )

            model = generated.get(
                "model"
            )

        else:

            answer = str(
                generated
            )

            model = None

        # ----------------------------------------------------
        # Empty generation
        # ----------------------------------------------------

        if not answer.strip():

            return {
                "question": question,

                "answer": (
                    "The AI model did not return "
                    "a usable answer."
                ),

                "sources": self._format_sources(
                    results
                ),

                "source_count": len(
                    results
                ),

                "grounded": False,

                "model": model,

                "retrieval": {
                    "total_chunks": total_chunks,
                    "requested_min_score": min_score,
                    "fallback_used": fallback_used,
                    "paper_id": paper_id,
                }
            }

        # ----------------------------------------------------
        # Final response
        # ----------------------------------------------------

        citations = self._build_citations(results)

        evaluation = self.evaluate_answer(
            question=question,
            answer=answer.strip(),
            sources=self._format_sources(results),
        )

        return {
            "question": question,

            "answer": answer.strip(),

            "sources": self._format_sources(
                results
            ),

            "citations": citations,

            "source_count": len(
                results
            ),

            "grounded": True,

            "model": model,

            "evaluation": evaluation,

            "retrieval": {
                "total_chunks": total_chunks,

                "requested_min_score":
                    min_score,

                "fallback_used":
                    fallback_used,

                "paper_id":
                    paper_id,

                "results_returned":
                    len(results),

                "best_score":
                    max(
                        float(
                            item.get(
                                "score",
                                0.0
                            )
                        )
                        for item in results
                    )
            }
        }

    # ========================================================
    # PAPER SUMMARY / COMPARISON
    # ========================================================

    def compare_papers(
        self,
        paper_ids=None,
        question=None,
    ):
        if paper_ids:
            selected_ids = [str(item) for item in paper_ids if item]
        else:
            selected_ids = [
                str(paper.get("id"))
                for paper in get_all_papers()
                if paper.get("id")
            ]

        if not selected_ids:
            raise ValueError("No research papers are available to compare.")

        selected = []
        for paper_id in selected_ids[:8]:
            paper = get_paper(paper_id)
            if not paper:
                continue

            paper_text = get_paper_text(paper_id)
            text = paper_text.get("text", "") if paper_text else ""
            selected.append({
                "id": paper_id,
                "title": paper.get("title", "Untitled Paper"),
                "text": text,
            })

        if not selected:
            raise ValueError("No valid paper text was found for comparison.")

        comparison_question = (question or "Compare these research papers by objective, methodology, findings, and limitations.")

        context_parts = []
        for index, paper in enumerate(selected, start=1):
            preview = paper["text"][:3500]
            context_parts.append(
                f"[PAPER {index}]\nTitle: {paper['title']}\n\n{preview}"
            )

        result = generate_answer(
            question=comparison_question,
            context="\n\n".join(context_parts),
        )

        answer = result.get("answer", "") if isinstance(result, dict) else str(result)
        model = result.get("model") if isinstance(result, dict) else None

        return {
            "question": comparison_question,
            "answer": answer.strip(),
            "papers": [paper["title"] for paper in selected],
            "paper_count": len(selected),
            "model": model,
            "grounded": bool(answer.strip()),
        }

    def evaluate_answer(
        self,
        question,
        answer,
        sources,
    ):
        if not answer or not str(answer).strip():
            return {
                "groundedness_score": 0.0,
                "status": "empty",
                "supporting_sources": 0,
                "summary": "No answer returned to evaluate.",
            }

        source_count = len(sources or [])
        answer_text = str(answer).lower()
        question_tokens = {
            token.lower()
            for token in re.findall(r"\b[\w-]+\b", str(question).lower())
            if len(token) > 2
        }
        overlap = sum(
            1 for token in question_tokens if token in answer_text
        )
        lexical_score = min(1.0, overlap / max(1, len(question_tokens)))
        source_score = min(1.0, source_count / 4.0)
        groundedness = round(
            min(1.0, (0.7 * source_score) + (0.3 * lexical_score)),
            3,
        )

        if groundedness >= 0.75:
            status = "high"
        elif groundedness >= 0.45:
            status = "medium"
        else:
            status = "low"


        return {
            "groundedness_score": groundedness,
            "status": status,
            "supporting_sources": source_count,
            "summary": (
                "Answer is well-supported by retrieved sources."
                if status == "high"
                else "Answer has partial evidence and may need additional retrieval."
                if status == "medium"
                else "Answer lacks strong source support and should be treated carefully."
            ),
        }

    # ========================================================
    # RERANK RESULTS
    # ========================================================

    def _rerank_results(
        self,
        results,
        question
    ):
        if not results:
            return []

        question_tokens = {
            token.lower()
            for token in re.findall(
                r"\b[\w-]+\b",
                question.lower()
            )
            if len(token) > 2
        }

        if not question_tokens:
            return results

        reranked = []

        for item in results:
            text = " ".join([
                str(item.get("title", "")),
                str(item.get("text", ""))
            ])
            text_lower = text.lower()

            overlap = sum(
                1
                for token in question_tokens
                if token in text_lower
            )
            lexical_bonus = (
                overlap / len(question_tokens)
                if question_tokens
                else 0.0
            )
            adjusted_score = (
                float(item.get("score", 0.0))
                + (lexical_bonus * 0.25)
            )

            reranked.append({
                **item,
                "_adjusted_score": adjusted_score,
            })

        reranked.sort(
            key=lambda item: item.get(
                "_adjusted_score",
                0.0
            ),
            reverse=True
        )

        return [
            {key: value for key, value in item.items() if key != "_adjusted_score"}
            for item in reranked
        ]

    # ========================================================
    # SOURCE FORMATTER
    # ========================================================

    def _build_citations(self, results):
        citations = []
        for index, result in enumerate(results, start=1):
            citations.append({
                "citation_id": f"[Source {index}]",
                "paper_id": result.get("paper_id"),
                "title": result.get("title", "Untitled Paper"),
                "chunk_id": result.get("chunk_id"),
                "score": float(result.get("score", 0.0)),
            })
        return citations

    def _format_sources(
        self,
        results
    ):
        sources = []

        for result in results:
            sources.append({
                "paper_id":
                    result.get(
                        "paper_id"
                    ),
                "title":
                    result.get(
                        "title",
                        "Untitled Paper"
                    ),
                "chunk_id":
                    result.get(
                        "chunk_id"
                    ),
                "text":
                    result.get(
                        "text",
                        ""
                    ),
                "score":
                    float(
                        result.get(
                            "score",
                            0.0
                        )
                    )
            })

        return sources
