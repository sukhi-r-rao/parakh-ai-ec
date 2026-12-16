import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router";
import ErrorBoundary from "./components/ErrorBoundary";
import Layout from "./components/Layout";
import Analyse from "./pages/Analyse";
import Placeholder from "./pages/Placeholder";
import Progress from "./pages/Progress";
import Results from "./pages/Results";

const Landing = lazy(() => import("./pages/Landing"));
const About = lazy(() => import("./pages/About"));
const Privacy = lazy(() => import("./pages/Privacy"));

/** Routes from frontend specification section 9. */
const PLACEHOLDERS = [
  { path: "/history", title: "History" },
  { path: "/login", title: "Sign in" },
  { path: "/register", title: "Create account" },
  { path: "/admin", title: "Admin" },
];

const later = (page: React.ReactNode) => (
  <Suspense fallback={<div className="skeleton h-64" />}>{page}</Suspense>
);

export default function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route path="/" element={later(<Landing />)} />
        <Route element={<Layout />}>
          <Route path="/analyse" element={<Analyse />} />
          <Route path="/jobs/:id" element={<Progress />} />
          <Route path="/results/:id" element={<Results />} />
          <Route path="/about" element={later(<About />)} />
          <Route path="/privacy" element={later(<Privacy />)} />
          {PLACEHOLDERS.map(({ path, title }) => (
            <Route key={path} path={path} element={<Placeholder title={title} />} />
          ))}
          <Route path="*" element={<Placeholder title="Page not found" missing />} />
        </Route>
      </Routes>
    </ErrorBoundary>
  );
}
