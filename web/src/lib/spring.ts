/* Damped harmonic spring integrator running on 4x sub-stepped requestAnimationFrame with zero idle CPU. */

export interface SpringChannel {
  x: number;
  v: number;
  t: number;
  k: number;
  c: number;
}

export interface SpringJob {
  springs: SpringChannel[];
  onUpdate: () => void;
  onDone?: () => void;
}

const activeSprings = new Set<SpringJob>();
let springRaf = 0;
let lastFrameTs = 0;

function prefersReducedMotion(): boolean {
  return Boolean(
    typeof window !== "undefined" &&
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
}

function tickSprings(ts: number): void {
  springRaf = 0;
  const rawDt = lastFrameTs ? Math.min(0.05, (ts - lastFrameTs) / 1000) : 1 / 60;
  lastFrameTs = ts;
  const subDt = rawDt / 4;
  const reduced = prefersReducedMotion();

  activeSprings.forEach((job) => {
    let alive = false;
    for (let i = 0; i < job.springs.length; i++) {
      const s = job.springs[i];
      if (reduced) {
        s.x = s.t;
        s.v = 0;
        continue;
      }
      for (let step = 0; step < 4; step++) {
        const a = -s.k * (s.x - s.t) - s.c * s.v;
        s.v += a * subDt;
        s.x += s.v * subDt;
      }
      if (Math.abs(s.x - s.t) > 0.05 || Math.abs(s.v) > 0.05) {
        alive = true;
      } else {
        s.x = s.t;
        s.v = 0;
      }
    }
    job.onUpdate();
    if (!alive) {
      activeSprings.delete(job);
      job.onDone?.();
    }
  });

  if (activeSprings.size > 0) {
    springRaf = requestAnimationFrame(tickSprings);
  } else {
    lastFrameTs = 0;
  }
}

export function makeSpring(x: number, k = 300, c = 24): SpringChannel {
  return { x, v: 0, t: x, k, c };
}

export function runSpringJob(job: SpringJob): SpringJob {
  activeSprings.add(job);
  if (!springRaf) {
    lastFrameTs = 0;
    springRaf = requestAnimationFrame(tickSprings);
  }
  return job;
}

export function stopSpringJob(job: SpringJob | null | undefined): void {
  if (job) activeSprings.delete(job);
}
