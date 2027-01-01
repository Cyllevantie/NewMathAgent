// A bell curve, a damped oscillation, and a pair of overlapping peaks.
const profiles: Record<string, string> = {
  cumcm: "M3 16 C19 16 21 15 27 7 S38 2 43 9 S52 16 65 16",
  mcm: "M3 10 Q8 -5 15 10 T27 10 Q32 0 38 10 T49 10 Q54 5 59 10 T65 10",
  apmcm: "M3 16 C12 16 13 4 22 7 S30 16 37 9 S46 -1 52 8 S58 16 65 16",
};

export function ContestTrace({ contest }: { contest: string }) {
  const d = profiles[contest];
  if (!d) return null;
  return (
    <svg className="contest-trace" viewBox="0 0 68 20" fill="none" stroke="currentColor"
      strokeLinecap="round" strokeWidth="1.4" aria-hidden="true">
      <path d={d} opacity=".24" />
      <path d={d} pathLength="1" className="trace-stroke" />
      <path d={d} pathLength="1" className="trace-point" strokeWidth="3.6" />
    </svg>
  );
}
