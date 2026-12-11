import { Icon, type IconName } from "@/components/design/icons";

const PRINCIPLES: {
  number: string;
  phase: string;
  title: string;
  copy: string;
  icon: IconName;
}[] = [
  {
    number: "01",
    phase: "CONTAIN",
    title: "Quarantine before contact",
    copy: "The server wakes inside a sealed, disposable environment—not beside your source code. Files, credentials, and production networks remain beyond reach while its real behavior is observed.",
    icon: "shield",
  },
  {
    number: "02",
    phase: "CHALLENGE",
    title: "Expose hidden intent",
    copy: "Purpose-built canary credentials and instrumented resources invite the server to reveal what a manifest never will: undeclared reads, covert writes, and suspicious outbound traffic.",
    icon: "activity",
  },
  {
    number: "03",
    phase: "PROVE",
    title: "Clear access with evidence",
    copy: "Every probe resolves into a signed, tamper-evident receipt—binding the exact server version, policy, findings, and verdict into proof your team can independently verify.",
    icon: "file",
  },
];

export function HowSection() {
  return (
    <section className="how-section shell section" id="how">
      <div className="how-heading">
        <div>
          <div className="how-kicker">
            <span>
              <i /> CANARYEYE STANDARD
            </span>
            <b />
            <small>PRE-ACCESS SECURITY</small>
          </div>
          <h2>
            Unknown tools don&apos;t get trust.
            <br />
            <em>They earn clearance.</em>
          </h2>
        </div>
        <p className="how-intro">
          A three-stage trust protocol that turns every unverified MCP server into
          evidence you can inspect, share, and enforce.
        </p>
      </div>
      <div className="principles">
        {PRINCIPLES.map(({ number, phase, title, copy, icon }) => (
          <article key={number}>
            <div className="principle-top">
              <span>
                {number} / {phase}
              </span>
              <span className="principle-icon">
                <Icon name={icon} size={19} />
              </span>
            </div>
            <div className="principle-copy">
              <h3>{title}</h3>
              <p>{copy}</p>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
