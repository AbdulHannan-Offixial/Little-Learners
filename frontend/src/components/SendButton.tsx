type Props = {
  disabled?: boolean;
  loading?: boolean;
  onClick: () => void;
  label?: string;
};

/** Playful gradient send control with paper-plane icon and loading state. */
export function SendButton({
  disabled = false,
  loading = false,
  onClick,
  label = "Make my lesson",
}: Props) {
  const blocked = disabled || loading;

  return (
    <button
      type="button"
      className={"send-btn" + (loading ? " is-loading" : "")}
      disabled={blocked}
      onClick={() => {
        if (blocked) return;
        onClick();
      }}
      aria-label={loading ? "Making your lesson" : label}
      aria-busy={loading}
    >
      <span className="send-btn-glow" aria-hidden="true" />
      {loading ? (
        <span className="send-btn-spinner" aria-hidden="true" />
      ) : (
        <svg
          className="send-btn-icon"
          viewBox="0 0 24 24"
          width="22"
          height="22"
          aria-hidden="true"
        >
          <path
            fill="currentColor"
            d="M3.4 20.6 21 12 3.4 3.4l.1 6.8L15 12 3.5 13.8z"
          />
        </svg>
      )}
    </button>
  );
}
