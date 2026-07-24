import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
// Dev-time proxy so the frontend can call `/api/...` without CORS/base-URL
// juggling; the backend's own CORS config (see backend/app/main.py) covers
// the case where this proxy isn't used (e.g. `vite preview`).
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5174,
        strictPort: true,
        proxy: {
            "/api": "http://127.0.0.1:8000",
        },
    },
});
