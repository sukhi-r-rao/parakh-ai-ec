import { useEffect, useMemo, useRef } from "react";
import { Helmet } from "react-helmet-async";
import { Link, useOutletContext } from "react-router";
import StatusIcon from "../components/StatusIcon";
import { copy } from "../content/copy";
import { detectTier } from "../lib/device";
import { LABELS } from "../lib/labels";
import Doubt from "../sections/film/scenes/Doubt";
import Hero from "../sections/film/scenes/Hero";
import Kinds from "../sections/film/scenes/Kinds";
import Story from "../sections/film/Story";

const section = "border-t border-line py-14 md:py-20";
const heading = "serif text-[clamp(28px,3.4vw,40px)] leading-tight";

/** Fades each `.reveal` block in the first time it is scrolled to. Without JS support, all show. */
function useReveal() {
  const root = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!("IntersectionObserver" in window)) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.classList.add("reveal-in");
          observer.unobserve(entry.target);
        }
      },
      { threshold: 0.15 },
    );
    root.current?.querySelectorAll(".reveal").forEach((element) => {
      element.classList.add("reveal-wait");
      observer.observe(element);
    });
    return () => observer.disconnect();
  }, []);
  return root;
}

/** Two scroll animations (the lens opening, the file types sliding by), then calm sections. */
export default function Landing() {
  const root = useReveal();
  const theme = useOutletContext<string>();
  const tier = useMemo(() => detectTier(), []);
  return (
    <div ref={root}>
      <Helmet>
        <title>Parakh AI · Deepfake and voice-scam checker</title>
      </Helmet>

      <Story
        tier={tier}
        theme={theme}
        scenes={[
          {
            id: "top",
            name: "Parakh",
            len: 0.6,
            node: (progress) => <Hero progress={progress} tier={tier} dark={theme === "stone"} />,
          },
          { id: "problem", name: "The problem", len: 1.2, node: () => <Doubt /> },
        ]}
      />
      <Story
        tier={tier}
        theme={theme}
        scenes={[{ id: "kinds", name: "What it checks", len: 2.6, node: () => <Kinds /> }]}
      />

      <div className="mx-auto max-w-[1168px] px-5 md:px-6">
        <section aria-labelledby="answers" className={`${section} reveal`}>
          <h2 id="answers" className={heading}>
            Three possible answers
          </h2>
          <ul className="mt-8 grid gap-5 md:grid-cols-3">
            {copy.honest.outcomes.map((outcome) => {
              const key = outcome.key as keyof typeof LABELS;
              return (
                <li key={key} className="card lift p-6">
                  <StatusIcon label={key} size={24} />
                  <h3 className="mt-3 font-semibold">{LABELS[key].text}</h3>
                  <p className="mt-2 text-ink2">{outcome.meaning}</p>
                </li>
              );
            })}
          </ul>
        </section>

        <section className={`${section} reveal grid gap-12 md:grid-cols-2`}>
          <div>
            <h2 className={heading}>{copy.trust.cantTitle}</h2>
            <ul className="mt-6 grid gap-3 text-ink2">
              {copy.trust.cant.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
          <div>
            <h2 className={heading}>{copy.trust.keepTitle}</h2>
            <ul className="mt-6 grid gap-3 text-ink2">
              {copy.trust.keep.slice(0, 2).map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        </section>

        <section className={`${section} reveal text-center`}>
          <h2 className={heading}>{copy.trust.close}</h2>
          <Link to="/analyse" className="btn btn-primary mt-8 inline-flex">
            {copy.hero.primary}
          </Link>
        </section>
      </div>
    </div>
  );
}
