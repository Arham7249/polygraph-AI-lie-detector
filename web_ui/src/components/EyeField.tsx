const COSMIC_EYES = [
  { left: "5%", top: "16%", size: 56 },
  { left: "88%", top: "12%", size: 34 },
  { left: "76%", top: "34%", size: 74 },
  { left: "12%", top: "43%", size: 30 },
  { left: "91%", top: "58%", size: 52 },
  { left: "3%", top: "72%", size: 78 },
  { left: "68%", top: "82%", size: 38 },
  { left: "29%", top: "91%", size: 46 },
  { left: "48%", top: "24%", size: 24 },
  { left: "56%", top: "66%", size: 28 },
];

/**
 * Decorative eye nebula behind the page.
 *
 * Scroll parallax is driven by CSS scroll-driven animations
 * (`animation-timeline: scroll(root)`), so nothing here runs on the main thread
 * while the user scrolls. Browsers without scroll timelines simply render the
 * field without parallax.
 */
export function EyeField() {
  return (
    <div className="eye-field" aria-hidden="true">
      <div className="eye-nebula">
        <span>
          <i />
        </span>
      </div>
      <div className="canary-flight">
        {Array.from({ length: 7 }).map((_, index) => (
          <span key={index} style={{ animationDelay: `${index * -1.35}s` }} />
        ))}
      </div>
      {COSMIC_EYES.map((eye, index) => (
        <span
          className="cosmic-eye"
          key={`${eye.left}-${eye.top}`}
          style={{ left: eye.left, top: eye.top, width: eye.size }}
        >
          <i style={{ animationDelay: `${index * -0.37}s` }} />
        </span>
      ))}
    </div>
  );
}
