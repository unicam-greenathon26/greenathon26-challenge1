export type Mode = 'adult' | 'kids'

export type Place = { name: string; display_name: string; lat: number; lon: number } | null

export type Nearby = { name: string; category: string; distance_m: number; lat: number; lon: number }

export type Image = {
  id: number
  url: string // "/images/<filename>" oppure URL assoluto (Wikimedia Commons)
  alt: string
  source_page_url: string // pagina da cui è stata presa (per il credito); "" se non c'è
  credit?: string | null // testo credito; se assente si mostra il dominio di source_page_url
}

export type Source = { id: number; title: string; url: string } // id = chunk id

export type Card = {
  position: 'left' | 'right_top' | 'right_bottom'
  kind: 'storia' | 'da_vedere' | 'da_fare' | 'curiosita' | 'info'
  title: string // max ~6 parole
  body: string // max ~60 parole
  source_ids: number[] // solo id presenti in Section.sources
}

export type Section = {
  id: string
  question: string | null // null per la prima sezione
  image: Image | null
  cards: Card[] // da 1 a 3, al massimo una per posizione
  suggested_questions: string[] // 2 o 3
  sources: Source[]
  mission?: string | null // solo kids
  images?: Image[] // fino a 3 immagini di sfondo (la prima è `image`)
  answered?: boolean // false = nessuna fonte verificata risponde
}

export type StartResponse = { story_id: string; mode?: Mode; place: Place; nearby: Nearby[]; section: Section }
export type StoryResponse = { story_id: string; mode?: Mode; place: Place; nearby: Nearby[]; sections: Section[] }
