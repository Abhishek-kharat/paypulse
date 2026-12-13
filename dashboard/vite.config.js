import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dev server forwards /api and /ws to the FastAPI backend, so the browser
// only ever talks to localhost:5173 and no CORS setup is needed while developing.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/ws": { target: "ws://127.0.0.1:8000", ws: true },
    },
  },
});
