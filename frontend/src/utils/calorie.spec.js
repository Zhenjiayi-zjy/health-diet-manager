import { describe, it, expect } from 'vitest'
import { calcTotal, calcDiff, diffText, calcPercent } from './calorie'

describe('calcTotal 总热量计算', () => {
  it('正常累加多条记录', () => {
    const list = [{ calorie: 232 }, { calorie: 143 }, { calorie: 135 }]
    expect(calcTotal(list)).toBe(510)
  })

  it('空数组返回 0', () => {
    expect(calcTotal([])).toBe(0)
  })

  it('忽略 calorie 为空或非法的记录', () => {
    const list = [{ calorie: 100 }, { calorie: null }, { calorie: 'abc' }]
    expect(calcTotal(list)).toBe(100)
  })
})

describe('calcDiff 差值计算', () => {
  it('超标时返回 over', () => {
    expect(calcDiff(2000, 1800)).toEqual({ type: 'over', value: 200 })
  })

  it('不足时返回 under', () => {
    expect(calcDiff(1500, 1800)).toEqual({ type: 'under', value: 300 })
  })

  it('相等时返回 equal', () => {
    expect(calcDiff(1800, 1800)).toEqual({ type: 'equal', value: 0 })
  })
})

describe('diffText 文案', () => {
  it('超标文案正确', () => {
    expect(diffText({ type: 'over', value: 200 })).toBe('超标 200 kcal')
  })

  it('无数据时返回空串', () => {
    expect(diffText(null)).toBe('')
  })
})

describe('calcPercent 占比', () => {
  it('正常计算并保留一位小数', () => {
    expect(calcPercent(232, 1160)).toBe(20)
  })

  it('总热量为 0 时不报错', () => {
    expect(calcPercent(100, 0)).toBe(0)
  })
})
