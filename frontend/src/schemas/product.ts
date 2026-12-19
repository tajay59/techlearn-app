import { z } from 'zod'

// Zod 4 schema for the product CRUD form.
// Mirrors the FastAPI Pydantic model in services/shop-svc/models/product.py.

export const CATEGORY_VALUES = ['mcu', 'sensors', 'pcbs', 'cables', 'tools'] as const
export const STOCK_VALUES    = ['in_stock', 'low', 'backorder'] as const
export const BADGE_VALUES    = ['staff_pick', 'best_seller', 'new', 'bundle_savings', 'workshop_favourite'] as const

export const productSchema = z.object({
  sku: z
    .string()
    .trim()
    .min(3,  { message: 'SKU must be at least 3 characters' })
    .max(64, { message: 'SKU is too long' })
    .regex(/^[A-Za-z0-9\-_]+$/, { message: 'SKU may only contain letters, digits, dashes and underscores' }),

  category: z.enum(CATEGORY_VALUES, { message: 'Pick a category' }),

  name: z
    .string()
    .trim()
    .min(1,   { message: 'Name is required' })
    .max(200, { message: 'Name is too long' }),

  description: z
    .string()
    .max(2000, { message: 'Description is too long' })
    .default(''),

  tags: z
    .array(z.string().trim().min(1).max(40))
    .max(20, { message: 'Up to 20 tags' })
    .default([]),

  price: z
    .number({ message: 'Price must be a number' })
    .min(0,        { message: 'Price cannot be negative' })
    .max(100_000,  { message: 'Price is unreasonably high' }),

  stock: z.enum(STOCK_VALUES).default('in_stock'),

  stock_count: z
    .number()
    .int()
    .min(0)
    .max(100_000)
    .nullable()
    .optional(),

  badge: z.enum(BADGE_VALUES).nullable().optional(),

  bundle_savings: z
    .number()
    .int()
    .min(0)
    .max(10_000)
    .nullable()
    .optional(),

  tutorial_paths: z
    .array(z.string().trim().min(1).max(80))
    .max(20, { message: 'Up to 20 tutorial paths' })
    .default([]),

  image_ids: z
    .array(z.string().min(1))
    .max(20, { message: 'Up to 20 images' })
    .default([]),
})
.superRefine((data, ctx) => {
  if (data.stock === 'low' && (data.stock_count == null || data.stock_count <= 0)) {
    ctx.addIssue({
      code: 'custom',
      path: ['stock_count'],
      message: 'Stock count required when status is "low"',
    })
  }
  if (data.badge === 'bundle_savings' && (data.bundle_savings == null || data.bundle_savings <= 0)) {
    ctx.addIssue({
      code: 'custom',
      path: ['bundle_savings'],
      message: 'Savings amount required when badge is "bundle savings"',
    })
  }
})

export type ProductFormValues = z.infer<typeof productSchema>

export function emptyProductForm(): ProductFormValues {
  return {
    sku:            '',
    category:       'mcu',
    name:           '',
    description:    '',
    tags:           [],
    price:          0,
    stock:          'in_stock',
    stock_count:    null,
    badge:          null,
    bundle_savings: null,
    tutorial_paths: [],
    image_ids:      [],
  }
}

/**
 * Map Zod issues to a { path: message } record for binding to PrimeVue inputs.
 */
export function formatIssues(issues: z.core.$ZodIssue[]): Record<string, string> {
  const out: Record<string, string> = {}
  for (const issue of issues) {
    const key = issue.path.map(String).join('.') || '_root'
    if (!out[key]) out[key] = issue.message
  }
  return out
}
