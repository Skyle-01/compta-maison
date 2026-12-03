/** An operation's free-text note (set with a manual assignment), shown after its label; nothing
 *  without one. `className` sizes or spaces it for its list. */
export default function OperationNote({ note, className = "" }: { note: string | null; className?: string }) {
  if (!note?.trim()) return null;
  return <span className={`italic text-zinc-500 ${className}`}>- {note.trim()}</span>;
}
