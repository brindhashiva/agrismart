type Tone = "ok" | "unavailable" | "planned" | "checking";

const TONE_CLASS: Record<Tone, string> = {
  ok: "badge badge--ok",
  unavailable: "badge badge--unavailable",
  planned: "badge badge--planned",
  checking: "badge badge--checking",
};

export interface StatusBadgeProps {
  tone: Tone;
  label: string;
}

export function StatusBadge({ tone, label }: StatusBadgeProps) {
  return <span className={TONE_CLASS[tone]}>{label}</span>;
}
