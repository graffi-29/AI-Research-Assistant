const API_BASE = (
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000/api"
).replace(/\/$/, "");

async function request(
  endpoint,
  options = {}
) {
  const controller =
    new AbortController();

  const timeout =
    window.setTimeout(
      () =>
        controller.abort(),
      options.timeout ?? 60000
    );

  const url =
    `${API_BASE}${endpoint}`;

  const isForm =
    options.body instanceof
    FormData;

  const headers = {
    ...(isForm
      ? {}
      : {
          "Content-Type":
            "application/json",
        }),

    ...(options.headers || {}),
  };

  try {
    const response =
      await fetch(url, {
        ...options,
        headers,
        signal:
          options.signal ||
          controller.signal,
      });

    const contentType =
      response.headers.get(
        "content-type"
      ) || "";

    const data =
      contentType.includes(
        "application/json"
      )
        ? await response.json()
        : await response.text();

    if (!response.ok) {
      let message =
        "Request failed.";

      if (
        typeof data === "string" &&
        data
      ) {
        message = data;
      } else if (data?.detail) {
        message =
          typeof data.detail ===
          "string"
            ? data.detail
            : JSON.stringify(
                data.detail
              );
      } else if (data?.message) {
        message =
          data.message;
      }

      const error =
        new Error(message);

      error.status =
        response.status;

      error.data = data;

      throw error;
    }

    return data;
  } catch (error) {
    if (
      error?.name ===
      "AbortError"
    ) {
      throw new Error(
        "The request timed out. The backend may still be processing the paper or model response."
      );
    }

    if (
      error instanceof TypeError
    ) {
      throw new Error(
        "Cannot connect to the backend. Make sure FastAPI is running on port 8000."
      );
    }

    throw error;
  } finally {
    window.clearTimeout(
      timeout
    );
  }
}

/* ============================================================
   HEALTH
============================================================ */

export function getHealth() {
  return request(
    "/health",
    {
      timeout: 15000,
    }
  );
}

export function getDashboardStats() {
  return request(
    "/dashboard/stats",
    {
      timeout: 15000,
    }
  );
}

/* ============================================================
   PAPERS
============================================================ */

export function getPapers() {
  return request("/papers");
}

export function getPaper(
  paperId
) {
  return request(
    `/papers/${encodeURIComponent(
      paperId
    )}`
  );
}

export function getPaperText(
  paperId
) {
  return request(
    `/papers/${encodeURIComponent(
      paperId
    )}/text`,
    {
      timeout: 30000,
    }
  );
}

export function getPaperPassage(
  paperId,
  chunkId
) {
  return request(
    `/papers/${encodeURIComponent(
      paperId
    )}/passages/${encodeURIComponent(
      chunkId
    )}`,
    {
      timeout: 30000,
    }
  );
}

export async function uploadPaper(
  file,
  onProgress
) {
  if (!file) {
    throw new Error(
      "Please select a PDF file."
    );
  }

  if (
    file.type &&
    file.type !==
      "application/pdf" &&
    !file.name
      .toLowerCase()
      .endsWith(".pdf")
  ) {
    throw new Error(
      "Only PDF files are supported."
    );
  }

  if (onProgress) {
    onProgress(5);
  }

  const formData =
    new FormData();

  formData.append(
    "file",
    file
  );

  const result =
    await request(
      "/papers/upload",
      {
        method: "POST",
        body: formData,
        timeout: 180000,
      }
    );

  if (onProgress) {
    onProgress(100);
  }

  return result;
}

export function deletePaper(
  paperId
) {
  return request(
    `/papers/${encodeURIComponent(
      paperId
    )}`,
    {
      method: "DELETE",
      timeout: 60000,
    }
  );
}

/* ============================================================
   SEARCH
============================================================ */

export function semanticSearch({
  query,
  topK = 24,
  paperId = null,
  minScore = null,
}) {
  return request(
    "/search",
    {
      method: "POST",

      body: JSON.stringify({
        query,
        top_k: topK,
        paper_id:
          paperId || null,
        min_score:
          minScore,
      }),
    }
  );
}

export function getSearchStatus() {
  return request(
    "/search/status",
    {
      timeout: 15000,
    }
  );
}

export function getSearchHealth() {
  return request(
    "/search/health",
    {
      timeout: 15000,
    }
  );
}

export function rebuildSearchIndex() {
  return request(
    "/search/rebuild",
    {
      method: "POST",
      timeout: 180000,
    }
  );
}

/* ============================================================
   AI ASSISTANT
============================================================ */

