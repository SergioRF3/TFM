# Cómo empezar (en otro PC)

Guía paso a paso para llevar el proyecto a otro ordenador y arrancarlo.
Para la arquitectura y las decisiones de diseño, ver [DOCUMENTACION.md](DOCUMENTACION.md).

---

## 1. Requisitos en el otro PC

| Herramienta | Versión | Cómo comprobarlo |
|---|---|---|
| **Node.js** (incluye npm) | **22.18 o superior**, o **24.12 o superior** (recomendado 24 LTS) | `node -v` y `npm -v` |
| Editor (opcional) | VS Code | — |
| Git (opcional) | Cualquiera reciente | `git --version` |

Si no tienes Node o la versión es antigua, descarga la versión **LTS** desde <https://nodejs.org> e instálala con las opciones por defecto. Después **cierra y vuelve a abrir** la terminal.

---

## 2. Llevar el proyecto al otro PC

> ⚠️ **No copies la carpeta `node_modules`** (pesa cientos de MB y se regenera con `npm install`), ni `dist`.

### Opción A — ZIP (la más sencilla)

En **este** PC, desde PowerShell:

```powershell
cd C:\Users\sergio.ruiz\Desktop\Vue
Get-ChildItem -Force |
  Where-Object Name -notin 'node_modules', 'dist' |
  Compress-Archive -DestinationPath ..\armario.zip -Force
```

Se crea `Desktop\armario.zip`. Pásalo al otro PC (USB, OneDrive, Teams…) y descomprímelo donde quieras.

Comprueba que se han copiado también los archivos que empiezan por punto: `.env.development`, `.env.example`, `.vscode`, `.prettierrc.json`, `.oxlintrc.json`, `.editorconfig`, `.gitignore`.

### Opción B — Git (recomendada si vas a trabajar en los dos PCs)

En **este** PC (una sola vez):

```powershell
cd C:\Users\sergio.ruiz\Desktop\Vue
git init
git add -A
git commit -m "Proyecto inicial"
git remote add origin <URL-de-tu-repositorio>
git push -u origin main
```

En el **otro** PC:

```powershell
git clone <URL-de-tu-repositorio> armario
cd armario
```

El `.gitignore` ya excluye `node_modules`, `dist` y los `.env.local`.

---

## 3. Instalar dependencias

Abre una terminal **dentro de la carpeta del proyecto** (en VS Code: *Terminal → New Terminal*) y ejecuta:

```powershell
npm install
```

Tarda uno o dos minutos la primera vez. Debe terminar con `found 0 vulnerabilities` (o similar) y sin errores rojos.

### Si falla con `SELF_SIGNED_CERT_IN_CHAIN` (proxy corporativo)

La red de la empresa intercepta HTTPS. Solución segura, sin desactivar la verificación SSL:

```powershell
$env:NODE_OPTIONS = '--use-system-ca'
npm install
```

(La variable solo dura mientras esa terminal esté abierta.)

### Si falla con «la ejecución de scripts está deshabilitada en este sistema»

PowerShell bloquea `npm.ps1`. Ejecuta una vez:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

o usa `npm.cmd install` en lugar de `npm install`.

---

## 4. Configurar el entorno (opcional)

- **Sin backend**: no hay que hacer nada. En desarrollo la app usa **datos simulados** (`.env.development` trae `VITE_USE_MOCKS=true`).
- **Con backend**: copia `.env.example` como `.env.local` y rellénalo:

  ```env
  VITE_API_BASE_URL=https://api.tudominio.com
  VITE_USE_MOCKS=false
  ```

  > `.env.local` **no** se incluye en git ni conviene copiarlo en el ZIP si contiene datos sensibles: créalo a mano en cada PC.

Las rutas del backend están en `src/api/config.ts` (viajan con el código).

---

## 5. Arrancar la app

### En el propio PC

```powershell
npm run dev
```

Abre <http://localhost:5173> en el navegador. Para verla con aspecto de móvil: **F12 → icono de dispositivo (Ctrl+Shift+M)** y elige un modelo (p. ej. iPhone 14).

Para pararla: `Ctrl + C` en la terminal.

### Desde un teléfono

1. El PC y el móvil deben estar en la **misma red Wi‑Fi**.
2. Ejecuta:

   ```powershell
   npm run dev:movil
   ```

3. La terminal mostrará algo como:

   ```
   ➜  Local:   https://localhost:5173/
   ➜  Network: https://192.168.1.34:5173/
   ```

4. Abre la dirección **Network** en el navegador del móvil.
5. Aparecerá un aviso de **conexión no privada** (el certificado es de desarrollo): pulsa **Avanzado → Continuar / Visitar el sitio**.
6. La primera vez que grabes, acepta el permiso de **micrófono**.

> El micrófono solo funciona por **HTTPS** (o en `localhost`); por eso para el móvil hay que usar `dev:movil` y no `dev`.

---

## 6. Comprobar que todo está bien

```powershell
npm run type-check   # tipos
npm run lint         # estilo y errores comunes
npm run build        # build de producción en dist/
```

Los tres deben terminar sin errores.

---

## 7. VS Code (recomendado)

Al abrir la carpeta, VS Code sugerirá instalar las extensiones recomendadas (`.vscode/extensions.json`). Acepta; en especial:

- **Vue - Official** (antes Volar): soporte de archivos `.vue`.
- **Tailwind CSS IntelliSense**: autocompletado y vista previa de clases.
- **ESLint** y **Prettier**: errores y formato al guardar.

---

## 8. Problemas frecuentes

| Síntoma | Causa | Solución |
|---|---|---|
| `node` / `npm` «no se reconoce como comando» | Node no instalado o terminal abierta antes de instalarlo | Instala Node LTS y **reabre** la terminal. |
| `npm install` → `SELF_SIGNED_CERT_IN_CHAIN` | Proxy corporativo | `$env:NODE_OPTIONS = '--use-system-ca'` y repite (§3). |
| «La ejecución de scripts está deshabilitada» | Política de PowerShell | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` o usa `npm.cmd`. |
| `Port 5173 is in use` | Ya hay otro servidor arrancado | Cierra la otra terminal, o Vite usará el puerto 5174 automáticamente (mira la URL que muestra). |
| El móvil no carga la URL *Network* | Firewall de Windows o redes distintas | Comprueba que ambos están en la misma Wi‑Fi y, si Windows pregunta, permite a **Node.js** el acceso en **redes privadas**. Redes de invitados o corporativas pueden aislar dispositivos. |
| No aparece la URL *Network* | Se lanzó `npm run dev` | Usa `npm run dev:movil`. |
| «Para usar el micrófono la app debe abrirse por HTTPS» | Abierta por `http://IP` | Usa `npm run dev:movil` y la URL `https://`. |
| «Permiso de micrófono denegado» | Se rechazó el permiso | En el navegador: icono del candado/ajustes del sitio → Micrófono → Permitir. Recarga. |
| Errores raros tras copiar el proyecto | Se copió `node_modules` de otro PC | Borra la carpeta `node_modules` (conserva `package-lock.json`) y ejecuta `npm install` de nuevo. |
| Cambios en `.env*` no se aplican | Vite lee los `.env` al arrancar | Para el servidor (`Ctrl + C`) y vuelve a lanzarlo. |

---

## Resumen rápido

```powershell
# 1. Copiar el proyecto (sin node_modules) al otro PC
# 2. En la carpeta del proyecto:
npm install
npm run dev          # PC     → http://localhost:5173
npm run dev:movil    # Móvil  → https://<IP-del-PC>:5173
```
