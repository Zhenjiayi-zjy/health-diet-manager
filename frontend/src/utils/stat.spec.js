import { describe, it, expect } from 'vitest'
import {
  formatDate,
  todayStr,
  lastNDays,
  calcAverage,
  calcMax,
  countReached,
  reachRate,
  reachLabel,
  diffText
} from './stat'

describe('formatDate', () => {
  it('把 Date 格式化为 YYYY-MM-DD', () => {
    expect(formatDate(new Date(2026, 0, 5))).toBe('2026-01-05')
  })
  it('非法输入返回空字符串', () => {
    expect(formatDate('not-a-date')).toBe('')
  })
})

describe('todayStr', () => {
  it('返回今天日期字符串', () => {
    expect(todayStr()).toMatch(/^\d{4}-\d{2}-\d{2}$/)
  })
})

describe('lastNDays', () => {
  it('返回 7 天且升序，最后一天为 endDate', () => {
    const res = lastNDays(7, new Date(2026, 11, 17))
    expect(res).toHaveLength(7)
    expect(res[0]).toBe('2026-12-11')
    expect(res[6]).toBe('2026-12-17')
  })
})

describe('calcAverage', () => {
  it('计算平均值', () => {
    expect(calcAverage([1000, 2000])).toBe(1500)
  })
  it('空数组返回 0', () => {
    expect(calcAverage([])).toBe(0)
  })
  it('支持保留小数位', () => {
    expect(calcAverage([1000, 1001], 1)).toBe(1000.5)
  })
})

describe('calcMax', () => {
  it('返回最大值', () => {
    expect(calcMax([1, 9, 5])).toBe(9)
  })
  it('空数组返回 0', () => {
    expect(calcMax([])).toBe(0)
  })
})

describe('countReached', () => {
  it('统计大于 0 且不超过目标的个数', () => {
    expect(countReached([1500, 1800, 2000, 0], 1800)).toBe(2)
  })
  it('目标无效返回 0', () => {
    expect(countReached([1500], 0)).toBe(0)
  })
})

describe('reachRate', () => {
  it('计算百分比', () => {
    expect(reachRate(3, 7)).toBe(43)
  })
  it('总数为 0 返回 0', () => {
    expect(reachRate(0, 0)).toBe(0)
  })
})

describe('reachLabel', () => {
  it('无数据返回 info', () => {
    expect(reachLabel(0, 0).type).toBe('info')
  })
  it('高达标率返回 success', () => {
    expect(reachLabel(6, 7).type).toBe('success')
  })
})

describe('diffText', () => {
  it('超标文案', () => {
    expect(diffText(2000, 1800)).toBe('超出 200 千卡')
  })
  it('未超标文案', () => {
    expect(diffText(1000, 1800)).toBe('还可摄入 800 千卡')
  })
  it('刚好达标', () => {
    expect(diffText(1800, 1800)).toBe('刚好达标')
  })
})
