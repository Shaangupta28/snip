import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col justify-center px-6">
      <h1 className="text-4xl font-extrabold tracking-tight">This link doesn't work</h1>
      <p className="mt-3 text-lg text-muted">
        It may have been deleted, it may have expired, or the address may have a typo.
      </p>
      <Link to="/" className="mt-6 w-fit rounded bg-ink px-5 py-2.5 font-medium text-paper hover:opacity-90">
        Go to Snip
      </Link>
    </div>
  );
}
