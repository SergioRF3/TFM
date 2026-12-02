import { API_BASE_URL, getDefaultHeaders } from './config'

type HttpMethod = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

interface RequestOptions {
  method?: HttpMethod
  /** FormData/Blob se envían tal cual; cualquier otro objeto se serializa como JSON. */
  body?: FormData | Blob | object
  headers?: Record<string, string>
  signal?: AbortSignal
}

/** Error homogéneo para cualquier fallo de red o respuesta no-2xx. */
export class ApiError extends Error {
  /** Código HTTP. 0 = no hubo respuesta (sin conexión, CORS, servidor caído…) */
  readonly status: number
  /** Cuerpo de la respuesta de error, si lo hubo */
  readonly data: unknown

  constructor(message: string, status: number, data?: unknown, options?: ErrorOptions) {
    super(message, options)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

/** Antepone la URL base a una ruta relativa del backend (las absolutas se respetan). */
export function buildUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

async function parseBody(response: Response): Promise<unknown> {
  if (response.status === 204) return undefined
  const text = await response.text()
  if (!text) return undefined

  const contentType = response.headers.get('content-type') ?? ''
  if (contentType.includes('application/json')) {
    try {
      return JSON.parse(text)
    } catch {
      return text
    }
  }
  return text
}

/**
 * Envoltorio mínimo sobre `fetch`. Todas las llamadas al backend pasan por aquí,
 * así URL base, cabeceras y gestión de errores están en un único sitio.
 */
export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, signal } = options
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...getDefaultHeaders(),
    ...options.headers,
  }

  let payload: BodyInit | undefined
  if (body instanceof FormData || body instanceof Blob) {
    // No se fija Content-Type: el navegador añade el boundary del multipart.
    payload = body
  } else if (body !== undefined) {
    payload = JSON.stringify(body)
    headers['Content-Type'] = 'application/json'
  }

  let response: Response
  try {
    response = await fetch(buildUrl(path), { method, headers, body: payload, signal })
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new ApiError('No se pudo conectar con el servidor', 0, undefined, { cause })
  }

  const data = await parseBody(response)
  if (!response.ok) {
    throw new ApiError(
      `El servidor respondió con un error (${response.status})`,
      response.status,
      data,
    )
  }
  return data as T
}
