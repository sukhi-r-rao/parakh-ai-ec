import { Link } from "react-router";

interface Props {
  title: string;
  missing?: boolean;
}

export default function Placeholder({ title, missing = false }: Props) {
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-slate-700">
        {missing ? "There is no page at this address." : "This page is not built yet."}
      </p>
      <Link to="/" className="text-accent underline">
        Back to the home page
      </Link>
    </section>
  );
}
