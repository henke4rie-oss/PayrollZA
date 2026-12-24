/// <reference types="vite/client" />

// Typed Vite env vars (set in web/.env.local). Anything not listed here is untyped.
interface ImportMetaEnv {
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
