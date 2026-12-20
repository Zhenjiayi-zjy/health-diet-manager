import { describe, it, expect } from 'vitest'
import { formatDate, todayStr } from './date'

describe('formatDate 日期格式化', () => {
  it('格式化为 YYYY-MM-DD', () => {
    expect(formatDate(new Date(2026, 11, 14))).toBe('2026-12-14')
  })

  it('月份和日期补零', () => {
    expect(formatDate(new Date(2026, 0, 5))).toBe('2026-01-05')
  })

  it('todayStr 返回 10 位日期字符串', () => {
    expect(todayStr()).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })
})
