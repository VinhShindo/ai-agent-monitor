import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";
import { componentTagger } from "lovable-tagger";

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const target = env.VITE_API_URL || 'http://localhost:11620';

  return {
    server: {
      host: "::",
      port: 11134,
      proxy: {
        '/api': {
          target,
          changeOrigin: true,
          ws: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
        '/chatchat': {
          target,
          changeOrigin: true,
          ws: true,
        },
        '/voice': {
          target,
          changeOrigin: true,
          ws: true,
        },
        '/ai': {
          target,
          changeOrigin: true,
          ws: true,
        },
      },
    },
    plugins: [react(), mode === "development" && componentTagger()].filter(Boolean),
    resolve: {
      alias: {
        "@": path.resolve(__dirname, "./src"),
      },
    },
  };
});
