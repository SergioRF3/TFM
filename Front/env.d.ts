/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL base del backend, p. ej. https://api.midominio.com */
  readonly VITE_API_BASE_URL?: string
  /** 'true' para usar datos simulados en lugar del backend real */
  readonly VITE_USE_MOCKS?: string
  /** Identificador del usuario del armario mientras no haya autenticación (por defecto 'demo') */
  readonly VITE_USER_ID?: string
  /** Destino del proxy `/api` de `npm run dev` (por defecto http://127.0.0.1:8000) */
  readonly VITE_BACKEND_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
