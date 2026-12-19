export type CategoryKey = 'mcu' | 'sensors' | 'pcbs' | 'cables' | 'tools'
export type StockStatus = 'in_stock' | 'low' | 'backorder'
export type BadgeKey    = 'staff_pick' | 'best_seller' | 'new' | 'bundle_savings' | 'workshop_favourite'

export interface Product {
  id:              string
  sku:             string
  category:        CategoryKey
  name:            string
  description:     string
  tags:            string[]
  price:           number
  stock:           StockStatus
  stock_count?:    number | null
  badge?:          BadgeKey | null
  bundle_savings?: number | null
  tutorial_paths:  string[]
  image_ids:       string[]
  created_at:      string
  updated_at:      string
}

export interface ProductPayload {
  sku:             string
  category:        CategoryKey
  name:            string
  description:     string
  tags:            string[]
  price:           number
  stock:           StockStatus
  stock_count?:    number | null
  badge?:          BadgeKey | null
  bundle_savings?: number | null
  tutorial_paths:  string[]
  image_ids:       string[]
}

export interface WarehouseStats {
  skus:            number
  in_stock:        number
  low:             number
  backorder:       number
  categories:      number
  same_day_cutoff: string
  lab_status:      string
  lab_engineers:   number
}

export interface CategoryCounts {
  all: number
  mcu?: number
  sensors?: number
  pcbs?: number
  cables?: number
  tools?: number
  [k: string]: number | undefined
}

export const CATEGORY_META: Array<{ key: 'all' | CategoryKey; label: string; icon: string }> = [
  { key: 'all',     label: 'All products',     icon: '◇' },
  { key: 'mcu',     label: 'Microcontrollers', icon: '⌘' },
  { key: 'sensors', label: 'Sensors',          icon: '◐' },
  { key: 'pcbs',    label: 'PCBs & kits',      icon: '▦' },
  { key: 'cables',  label: 'Cables & power',   icon: '∿' },
  { key: 'tools',   label: 'Tools',            icon: '✕' },
]

export function categoryLabel(key: string): string {
  return CATEGORY_META.find(c => c.key === key)?.label ?? key
}
