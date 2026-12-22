/** Komunikat błędu (np. z mutacji lub zapytania); nic, gdy błędu nie ma. */
export default function ErrorMessage({ error, prefix }) {
  if (!error) return null;
  const message = typeof error === "string" ? error : error.message;
  return <div className="error">{prefix ? `${prefix}: ${message}` : message}</div>;
}
