# Armario

SPA móvil con Vue 3 + TypeScript + Tailwind CSS:

- **Grabar**: mantén pulsado el botón para grabar una nota de voz; al soltar se envía al backend.
- **Armario**: lista tus prendas, añade nuevas con la cámara (o un archivo en el PC) y bórralas.

## Empezar

```sh
npm install
npm run dev         # PC → http://localhost:5173
npm run dev:movil   # Móvil (HTTPS en la red local, necesario para el micrófono)
```

Por defecto, en desarrollo se usan **datos simulados** (`VITE_USE_MOCKS=true` en `.env.development`).

## Conectar el backend

1. Rutas → `src/api/config.ts` (sustituye los `/TODO/...`).
2. Crea `.env.local` a partir de `.env.example` con `VITE_API_BASE_URL` y `VITE_USE_MOCKS=false`.
3. Si los campos de tu API difieren, ajusta `toGarment()` en `src/api/wardrobe.ts`.

Busca `TODO backend` en el código para ver todos los puntos.

## Documentación

- **[docs/COMO-EMPEZAR.md](docs/COMO-EMPEZAR.md)**: cómo instalar y arrancar el proyecto en otro PC, paso a paso, con solución de problemas.
- Toda la arquitectura, tecnologías y decisiones de diseño (con su porqué) están en
**[docs/DOCUMENTACION.md](docs/DOCUMENTACION.md)**.

## Scripts

| Comando | Descripción |
|---|---|
| `npm run build` | Type-check + build de producción |
| `npm run preview` | Sirve la build |
| `npm run lint` | oxlint + ESLint |
| `npm run format` | Prettier |
