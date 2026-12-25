import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the API and short links live on the Python server (port 8000).
const backend = "http://localhost:8000";
const pagesOfTheApp = new Set(["login", "dashboard"]);

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/api": backend,
      // A single path segment like /aB3xK9q is a short link, so hand it to the backend.
      "^/[A-Za-z0-9_-]{3,32}$": {
        target: backend,
        bypass: (req) => (pagesOfTheApp.has(req.url?.slice(1) ?? "") ? "/index.html" : undefined),
      },
    },
  },
});
