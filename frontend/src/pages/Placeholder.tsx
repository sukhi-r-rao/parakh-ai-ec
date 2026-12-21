import { Link } from "react-router";

interface Props {
  title: string;
  missing?: boolean;
}

/** Pages whose build comes later, and the page for an unknown address. */
export default function Placeholder({ title, missing = false }: Props) {
  return (
    <section className="mx-auto max-w-xl space-y-6 py-24">
      <h1 className="serif text-5xl">{missing ? "Nothing to test here." : title}</h1>
      <p className="text-ink2">
        {missing ? "There is no page at this address." : "This page is not built yet."}
      </p>
      <Link to="/" className="btn btn-primary btn-s">
        Back to the home page
      </Link>
    </section>
  );
}
