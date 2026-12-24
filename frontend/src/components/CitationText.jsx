import { Link } from "react-router-dom";

export default function CitationText({
  text,
  sources = [],
}) {
  const value = String(text || "");
  const citationPattern = /\[Source\s+(\d+)\]/gi;
  const parts = [];
  let lastIndex = 0;
  let match;

  while ((match = citationPattern.exec(value)) !== null) {
    if (match.index > lastIndex) {
      parts.push(value.slice(lastIndex, match.index));
    }

    const sourceIndex = Number(match[1]) - 1;
    const source = sources[sourceIndex];

    if (source?.paper_id) {
      parts.push(
        <Link
          className="inline-citation"
          key={`${match.index}-${source.paper_id}`}
          to={`/paper/${encodeURIComponent(source.paper_id)}?passage=${encodeURIComponent(source.chunk_id ?? "")}&citation=${encodeURIComponent(sourceIndex + 1)}#passage`}
          title={`Open the cited passage in ${source.title || "research paper"}`}
        >
          {match[0]}
        </Link>
      );
    } else {
      parts.push(match[0]);
    }

    lastIndex = citationPattern.lastIndex;
  }

  if (lastIndex < value.length) {
    parts.push(value.slice(lastIndex));
  }

  return parts.length > 0 ? parts : value;
}
