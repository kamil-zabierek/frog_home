export default function Notice({ notice }) {
  if (!notice) return null;
  return <div className={notice.kind}>{notice.text}</div>;
}
