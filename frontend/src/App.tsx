import { Route, Routes } from "react-router";
import Layout from "./components/Layout";
import Analyse from "./pages/Analyse";
import Landing from "./pages/Landing";
import Placeholder from "./pages/Placeholder";
import Progress from "./pages/Progress";
import Results from "./pages/Results";

/** Routes from specification section 17. Pages are filled in by later stages. */
const PLACEHOLDERS = [
  { path: "/history", title: "History" },
  { path: "/login", title: "Sign in" },
  { path: "/register", title: "Create account" },
  { path: "/about", title: "About" },
  { path: "/privacy", title: "Privacy" },
  { path: "/admin", title: "Admin" },
];

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/analyse" element={<Analyse />} />
        <Route path="/jobs/:id" element={<Progress />} />
        <Route path="/results/:id" element={<Results />} />
        {PLACEHOLDERS.map(({ path, title }) => (
          <Route key={path} path={path} element={<Placeholder title={title} />} />
        ))}
        <Route path="*" element={<Placeholder title="Page not found" missing />} />
      </Route>
    </Routes>
  );
}
