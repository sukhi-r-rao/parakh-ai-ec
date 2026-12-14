import { Link } from "react-router";

const MODALITIES = [
  { name: "Audio", text: "Voice notes and calls saved as files, with a family voice check." },
  { name: "Image", text: "Fully AI-generated pictures, with a map of what influenced the model." },
  { name: "Video", text: "Face manipulation, frame by frame, plus the audio track." },
  { name: "Text", text: "English writing only. Low reliability: the weakest signal here." },
];

const STEPS = [
  { title: "Upload", text: "Add the file or paste the text you received." },
  { title: "Check", text: "Specialist models look for signs of AI generation." },
  { title: "Read the evidence", text: "See the result, why it was given and how sure it is." },
];

const LIMITS = [
  "It does not prove who created a file, or certify that it is untouched.",
  "It can miss content from AI tools, especially new ones.",
  "It does not decide whether what the content claims is true.",
  "Missing metadata is not proof that something was faked.",
];

const card = "rounded-card border border-slate-200 bg-white p-6";

export default function Landing() {
  return (
    <div className="space-y-12">
      <section className="max-w-2xl space-y-6">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
          Know before you trust.
        </h1>
        <p className="text-lg text-slate-700">
          An AI verification assistant for India that looks for deepfakes and voice-clone scams,
          handles forwarded and compressed media, and says &ldquo;I&rsquo;m not sure&rdquo; instead
          of guessing.
        </p>
        <Link
          to="/analyse"
          className="inline-block rounded-lg bg-accent px-6 py-3 font-semibold text-white hover:bg-accent-strong"
        >
          Analyse a file
        </Link>
      </section>

      <section aria-labelledby="checks">
        <h2 id="checks" className="mb-4 text-xl font-semibold">
          What it checks
        </h2>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {MODALITIES.map(({ name, text }) => (
            <li key={name} className={card}>
              <h3 className="mb-2 font-semibold">{name}</h3>
              <p className="text-sm text-slate-700">{text}</p>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="how">
        <h2 id="how" className="mb-4 text-xl font-semibold">
          How it works
        </h2>
        <ol className="grid gap-4 sm:grid-cols-3">
          {STEPS.map(({ title, text }, index) => (
            <li key={title} className={card}>
              <h3 className="mb-2 font-semibold">
                {index + 1}. {title}
              </h3>
              <p className="text-sm text-slate-700">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        <section aria-labelledby="limits" className={card}>
          <h2 id="limits" className="mb-4 text-xl font-semibold">
            What it cannot do
          </h2>
          <ul className="list-disc space-y-2 pl-4 text-sm text-slate-700">
            {LIMITS.map((limit) => (
              <li key={limit}>{limit}</li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="privacy" className={card}>
          <h2 id="privacy" className="mb-4 text-xl font-semibold">
            Your privacy
          </h2>
          <p className="text-sm text-slate-700">
            Uploaded files are deleted after 24 hours. They are not sent to any outside service: the
            models run on the project&rsquo;s own machines.
          </p>
        </section>
      </div>
    </div>
  );
}
