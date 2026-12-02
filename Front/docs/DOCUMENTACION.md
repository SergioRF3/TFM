# Armario — Documentación técnica y de diseño

> SPA móvil construida con Vue 3 que permite **grabar notas de voz** (mantener pulsado → soltar → enviar) y **gestionar un armario** de prendas mediante fotos (listar, añadir con la cámara, borrar).
> Este documento recoge **todas las tecnologías empleadas, la arquitectura y el porqué de cada decisión** técnica y de diseño.

---

## Índice

1. [Puesta en marcha](#1-puesta-en-marcha)
2. [Conectar el backend (paso a paso)](#2-conectar-el-backend-paso-a-paso)
3. [Stack tecnológico y motivos](#3-stack-tecnológico-y-motivos)
4. [Estructura del proyecto](#4-estructura-del-proyecto)
5. [Arquitectura: capas y flujo de datos](#5-arquitectura-capas-y-flujo-de-datos)
6. [Funcionalidad: decisiones de implementación](#6-funcionalidad-decisiones-de-implementación)
7. [Diseño visual: decisiones y sistema de tokens](#7-diseño-visual-decisiones-y-sistema-de-tokens)
8. [Guía rápida para retocar la estética con Tailwind](#8-guía-rápida-para-retocar-la-estética-con-tailwind)
9. [Accesibilidad](#9-accesibilidad)
10. [Calidad de código y herramientas](#10-calidad-de-código-y-herramientas)
11. [Limitaciones conocidas y siguientes pasos](#11-limitaciones-conocidas-y-siguientes-pasos)
12. [Notas del entorno (proxy corporativo)](#12-notas-del-entorno-proxy-corporativo)

---

## 1. Puesta en marcha

Requisitos: **Node ≥ 22.18 o ≥ 24.12** (el proyecto se creó con Node 24 / npm 11).

| Comando | Qué hace |
|---|---|
| `npm install` | Instala dependencias. |
| `npm run dev` | Servidor de desarrollo en `http://localhost:5173` (para el PC). |
| `npm run dev:movil` | Servidor **HTTPS** expuesto en la red local para abrirlo desde el teléfono. |
| `npm run build` | Comprueba tipos y genera la versión de producción en `dist/`. |
| `npm run preview` | Sirve `dist/` para probar la build. |
| `npm run lint` | oxlint + ESLint (con autocorrección). |
| `npm run format` | Formatea `src/` con Prettier. |
| `npm run type-check` | Comprobación de tipos con `vue-tsc`. |

### Probar en el móvil

1. PC y móvil en la **misma red Wi‑Fi**.
2. `npm run dev:movil` → Vite muestra una URL tipo `https://192.168.1.34:5173`.
3. Ábrela en el móvil. Aparecerá un aviso de **certificado no seguro** (es autofirmado): acéptalo («Avanzado → Continuar»).
4. Ya funcionan el micrófono y la cámara.

**¿Por qué HTTPS?** Los navegadores solo permiten `getUserMedia` (micrófono) en **contextos seguros**: `https://` o `localhost`. Desde el móvil accedes por IP, que no es `localhost`, así que sin HTTPS el micrófono queda bloqueado. Por eso existe el modo `movil`, que activa `@vitejs/plugin-basic-ssl`. En el PC se usa `npm run dev` (HTTP en `localhost`) para no tener que aceptar el certificado cada vez.

---

## 2. Conectar el backend (paso a paso)

Todo lo relativo al backend está concentrado en **`src/api/`**, y las rutas en **un único archivo**.

### 2.1 Rutas — `src/api/config.ts`

```ts
export const ENDPOINTS = {
  uploadAudio:   '/TODO/audio',                       // POST multipart, campo `audio`
  listGarments:  '/TODO/garments',                    // GET  → lista de prendas
  uploadGarment: '/TODO/garments',                    // POST multipart, campo `image` → prenda creada
  deleteGarment: (id: string) => `/TODO/garments/${id}`, // DELETE
}
```

Sustituye los `/TODO/...` por tus rutas reales.

### 2.2 Variables de entorno

Crea un archivo **`.env.local`** (no se sube a git) a partir de `.env.example`:

```env
VITE_API_BASE_URL=https://api.tudominio.com
VITE_USE_MOCKS=false
```

- `VITE_API_BASE_URL` se antepone a todas las rutas.
- `VITE_USE_MOCKS=true` hace que la app use **datos simulados** (`src/api/mocks.ts`) sin tocar la red. En desarrollo viene activado por defecto (`.env.development`) para que la app sea usable desde el primer minuto.

### 2.3 Formato de datos — `src/api/wardrobe.ts`

La app espera que una prenda llegue así:

```ts
interface GarmentResponse { id: string | number; imageUrl: string; createdAt?: string }
```

Si tu API usa otros nombres (p. ej. `image_url`), **solo hay que cambiar la función `toGarment()`**. El resto de la app no se entera.

### 2.4 Autenticación (si la necesitas)

En `src/api/config.ts`, la función `getDefaultHeaders()` devuelve las cabeceras que se añaden a todas las peticiones. Ahí se pondría el `Authorization: Bearer …`.

### 2.5 Respuesta del audio

`uploadAudio()` devuelve la respuesta tal cual (`unknown`). Si el backend devuelve algo útil (una transcripción, un id…), tipa la respuesta en `src/api/audio.ts` y úsala en `src/views/RecordView.vue`.

### 2.6 CORS

Si el backend está en otro dominio, debe permitir el origen del frontend (cabeceras CORS). Alternativa en desarrollo: configurar `server.proxy` en `vite.config.ts` y dejar `VITE_API_BASE_URL` vacío.

> Todos los puntos a completar están marcados en el código con el comentario **`TODO backend`**. Búscalo para encontrarlos todos.

---

## 3. Stack tecnológico y motivos

| Tecnología | Versión | Para qué | Por qué esta opción |
|---|---|---|---|
| **Vue 3** (`<script setup>` + Composition API) | 3.5 | Framework de UI | Es la API recomendada por la documentación oficial para proyectos nuevos: menos código, mejor inferencia de tipos y lógica reutilizable mediante *composables*. |
| **TypeScript** | 6.0 | Tipado | Detecta errores antes de ejecutar (p. ej. un campo mal escrito en la respuesta del backend). Recomendado por la guía oficial y por `create-vue`. Elegido explícitamente por ti. |
| **Vite** | 8 | Servidor de desarrollo y empaquetado | Herramienta oficial del ecosistema Vue: arranque instantáneo, recarga en caliente y build optimizada. |
| **create-vue** | 3.24 | Generador del proyecto | Scaffolding oficial: garantiza una configuración base alineada con las recomendaciones del equipo de Vue (tsconfig, ESLint, alias `@`). |
| **Vue Router** | 5 | Navegación entre pestañas | Router oficial. Cada pestaña es una ruta real (`/grabar`, `/armario`), así funciona el botón «atrás» del móvil y se puede compartir/recargar una pantalla concreta. |
| **Pinia** | 4 | Estado global | Store oficial de Vue (sustituye a Vuex). Se usa solo donde aporta: el armario, para conservar la lista al cambiar de pestaña. |
| **Tailwind CSS** | 4 | Estilos | Las clases describen directamente lo que hacen (`rounded-full`, `text-sm`), así **puedes retocar la estética sin escribir CSS**. Los colores viven centralizados en un bloque `@theme`. Se eligió por tu comentario de no dominar CSS. |
| **@tailwindcss/vite** | 4 | Integración Tailwind ↔ Vite | Plugin oficial de Tailwind v4: sin `postcss.config` ni `tailwind.config.js`. |
| **@fontsource-variable/inter** | — | Tipografía Inter | Fuente **autoalojada**: no depende de Google Fonts (más rápida, funciona sin conexión a terceros y no filtra datos de navegación a Google). Variable = un único archivo para todos los grosores. |
| **@vitejs/plugin-basic-ssl** | 2 | HTTPS en desarrollo | Necesario para usar el micrófono desde el móvil (ver §1). |
| **ESLint + oxlint** | 10 / 1.x | Linters | Configuración oficial de `create-vue`. oxlint es muy rápido y cubre reglas de corrección; ESLint aporta las reglas específicas de Vue. |
| **Prettier** | 3 | Formato | Formato uniforme y automático; se aplica al guardar en VS Code. |
| **vue-tsc** | 3 | Comprobación de tipos en `.vue` | TypeScript no entiende `.vue` por sí solo; `vue-tsc` sí. |
| **vite-plugin-vue-devtools** | 8 | Depuración | Vue DevTools integradas en la página durante el desarrollo (el botón flotante con el logo de Vue). **No aparece en producción.** |

**Descartado a propósito:**

- **Librería de componentes (Vuetify, Quasar, PrimeVue…)**: imponen su propia estética y mucho peso para una app de dos pantallas. Con Tailwind se consigue un acabado más personal y ligero.
- **Axios**: `fetch` nativo + un envoltorio de 80 líneas (`src/api/http.ts`) cubren todo lo necesario sin dependencias.
- **Librería de iconos**: solo se usan 4 iconos; se incluyen como componentes SVG en línea (`src/components/icons/`), sin dependencia extra.
- **Librería de grabación**: la API nativa `MediaRecorder` es suficiente y está soportada por todos los navegadores móviles actuales.

---

## 4. Estructura del proyecto

```
├─ .env.development          Valores por defecto en desarrollo (mocks activados)
├─ .env.example              Plantilla para tu .env.local
├─ index.html                Meta etiquetas móviles (viewport, theme-color…)
├─ vite.config.ts            Plugins, alias @, modo "movil" con HTTPS
├─ docs/DOCUMENTACION.md     Este documento
└─ src/
   ├─ main.ts                Arranque: CSS global + Pinia + Router
   ├─ App.vue                Layout: área de contenido + barra inferior + avisos
   ├─ assets/main.css        Tailwind, tokens de diseño (@theme) y utilidades propias
   ├─ router/index.ts        Rutas /grabar y /armario (carga diferida)
   ├─ views/                 Pantallas (una por ruta). Orquestan; no pintan detalles
   │  ├─ RecordView.vue
   │  └─ WardrobeView.vue
   ├─ components/
   │  ├─ layout/AppTabBar.vue          Barra de navegación inferior
   │  ├─ record/RecordButton.vue       Botón "mantener para grabar"
   │  ├─ wardrobe/GarmentGrid.vue      Cuadrícula de prendas
   │  ├─ wardrobe/GarmentCard.vue      Tarjeta de una prenda (con botón ×)
   │  ├─ wardrobe/AddGarmentButton.vue Botón flotante "+" (cámara / archivo)
   │  ├─ ui/ConfirmSheet.vue           Hoja inferior de confirmación
   │  ├─ ui/AppToast.vue               Aviso breve (éxito / error)
   │  ├─ ui/PageHeader.vue             Cabecera de pantalla
   │  ├─ ui/AppSpinner.vue             Indicador de carga
   │  └─ icons/                        Iconos SVG
   ├─ composables/
   │  ├─ useAudioRecorder.ts  Lógica de grabación (MediaRecorder)
   │  └─ useToast.ts          Avisos globales
   ├─ stores/wardrobe.ts      Estado del armario (Pinia)
   ├─ api/
   │  ├─ config.ts   ⚠ RUTAS DEL BACKEND, URL base, cabeceras
   │  ├─ http.ts     Envoltorio de fetch + ApiError
   │  ├─ audio.ts    uploadAudio()
   │  ├─ wardrobe.ts getGarments(), uploadGarment(), deleteGarment()
   │  └─ mocks.ts    Datos simulados
   ├─ types/         Modelos TypeScript (Garment, Recording…)
   └─ utils/         Funciones puras (redimensionar imagen, formatear duración)
```

**Por qué esta organización:**

- **Por tipo de pieza y, dentro de `components/`, por funcionalidad** (`record/`, `wardrobe/`, `ui/`). Es la convención más habitual en proyectos Vue medianos y la que sigue `create-vue`. Si la app creciera mucho, el siguiente paso natural sería agrupar por *feature* (`features/wardrobe/{components,store,api}`).
- **`views/` vs `components/`**: las vistas se asocian a rutas y coordinan (llaman al store, muestran avisos); los componentes son reutilizables y no saben nada del backend.
- **Nombres de componentes en PascalCase y de varias palabras** (`GarmentCard`, no `Card`), según la [guía de estilo oficial de Vue](https://vuejs.org/style-guide/), para evitar choques con elementos HTML.
- **Prefijo `App`** para componentes globales únicos (`AppTabBar`, `AppToast`), también recomendado por la guía de estilo.
- **Alias `@` → `src/`**: importaciones legibles (`@/api/wardrobe`) sin `../../..`.

---

## 5. Arquitectura: capas y flujo de datos

```
 ┌───────────┐    eventos     ┌──────────────┐   llama   ┌──────────────┐  usa  ┌──────────┐
 │Componentes│ ─────────────▶ │    Vistas    │ ────────▶ │ Store /      │ ────▶ │   api/   │ ──▶ Backend
 │ (presenta-│ ◀───────────── │ (orquestan)  │ ◀──────── │ Composables  │ ◀──── │ (fetch)  │
 └───────────┘     props      └──────────────┘  estado   └──────────────┘ datos └──────────┘
```

### Decisiones y motivos

1. **Componentes presentacionales («tontos»)**
   `RecordButton`, `GarmentCard`, `ConfirmSheet`… solo reciben *props* y emiten eventos. *Por qué*: son fáciles de entender, de reutilizar y de probar, y cambiar el diseño no rompe la lógica.
   Ejemplo: `RecordButton` no sabe grabar; solo emite `press` y `release`. La grabación la decide la vista.

2. **La capa `api/` es la única que conoce el backend**
   Las vistas y el store nunca usan `fetch` ni URLs. *Por qué*: cuando cambie una ruta o el formato de una respuesta, se toca un único archivo. También permite activar los mocks sin cambiar nada más.

3. **`http.ts`: un único punto de salida a la red**
   Construye la URL, añade cabeceras comunes, serializa JSON o envía `FormData`, y convierte cualquier fallo en un `ApiError` con `status` (0 = sin conexión). *Por qué*: un manejo de errores homogéneo y un solo sitio para añadir autenticación, *logging* o reintentos.

4. **Mapeo `toGarment()` (respuesta → modelo)**
   *Por qué*: aísla la app de los nombres de campo del backend (anticorrupción). La interfaz siempre trabaja con `Garment`.

5. **Mocks cargados con `import()` dinámico**
   *Por qué*: con `VITE_USE_MOCKS=false` el código simulado nunca se descarga en el navegador. Es un *chunk* aparte que solo se pide si el modo simulado está activo.

6. **Pinia solo para el armario**
   *Por qué*: la lista de prendas debe **sobrevivir al cambio de pestaña** (al volver se ve al instante y se refresca en segundo plano). Es exactamente el caso de uso de un store. Se usa la sintaxis *setup store* (funciones + `ref`), la misma mentalidad que la Composition API.

7. **Composables para lógica reutilizable sin estado global**
   - `useAudioRecorder`: encapsula `MediaRecorder` con una API sencilla (`start()`, `stop()`, `cancel()`, `status`, `elapsedMs`). Libera el micrófono automáticamente si la pantalla se desmonta (`onScopeDispose`).
   - `useToast`: estado a nivel de módulo (un único aviso para toda la app). *Por qué no Pinia*: es tan pequeño que un store sería sobreingeniería; la documentación de Vue contempla este patrón para estado compartido simple.

8. **Router con carga diferida y rutas con nombre**
   - `component: () => import(...)`: cada pantalla es un archivo JS separado que solo se descarga al visitarla → arranque más rápido.
   - Rutas con nombre (`{ name: 'wardrobe' }`) en lugar de rutas escritas a mano: si cambia la URL, no hay que tocar los enlaces.
   - Ruta comodín que redirige a `/grabar` y `document.title` actualizado en `afterEach`.

9. **Sin `KeepAlive` en las vistas**
   *Por qué*: al salir de «Grabar» queremos que el micrófono se libere sí o sí. El estado que sí debe persistir (armario) ya vive en Pinia.

10. **Tipado estricto**
    `noUncheckedIndexedAccess`, `verbatimModuleSyntax` (por eso se usa `import type`) y `defineProps`/`defineEmits` tipados con genéricos.

---

## 6. Funcionalidad: decisiones de implementación

### 6.1 Grabación «mantener para grabar»

| Decisión | Motivo |
|---|---|
| **Pointer Events** (`pointerdown` / `pointerup` / `pointercancel`) en vez de `touchstart` + `mousedown` | Una sola API para dedo, ratón y lápiz. Funciona igual en el móvil y depurando en el PC. |
| **`setPointerCapture`** al pulsar | Si el dedo se desliza fuera del botón mientras graba, se sigue recibiendo el «soltar». Sin esto, la grabación podría quedarse colgada. |
| `touch-action: none`, `user-select: none`, `-webkit-touch-callout: none`, `@contextmenu.prevent` | Al mantener pulsado, iOS/Android muestran menús, lupa o selección de texto. Esto lo evita. |
| **Soporte de teclado** (Espacio/Enter mantenidos) | Accesibilidad: también se puede grabar sin pantalla táctil. |
| **Detección de formato** (`audio/webm;codecs=opus` → `audio/mp4` → …) | Chrome/Android graban WebM/Opus; **Safari iOS solo MP4/AAC**. Se elige el primero compatible y se envía con la extensión correcta (`.webm`, `.m4a`…). |
| **Permiso de micrófono en la primera pulsación** | El navegador muestra su diálogo; si sueltas mientras lo aceptas, la grabación se cancela limpiamente (estado `requesting`) en lugar de grabar sin que lo sepas. |
| **Descartar grabaciones < 500 ms** | Un toque accidental no envía un audio vacío; se muestra «Mantén pulsado un poco más». |
| **Liberar el micrófono al terminar** (`track.stop()`) | El sistema deja de mostrar el indicador de «micrófono en uso». Se vuelve a pedir en cada grabación (es instantáneo una vez concedido el permiso). |
| `echoCancellation` y `noiseSuppression` | Mejor calidad de voz sin coste. |
| **Vibración corta** al empezar (si el dispositivo lo permite) | Confirmación táctil de que ya está grabando, útil porque el dedo tapa el botón. |
| **Cronómetro** visible mientras se graba | Feedback claro; ocupa su espacio aunque esté oculto (`opacity-0`) para que nada «salte» al aparecer. |
| Mensajes de error traducidos (`NotAllowedError` → «Permiso de micrófono denegado», etc.) | El usuario entiende qué pasa. |
| Aviso si no hay HTTPS | Si se abre sin contexto seguro, el botón se desactiva y se explica el motivo en vez de fallar en silencio. |

### 6.2 Armario: listar

- **Carga al entrar** (`onMounted`), como pediste.
- **Esqueletos** con la forma de las tarjetas mientras carga la primera vez. *Por qué*: se percibe más rápido que un spinner y evita saltos de diseño.
- **Refresco silencioso**: si ya había datos, se muestran al instante y se actualizan en segundo plano; si el refresco falla, se avisa con un *toast* sin borrar lo que ya se ve.
- **`AbortController`**: si se entra y sale rápido, la petición anterior se cancela y no pisa a la nueva.
- **Estados explícitos**: `idle | loading | ready | error` + estado vacío con ilustración. Cada uno tiene su pantalla.

### 6.3 Armario: añadir

- **`<input type="file" accept="image/*" capture="environment">`**
  - En el **móvil** abre directamente la **cámara trasera**.
  - En el **PC** el atributo `capture` se ignora y aparece el **selector de archivos**.
  *Por qué*: cumple exactamente el requisito (cámara en móvil / adjuntar en PC) sin lógica condicional, sin pedir permisos de cámara y con la app de cámara nativa (mejor calidad, enfoque, flash…) en lugar de un visor web propio.
- **Redimensionado antes de subir** (`src/utils/image.ts`): lado mayor a 1600 px y JPEG al 85 %. Una foto de móvil pasa de 3–12 MB a ~200–500 KB. *Por qué*: subidas mucho más rápidas con datos móviles y menos almacenamiento en el servidor. Respeta la orientación EXIF. Si el navegador no puede decodificar el formato (p. ej. HEIC), se envía el original.
- **Tarjeta provisional** con la foto y un indicador de carga mientras se sube (*optimistic UI* parcial). *Por qué*: respuesta inmediata al usuario; si falla, desaparece y se muestra un aviso.

### 6.4 Armario: borrar

- **Botón × en cada tarjeta → hoja inferior de confirmación** (elegido por ti).
- La hoja muestra una **miniatura de la prenda** para saber exactamente qué se borra.
- **Se elimina de la lista cuando el backend lo confirma** (no de forma optimista). *Por qué*: es una acción destructiva e irreversible; preferimos no mostrar algo como borrado si el servidor falló. Mientras tanto, el botón y la tarjeta muestran un indicador.
- El foco se sitúa en **«Cancelar»** al abrir (la opción segura), se cierra con **Escape** o tocando el fondo, y se bloquea el scroll de fondo.

### 6.5 Avisos (toasts)

Un único aviso a la vez, en la parte superior (para no chocar con el botón «+» ni con la barra inferior), con un punto de color según el tipo: verde éxito, terracota error. Se cierra solo o al tocarlo.

---

## 7. Diseño visual: decisiones y sistema de tokens

### 7.1 Principios

- **Minimalismo cálido**: mucho espacio en blanco, pocos elementos por pantalla, un solo color de acento.
- **Jerarquía por tamaño y peso**, no por colores: el contenido (fotos de las prendas) es lo que aporta color.
- **Mobile‑first**: todo se diseña para una mano y el pulgar; en escritorio la app se muestra como una columna de ancho de móvil (`max-w-md`) centrada.

### 7.2 Paleta (definida en `src/assets/main.css` → `@theme`)

| Token | Color | Uso | Por qué |
|---|---|---|---|
| `paper` | `#faf9f7` | Fondo general | Blanco ligeramente cálido: menos frío y cansado que el blanco puro, sensación «papel». |
| `surface` | `#ffffff` | Barra inferior, hoja, tarjetas | Contrasta sutilmente con el fondo sin necesidad de bordes marcados. |
| `ink` | `#1c1b19` | Texto principal, botón de grabar, botón «+» | Casi negro cálido: elegante y con contraste AAA sobre `paper`. |
| `muted` | `#8c8983` | Textos secundarios, iconos inactivos | Gris cálido coherente con la paleta. |
| `line` | `#ebe8e3` | Bordes y separadores | Apenas visible: separa sin «dibujar cajas». |
| `subtle` | `#f2f0ec` | Esqueletos, fondo de pestaña activa | Relleno neutro muy suave. |
| `accent` | `#c0654b` | Estado «grabando» | **Terracota**: transmite «en curso» sin la alarma de un rojo puro; elegante y cálido. |
| `accent-soft` | `#f4e5df` | Halo del botón al grabar | Variante suave del acento. |
| `danger` | `#b23b2b` | Botón «Eliminar» | Rojo apagado: claramente destructivo, pero sin estridencia. |
| `success` | `#79a982` | Punto de aviso de éxito | Verde salvia, en armonía con los tonos tierra. |

### 7.3 Tipografía

- **Inter Variable**: diseñada para pantallas, muy legible en tamaños pequeños, neutra y moderna.
- Títulos de pantalla a 28 px, `font-semibold` y `tracking-tight` (letras algo más juntas: aspecto más editorial).
- *Eyebrow* (texto pequeño en mayúsculas con mucho espaciado, «TU COLECCIÓN») sobre el título: recurso clásico de diseño editorial que da personalidad sin añadir elementos.
- Números con `tabular-nums` (cronómetro, contador de prendas): las cifras tienen el mismo ancho y no «bailan».

### 7.4 Componentes clave

- **Barra inferior**: translúcida con desenfoque (`backdrop-blur`), borde superior finísimo. La pestaña activa se marca con una **píldora de fondo suave** detrás del icono + etiqueta en negrita (patrón de Material 3, muy reconocible). Solo 2 pestañas → ocupan la mitad cada una, zonas táctiles grandes.
- **Botón de grabar**: círculo grande (160 px) centrado ópticamente, con un anillo muy sutil alrededor. Al grabar: se encoge ligeramente (sensación física de «presionado»), cambia a terracota y emite **dos halos animados** desfasados (como ondas de sonido). Al enviar: indicador de carga dentro del propio botón.
- **Tarjetas de prenda**: proporción **3:4** (vertical, como las fotos de ropa y los catálogos de moda), esquinas redondeadas `2xl`, sin bordes ni sombras. La imagen aparece con un fundido suave cuando termina de cargar. Botón × pequeño, blanco translúcido, en la esquina.
- **Botón flotante «+»**: negro, abajo a la derecha (zona natural del pulgar), por encima de la barra inferior.
- **Hoja inferior**: patrón nativo en iOS/Android, más cómodo de alcanzar con el pulgar que un diálogo centrado. Esquinas superiores redondeadas, «asa» decorativa, animación con curva *ease‑out* suave.

### 7.5 Movimiento

- Transiciones cortas (150–300 ms): perceptibles pero nunca hacen esperar.
- Cambio de pestaña con fundido + ligero desplazamiento de 4 px.
- Altas y bajas en la cuadrícula con escala + opacidad.
- **`prefers-reduced-motion`**: si el usuario tiene activada la reducción de movimiento en su sistema, todas las animaciones se desactivan.

### 7.6 Detalles específicos de móvil

- `viewport-fit=cover` + utilidades `pt-safe`, `pb-tabbar`, `bottom-above-tabbar`… que respetan las **zonas seguras** (notch y barra de gestos del iPhone).
- `min-h-dvh` (altura dinámica del viewport): no se corta el contenido cuando aparece/desaparece la barra de direcciones del navegador móvil.
- `-webkit-tap-highlight-color: transparent`: elimina el recuadro azul/gris al tocar en Android/iOS.
- `overscroll-behavior-y: none`: evita el «rebote» y el *pull‑to‑refresh* accidental.
- `theme-color` en `index.html`: la barra del navegador toma el color del fondo de la app.
- `scrollbar-gutter: stable`: en escritorio, abrir la hoja no provoca un salto lateral al ocultarse el scrollbar.

---

## 8. Guía rápida para retocar la estética con Tailwind

### Cambiar colores de toda la app

Edita `src/assets/main.css`, bloque `@theme`. Por ejemplo, para un acento verde oliva:

```css
--color-accent: #7a8450;
--color-accent-soft: #eceedf;
```

Se actualizan automáticamente el botón de grabar, sus halos, el texto «Suelta para enviar», etc.

### Cambiar un elemento concreto

Las clases están en el atributo `class` de cada componente. Chuleta de las más usadas:

| Quiero… | Clase | Ejemplo |
|---|---|---|
| Más/menos redondeado | `rounded-lg` · `rounded-xl` · `rounded-2xl` · `rounded-full` | Tarjetas en `GarmentCard.vue` |
| Tamaño de texto | `text-xs` · `text-sm` · `text-base` · `text-lg` · `text-2xl` | |
| Grosor de texto | `font-light` · `font-medium` · `font-semibold` · `font-bold` | |
| Color de texto / fondo | `text-ink` · `text-muted` · `bg-paper` · `bg-accent` | |
| Opacidad de un color | `bg-ink/30` (30 %) | Fondo de la hoja |
| Margen / relleno | `mt-4` · `px-6` · `gap-3` (1 unidad = 4 px) | |
| Tamaño fijo cuadrado | `size-14` (56 px) | Botón «+» |
| Sombra | `shadow-sm` · `shadow-lg` | |
| Columnas de la cuadrícula | `grid-cols-2` → `grid-cols-3` | `GarmentGrid.vue` |

Valores arbitrarios entre corchetes: `text-[28px]`, `rounded-[28px]`.

Con la extensión **Tailwind CSS IntelliSense** de VS Code verás el autocompletado y una vista previa de cada clase al pasar el ratón.

---

## 9. Accesibilidad

- HTML semántico: `<nav>`, `<main>`, `<header>`, `<figure>`, `<button>` (nunca `div` clicables).
- `aria-current="page"` en la pestaña activa; `aria-label` en botones solo con icono («Añadir prenda», «Eliminar prenda»).
- El botón de grabar anuncia su estado (`aria-pressed`, etiqueta dinámica) y el texto de estado es una región `aria-live`.
- La hoja de confirmación es `role="alertdialog"` con `aria-modal` y título enlazado; foco inicial en la opción segura; se cierra con Escape.
- Los avisos usan `role="status"` (los lectores de pantalla los anuncian).
- Contornos de foco visibles (`:focus-visible`) para navegación con teclado.
- Contraste del texto principal sobre el fondo ≈ 16:1.
- Iconos decorativos con `aria-hidden`.

---

## 10. Calidad de código y herramientas

- **TypeScript estricto** + `vue-tsc` en `npm run build` (la build falla si hay errores de tipos).
- **oxlint + ESLint** (`eslint-plugin-vue`, reglas `flat/essential` + TypeScript recomendado).
- **Prettier** (sin punto y coma, comillas simples, 100 columnas) — configuración por defecto de `create-vue`.
- **`.editorconfig`** para indentación uniforme.
- `.vscode/extensions.json` recomienda las extensiones: Vue (Volar), ESLint, Prettier, oxc, EditorConfig. Recomendado añadir **Tailwind CSS IntelliSense**.
- Comentarios en español en los puntos que hay que tocar (`TODO backend`) y en las decisiones no obvias.

Estado verificado al terminar: `type-check`, `lint` y `build` sin errores ni avisos; probado en navegador (navegación entre pestañas, carga, borrado con confirmación y avisos con datos simulados).

---

## 11. Limitaciones conocidas y siguientes pasos

| Tema | Detalle / propuesta |
|---|---|
| **Tests** | No se incluyeron. Siguiente paso recomendado: **Vitest** + **Vue Test Utils** para `useAudioRecorder`, el store y `http.ts`; **Playwright** para flujos completos. |
| **PWA** | Se podría añadir `vite-plugin-pwa` para instalar la app en la pantalla de inicio y que abra a pantalla completa. |
| **Autenticación** | Preparado el hueco en `getDefaultHeaders()`; falta definir el mecanismo (token, cookie…). |
| **HEIC (iPhone)** | Normalmente iOS convierte a JPEG al usar `capture`. Si llegara un HEIC que el navegador no sabe decodificar, se envía sin redimensionar; el backend debería aceptarlo o convertirlo. |
| **Certificado en el móvil** | El certificado de `dev:movil` es autofirmado y hay que aceptarlo. Alternativa sin avisos: `vite-plugin-mkcert` (instala una CA local de confianza). |
| **Duración máxima de grabación** | No hay límite. Si el backend lo requiere, se puede cortar automáticamente en `useAudioRecorder` con un `setTimeout`. |
| **Paginación del armario** | Se carga la lista completa. Si el armario crece a cientos de prendas, convendría paginar o usar *scroll* infinito. |
| **Modo oscuro** | No incluido para mantener la estética definida. Bastaría con redefinir los tokens del `@theme` bajo `@media (prefers-color-scheme: dark)`. |
| **Botón flotante de Vue DevTools** | Solo aparece en desarrollo (centro de la barra inferior). Se puede ocultar quitando `vueDevTools()` de `vite.config.ts`. |

---

## 12. Notas del entorno (proxy corporativo)

Durante la instalación, npm falló con `SELF_SIGNED_CERT_IN_CHAIN`: la red corporativa intercepta el tráfico HTTPS con un certificado propio. Si vuelve a ocurrir con el proxy activo, hay una solución segura en Node ≥ 23.8 que confía en los certificados del almacén de Windows (donde está el de la empresa) **sin desactivar la verificación SSL**:

```powershell
$env:NODE_OPTIONS = '--use-system-ca'
npm install
```

(Evita `npm config set strict-ssl false`, que desactiva la verificación por completo.)
