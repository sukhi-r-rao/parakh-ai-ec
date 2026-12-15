import { Link } from "react-router";
import SystemStatus from "../../../components/SystemStatus";
import { copy } from "../../../content/copy";
import { site } from "../../../content/site";
import { DISCLAIMER } from "../../../lib/labels";

function Column({ title, items }: { title: string; items: [string, string, boolean?][] }) {
  return (
    <div>
      <h3 className="mono mb-3 text-ink2">{title}</h3>
      <ul className="space-y-1">
        {items
          .filter(([, to]) => to)
          .map(([label, to, external]) => (
            <li key={label}>
              {external ? (
                <a href={to} target="_blank" rel="noopener noreferrer" className="textlink">
                  {label}
                </a>
              ) : to.startsWith("#") ? (
                <a href={to} className="textlink">
                  {label}
                </a>
              ) : (
                <Link to={to} className="textlink">
                  {label}
                </Link>
              )}
            </li>
          ))}
      </ul>
    </div>
  );
}

/** Scene 9: what happens to a file, what Parakh cannot do, one big way in, and the footer. */
export default function Close() {
  return (
    <div className="fwrap !h-auto">
      <div className="grid min-h-[78svh] items-center gap-10 py-10 lg:grid-cols-[1.5fr_1fr]">
        <h2 className="giant text-[clamp(52px,9vw,170px)]">
          Got a file you’re
          <br />
          <em className="text-gold">not sure about?</em>
        </h2>
        <div className="flex flex-col items-start gap-5 lg:items-center">
          <Link to="/analyse" className="orb-cta">
            <span className="text-[clamp(20px,2vw,28px)] leading-tight">
              Check
              <br />a file →
            </span>
          </Link>
          <p className="text-sm text-ink2">{copy.hero.small}</p>
        </div>
      </div>

      <div className="grid gap-10 border-t border-line pt-12 md:grid-cols-2 md:gap-24">
        <div>
          <h3 className="serif text-3xl">{copy.trust.keepTitle}</h3>
          <ul className="mt-5 space-y-3 text-ink2">
            {copy.trust.keep.map((line) => (
              <li key={line} className="border-t border-line pt-3">
                {line}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="serif text-3xl">{copy.trust.cantTitle}</h3>
          <ul className="mt-5 space-y-3 text-ink2">
            {copy.trust.cant.map((line) => (
              <li key={line} className="border-t border-line pt-3">
                {line}
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p className="mt-10 max-w-[96ch] text-sm leading-relaxed text-ink2">
        {DISCLAIMER}{" "}
        <Link to="/privacy" className="text-ink underline decoration-gold underline-offset-4">
          Privacy
        </Link>
      </p>

      <footer className="mt-16 grid gap-10 border-t border-line pt-10 md:grid-cols-4">
        <div>
          <p className="serif text-3xl">Parakh</p>
          <p className="mt-3 text-ink2">{copy.footer.tagline}</p>
          <p className="mt-1 text-sm text-ink2">{copy.footer.note}</p>
        </div>
        <Column
          title="Product"
          items={[
            ["Check a file", "/analyse"],
            ["Telegram bot", "#telegram"],
            ["How it works", "#how"],
          ]}
        />
        <Column
          title="Research"
          items={[
            ["Paper", site.paper, true],
            ["Benchmark", site.benchmark, true],
            ["Code on GitHub", site.github, true],
          ]}
        />
        <Column
          title="Trust"
          items={[
            ["Privacy", "/privacy"],
            ["Limitations", "/about#limits"],
            ["About", "/about"],
          ]}
        />
      </footer>
      <div className="mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-line py-5 text-sm text-ink2">
        <p>© {new Date().getFullYear()} Parakh AI</p>
        <SystemStatus />
      </div>
      <div className="foot-mark" aria-hidden="true">
        Parakh
      </div>
    </div>
  );
}
