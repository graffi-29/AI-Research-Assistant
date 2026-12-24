import {
  Search,
  X,
} from "lucide-react";

export default function SearchBar({
  value,
  onChange,
  onSubmit,
  placeholder = "Search your research...",
  loading = false,
}) {
  return (
    <form
      className="search-panel"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit?.();
      }}
    >
      <Search size={19} />

      <input
        value={value}
        onChange={(event) =>
          onChange(event.target.value)
        }
        placeholder={placeholder}
      />

      {value && (
        <button
          type="button"
          className="search-clear"
          onClick={() => onChange("")}
        >
          <X size={16} />
        </button>
      )}

      <button
        type="submit"
        className="primary-button search-submit"
        disabled={
          loading || !value.trim()
        }
      >
        {loading ? (
          <>
            <span className="button-spinner" />
            Searching
          </>
        ) : (
          "Search"
        )}
      </button>
    </form>
  );
}