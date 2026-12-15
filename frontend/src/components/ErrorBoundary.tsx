import { Component, type ReactNode } from "react";

interface Props {
  children: ReactNode;
  /** What to show if this part crashes. Without one, a calm panel appears. */
  fallback?: ReactNode;
}

/** Nothing should ever show a blank screen or a stack trace (specification 17). */
export default class ErrorBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: unknown) {
    if (import.meta.env.DEV) console.error(error);
  }
  render() {
    if (!this.state.failed) return this.props.children;
    if (this.props.fallback !== undefined) return this.props.fallback;
    return (
      <section role="alert" className="mx-auto max-w-xl space-y-4 px-5 py-24">
        <h1 className="serif text-4xl">Something went wrong on this page.</h1>
        <div className="flex gap-3">
          <button className="btn btn-primary btn-s" onClick={() => location.reload()}>
            Reload
          </button>
          <a className="btn btn-secondary btn-s" href="/">
            Go home
          </a>
        </div>
      </section>
    );
  }
}
