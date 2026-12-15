import { useEffect, useRef, useState } from "react";
import type { CSSProperties } from "react";

export const clinicalColors: Record<string, string> = {
  "Pathogenic / likely": "#fb8297",
  "Benign / likely": "#42d9aa",
  Uncertain: "#f6c66e",
  Conflicting: "#b59aff",
  "Other / not provided": "#91a4be",
};

export const spectrum = [
  "#40d9e8", "#779dff", "#ad91ff", "#f18abf",
  "#f5bb78", "#55d8af", "#80b8ff", "#c5a0ef",
];

/** Animate a metric from its previous displayed value when it becomes visible. */
export function AnimatedNumber({ value }: { value: number }) {
  const node = useRef<HTMLSpanElement>(null);
  const current = useRef(0);
  const [visible, setVisible] = useState(false);
  const [display, setDisplay] = useState(0);
  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setVisible(true);
        observer.disconnect();
      }
    });
    if (node.current) observer.observe(node.current);
    return () => observer.disconnect();
  }, []);
  useEffect(() => {
    if (!visible) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      current.current = value;
      setDisplay(value);
      return;
    }
    const start = performance.now();
    const from = current.current;
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / 1050);
      current.current = Math.round(from + (value - from) * (1 - (1 - progress) ** 3));
      setDisplay(current.current);
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, visible]);
  return (
    <span ref={node} aria-label={value.toLocaleString("en-US")}>
      {display.toLocaleString("en-US")}
    </span>
  );
}

/** A decorative rotating helix, not a reconstruction of a biological sequence. */
export function Helix() {
  return (
    <div className="helix-stage" aria-hidden="true">
      <div className="orbit orbit-a" />
      <div className="orbit orbit-b" />
      <div className="helix">
        {Array.from({ length: 32 }, (_, index) => (
          <div
            className="helix-rung"
            key={index}
            style={{
              "--phase": `${index * -0.165}s`,
              "--x": `${index * 100 / 31}%`,
              "--angle": `${index * 28}deg`,
            } as CSSProperties}
          >
            <i />
            <b />
          </div>
        ))}
      </div>
      <span className="helix-coordinate">DNA / 01</span>
      <span className="helix-coordinate bottom">MOLECULAR VIEW</span>
    </div>
  );
}

/** Reveal sections once without hiding content when reduced motion is requested. */
export function useSectionReveal(ready: boolean) {
  useEffect(() => {
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("revealed");
          observer.unobserve(entry.target);
        }
      }
    }, { threshold: 0.08 });
    document.querySelectorAll(".panel, .metrics article").forEach((element) => {
      observer.observe(element);
    });
    return () => observer.disconnect();
  }, [ready]);
}


/** Render the navigation symbol without an external icon dependency. */
export function NavIcon({ kind }: { kind: string }) {
  const paths: Record<string, string> = {
    overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    atlas: "M5 3v18 M10 7v14 M15 3v18 M20 11v10",
    explorer: "M4 5h16 M4 10h16 M4 15h10 M4 20h10 M17 15l4 4 M21 15l-4 4",
    provenance: "M6 3h9l4 4v14H6z M14 3v5h5 M9 12h7 M9 16h7",
  };
  return (
    <svg
      width="19"
      height="19"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[kind]} />
    </svg>
  );
}
