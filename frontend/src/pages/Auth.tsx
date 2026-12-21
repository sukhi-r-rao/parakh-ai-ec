import { useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Eye, EyeOff, FileSearch, LockKeyhole, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Helmet } from "react-helmet-async";
import { Link, Navigate, useNavigate } from "react-router";
import { signIn, useSession } from "../api/session";
import Logo from "../components/Logo";
import { useTheme } from "../lib/theme";

const POINTS = [
  [
    FileSearch,
    "Check voice notes, photos, videos and text",
    "Each result shows its evidence, not just a verdict.",
  ],
  [LockKeyhole, "Your history, kept private", "Only you can open results saved to your account."],
  [
    ShieldCheck,
    "Honest about its limits",
    "Parakh reports indicators. It cannot prove who made a file.",
  ],
] as const;

/** `/login` and `/register`: a split-screen sign-in with the server's validation messages. */
export default function Auth({ mode }: { mode: "login" | "register" }) {
  const creating = mode === "register";
  const session = useSession();
  const navigate = useNavigate();
  const client = useQueryClient();
  useTheme();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [shown, setShown] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setError("");
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim()))
      return setError("Enter a valid email address.");
    if (creating && password.length < 8) return setError("Use at least 8 characters.");
    if (!password) return setError("Enter your password.");
    setBusy(true);
    try {
      await signIn(mode, email.trim(), password);
      void client.invalidateQueries({ queryKey: ["history"] });
      navigate("/analyse");
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (session) return <Navigate to="/analyse" replace />;

  return (
    <div className="grid min-h-dvh lg:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)]">
      <Helmet>
        <title>{creating ? "Create account" : "Sign in"} · Parakh AI</title>
        <meta name="robots" content="noindex, nofollow" />
      </Helmet>
      <main id="content" className="flex flex-col px-6 py-8 md:px-12">
        <div className="flex items-center justify-between">
          <Link to="/" aria-label="Parakh AI home">
            <Logo />
          </Link>
          <Link to="/analyse" className="abtn abtn-ghost abtn-s">
            <ArrowLeft size={15} aria-hidden="true" />
            Back to app
          </Link>
        </div>

        <div className="mx-auto flex w-full max-w-[400px] flex-1 flex-col justify-center py-12">
          <h1 className="text-[28px] font-semibold tracking-tight">
            {creating ? "Create your account" : "Welcome back"}
          </h1>
          <p className="mt-2 text-sm text-ink2">
            {creating
              ? "Keep your checks and reopen them on any visit."
              : "Sign in to see your saved checks."}{" "}
            You do not need an account to check a file.
          </p>
          <form noValidate onSubmit={submit} className="mt-8 grid gap-5">
            <label className="block text-sm font-medium">
              Email
              <input
                type="email"
                name="email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="field mt-2"
              />
            </label>
            <div>
              <label className="block text-sm font-medium" htmlFor="password">
                Password
              </label>
              <div className="relative mt-2">
                <input
                  id="password"
                  type={shown ? "text" : "password"}
                  name="password"
                  autoComplete={creating ? "new-password" : "current-password"}
                  maxLength={128}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className="field !pr-12"
                />
                <button
                  type="button"
                  onClick={() => setShown(!shown)}
                  aria-label={shown ? "Hide password" : "Show password"}
                  aria-pressed={shown}
                  className="abtn abtn-ghost absolute right-1 top-1 size-10 !p-0"
                >
                  {shown ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
              {creating && <p className="mt-2 text-xs text-ink2">At least 8 characters.</p>}
            </div>
            {error && (
              <p role="alert" className="rounded-xl bg-goldsoft p-3 text-sm text-ind">
                {error}
              </p>
            )}
            <button type="submit" className="abtn abtn-primary !min-h-12" disabled={busy}>
              {busy ? "Please wait…" : creating ? "Create account" : "Sign in"}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-ink2">
            {creating ? "Already have an account? " : "New here? "}
            <Link
              to={creating ? "/login" : "/register"}
              className="font-medium text-ink underline underline-offset-4"
            >
              {creating ? "Sign in" : "Create one"}
            </Link>
          </p>
        </div>
        <p className="text-center text-xs text-ink3">
          Parakh AI is a student project and gives automated assessments, not proof.
        </p>
      </main>

      <aside
        aria-hidden="true"
        className="relative hidden overflow-hidden bg-[#0b0c11] p-14 text-[#f3efe7] lg:flex lg:flex-col lg:justify-center"
      >
        <div
          className="pointer-events-none absolute -right-32 -top-32 size-[520px] rounded-full opacity-40 blur-3xl"
          style={{ background: "radial-gradient(circle, #ff5a2c 0%, transparent 65%)" }}
        />
        <div className="relative max-w-md">
          <p className="text-xs font-semibold uppercase tracking-widest text-[#ff6a3d]">
            Parakh AI
          </p>
          <p className="serif mt-4 text-[44px] leading-[1.05]">
            Pause before you trust a voice, a photo or a video.
          </p>
          <ul className="mt-12 space-y-7">
            {POINTS.map(([Icon, title, body]) => (
              <li key={title} className="flex gap-4">
                <span className="grid size-10 flex-none place-items-center rounded-xl border border-white/15 bg-white/5">
                  <Icon size={18} strokeWidth={1.5} />
                </span>
                <span>
                  <span className="block font-medium">{title}</span>
                  <span className="mt-0.5 block text-sm text-[#a7a9b6]">{body}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
      </aside>
    </div>
  );
}
