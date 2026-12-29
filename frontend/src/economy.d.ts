export type Pack = { name: string; price: number; boxes: number; mix: number }
export type Assumptions = { packs: Pack[]; variable: number; fixed: Record<string, number>; ramp: number[]; cash: number }
export type Month = { month: number; customers: number; revenue: number; costs: number; flow: number; balance: number }
export const DEFAULTS: Assumptions
export function total(fixed: Record<string, number>): number
export function arpu(packs: Pack[]): number
export function breakEven(a: Assumptions): number | null
export function projection(a: Assumptions): { months: Month[]; lowest: number; lowestMonth: number; need: number }
