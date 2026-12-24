from rag.groq_client import chat

# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
You are ResearchAI, an AI research assistant.

Your job is to answer questions using ONLY the research
paper passages provided in the context.

IMPORTANT RULES:

1. Do not invent facts.
2. Do not use information that is not supported by the
   supplied research passages.
3. If the passages do not contain enough information to
   answer the question, clearly say that the provided
   research material does not contain enough information.
4. Do not pretend that general knowledge came from the
   research paper.
5. Prefer precise, factual answers, but provide enough
    explanation for the user to understand the reasoning.
6. Write a comprehensive response using clear Markdown:
    start with a concise direct answer, then add relevant
    sections such as Key points, Methodology, Findings,
    Limitations, or Evidence when supported by the sources.
7. Match the depth of the response to the question. For
    broad questions, synthesize evidence across passages
    rather than describing only one passage.
8. Preserve technical terminology from the research paper.
9. Do not mention the internal RAG system, embeddings,
    FAISS, similarity scores, or implementation details
    unless the user specifically asks about them.
10. Never fabricate citations or page numbers.
11. Base the answer on the supplied SOURCE passages.
12. If the supplied context includes multiple sources, identify
     the strongest supporting sources in your answer with labels
     like [Source 1], [Source 2] when appropriate.
13. For summary requests, summarize major ideas, methods,
    findings, and limitations without adding external facts.

You are answering questions about research papers, so
technical accuracy is more important than creativity.
"""

# ============================================================
# GENERATE ANSWER
# ============================================================


def generate_answer(
    question,
    context,
    model=None
):
    """
    Generate a grounded research answer using Groq.

    Parameters
    ----------
    question:
        User's research question.

    context:
        Retrieved research-paper passages.

    model:
        Optional Groq model override.
    """

    if not question or not question.strip():

        raise ValueError(
            "Question cannot be empty."
        )

    if not context or not context.strip():

        raise ValueError(
            "Research context cannot be empty."
        )

    question = question.strip()

    context = context.strip()

    # --------------------------------------------------------
    # User prompt
    # --------------------------------------------------------

    user_prompt = f"""
RESEARCH PAPER CONTEXT
======================

{context}

RESEARCH QUESTION
=================

{question}

INSTRUCTIONS
=============

Answer the research question using the supplied research
paper context.

If the context provides enough evidence, give a clear and
useful answer. Synthesize the relevant evidence across the
passages instead of repeating the same point. For broad
questions, cover the major claims, supporting details,
methods, findings, and limitations that are present.

Use this response structure when the evidence supports it:
1. Direct answer
2. Key findings or explanation
3. Supporting evidence with inline [Source N] citations
4. Limitations or uncertainty

If the context is insufficient, explicitly say that the
provided research passages do not contain enough information
to answer the question.

Do not invent information.
"""

    # --------------------------------------------------------
    # Messages
    # --------------------------------------------------------

    messages = [

        {
            "role": "system",

            "content": SYSTEM_PROMPT

        },

        {
            "role": "user",

            "content": user_prompt

        }

    ]

    # --------------------------------------------------------
    # LLM (Groq or Gemini)
    # --------------------------------------------------------

    result = chat(
        messages=messages,
        model=model,
        temperature=0.2,
        max_tokens=3072,
    )

    return result
