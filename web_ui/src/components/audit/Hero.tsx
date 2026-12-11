"use client";

import { Icon, LogoMark } from "@/components/design/icons";

function HeroParticles() {
  return (
    <div className="hero-particles" aria-hidden="true">
      {Array.from({ length: 26 }).map((_, index) => (
        <span
          className={index % 4 === 0 ? "warm" : index % 3 === 0 ? "bright" : ""}
          key={index}
          style={{
            animationDelay: `${index * -0.61}s`,
            animationDuration: `${7 + (index % 6) * 1.4}s`,
            left: `${(index * 37 + 9) % 98}%`,
            top: `${(index * 53 + 7) % 92}%`,
          }}
        />
      ))}
    </div>
  );
}

export function Hero() {
  return (
    <section className="hero shell" id="top">
      <HeroParticles />

      <div className="hero-copy">
        <div className="eyebrow-row">
          <span className="eyebrow">RUNTIME SECURITY FOR AI AGENTS</span>
          <span className="pill">Zero-trust by design</span>
        </div>
        <h1>
          Trust is
          <br />
          <em>earned before access.</em>
        </h1>
        <p>
          CanaryEye isolates and evaluates every MCP server in a controlled
          environment, detects unsafe behavior, and issues cryptographically signed
          evidence before your agent connects.
        </p>
        <div className="hero-actions">
          <a className="button primary" href="#connect">
            Audit an MCP server <Icon name="arrow" />
          </a>
          <a className="text-link" href="#how">
            Explore the workflow <span>↘</span>
          </a>
        </div>
      </div>

      <div className="hero-art hero-eye-stage" aria-hidden="true">
        <span className="eye-label label-top">AUTONOMOUS DEFENSE / WATCHING</span>
        <div className="hero-eye-aura" />
        <div className="hero-eye">
          <div className="eye-lid lid-top" />
          <div className="eye-lid lid-bottom" />
          <div className="eye-white">
            <div className="iris-rings">
              <span />
              <span />
              <span />
            </div>
            <div className="hero-iris">
              <div className="iris-ticks" />
              <div className="hero-pupil">
                <LogoMark compact />
                <span className="pupil-scan" />
              </div>
              <span className="iris-glint" />
            </div>
          </div>
        </div>
        <div className="eye-readout readout-one">
          <i /> THREAT SURFACE <strong>08</strong>
        </div>
        <div className="eye-readout readout-two">
          <i /> CANARY ACTIVE <strong>LIVE</strong>
        </div>
        <span className="eye-label label-bottom">CONTINUOUS MCP OBSERVATION</span>
      </div>
    </section>
  );
}
