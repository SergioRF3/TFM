/** Prenda del armario tal y como la usa la interfaz. */
export interface Garment {
  id: string
  /** URL absoluta (o blob:) de la imagen de la prenda */
  imageUrl: string
  /** Fecha ISO de alta, si el backend la proporciona */
  createdAt?: string
  /** Categoría que ha asignado el modelo de visión, si la hay */
  category?: string
  /** Confianza de esa categoría, en % */
  confidence?: number
}

/** Prenda que se está subiendo: se muestra en la cuadrícula con un indicador de carga. */
export interface PendingGarment {
  tempId: string
  /** URL local (blob:) para previsualizar la foto mientras se sube */
  previewUrl: string
}