export function askAssistant({
  question,
  topK = 24,
  paperId = null,
  minScore = null,
}) {
  return request(
    "/assistant/ask",
    {
      method: "POST",

      body: JSON.stringify({
        question,
        top_k: topK,
        paper_id:
          paperId || null,
        min_score:
          minScore,
      }),

      timeout: 180000,
    }
  );
}

export function summarizePapers({
 paperIds = [],
 question = null,
}) {
 return request(
   "/assistant/summarize",
   {
     method: "POST",
     body: JSON.stringify({
       paper_ids: paperIds,
       question,
     }),
     timeout: 180000,
   }
 );
}

export function comparePapers({
 paperIds = [],
 question = null,
}) {
 return request(
   "/assistant/compare",
   {
     method: "POST",
     body: JSON.stringify({
       paper_ids: paperIds,
       question,
     }),
     timeout: 180000,
   }
 );
}

export function evaluateAnswer({
 question,
 answer,
 sources = [],
}) {
 return request(
   "/assistant/evaluate",
   {
     method: "POST",
     body: JSON.stringify({
       question,
       answer,
       sources,
     }),
     timeout: 120000,
   }
 );
}

/* ============================================================
   HELPERS
============================================================ */

export function getApiBase() {
  return API_BASE;
}

export function normalizePaper(
  item
) {
  if (!item) {
    return null;
  }

  return {
    id:
      item.id ||
      item.paper_id ||
      item.paperId ||
      "",

    title:
      item.title ||
      item.filename ||
      "Untitled Research Paper",

    filename:
      item.filename ||
      item.name ||
      "Unknown file",

    pages: Number(
      item.pages ??
        item.page_count ??
        0
    ),

    characters: Number(
      item.characters ??
        item.character_count ??
        item.text_length ??
        0
    ),

    chunks: Number(
      item.chunks ??
        item.chunk_count ??
        0
    ),

    uploaded_at:
      item.uploaded_at ||
      item.created_at ||
      item.createdAt ||
      null,

    created_at:
      item.created_at ||
      item.createdAt ||
      item.uploaded_at ||
      null,

    stored_filename:
      item.stored_filename ||
      "",

    text_preview:
      item.text_preview ||
      item.preview ||
      "",

    indexed:
      Boolean(item.indexed),
  };
}

export function normalizePapersResponse(
  data
) {
  const papers =
    Array.isArray(data)
      ? data
      : Array.isArray(
          data?.papers
        )
        ? data.papers
        : [];

  return papers
    .map(normalizePaper)
    .filter(
      (paper) => paper?.id
    );
}

export function normalizePaperResponse(
  data
) {
  if (!data) {
    return null;
  }

  return normalizePaper(
    data.paper ||
      data.data ||
      data
  );
}

export function extractPaperText(
  data
) {
  if (!data) {
    return "";
  }

  const paper =
    data.paper ||
    data.data ||
    data;

  return (
    paper.text ||
    paper.full_text ||
    data.text ||
    data.full_text ||
    ""
  );
}

export function formatNumber(
  value
) {
  return new Intl.NumberFormat(
    "en-IN"
  ).format(
    Number(value || 0)
  );
}

export function formatDate(
  date
) {
  if (!date) {
    return "Recently";
  }

  const parsed =
    new Date(date);

  if (
    Number.isNaN(
      parsed.getTime()
    )
  ) {
    return "Recently";
  }

  return parsed.toLocaleDateString(
    "en-IN",
    {
      day: "numeric",
      month: "short",
      year: "numeric",
    }
  );
}

export function formatRelativeDate(
  date
) {
  if (!date) {
    return "Recently";
  }

  const time =
    new Date(date).getTime();

  if (Number.isNaN(time)) {
    return "Recently";
  }

  const seconds = Math.round(
    (time - Date.now()) / 1000
  );

  const rtf =
    new Intl.RelativeTimeFormat(
      "en",
      {
        numeric: "auto",
      }
    );

  const units = [
    [31536000, "year"],
    [2592000, "month"],
    [604800, "week"],
    [86400, "day"],
    [3600, "hour"],
    [60, "minute"],
  ];

  for (
    const [size, unit] of units
  ) {
    if (
      Math.abs(seconds) >=
      size
    ) {
      return rtf.format(
        Math.round(
          seconds / size
        ),
        unit
      );
    }
  }

  return "just now";
}

export function truncate(
  text,
  length = 180
) {
  if (!text) {
    return "";
  }

  if (text.length <= length) {
    return text;
  }

  return `${text
    .slice(0, length)
    .trim()}…`;
}

export function scorePercent(
  score
) {
  const value =
    Number(score);

  if (
    !Number.isFinite(value)
  ) {
    return "—";
  }

  return `${Math.max(
    0,
    Math.min(
      100,
      value * 100
    )
  ).toFixed(1)}%`;
}