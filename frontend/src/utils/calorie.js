// 计算总热量
export function calcTotal(list = []) {
  return list.reduce((sum, item) => sum + (Number(item.calorie) || 0), 0)
}

// 计算总热量与目标热量的差值，返回 { type, value }
// type: over(超标) / under(不足) / equal(达标)
export function calcDiff(total, target) {
  const t = Number(total) || 0
  const g = Number(target) || 0
  const value = t - g
  if (value > 0) return { type: 'over', value }
  if (value < 0) return { type: 'under', value: Math.abs(value) }
  return { type: 'equal', value: 0 }
}

// 差值展示文案
export function diffText(diff) {
  if (!diff) return ''
  if (diff.type === 'over') return `超标 ${diff.value} kcal`
  if (diff.type === 'under') return `不足 ${diff.value} kcal`
  return '刚好达标'
}

// 某类食物占总热量百分比
export function calcPercent(value, total) {
  const t = Number(total) || 0
  if (t === 0) return 0
  return Number(((Number(value) || 0) / t * 100).toFixed(1))
}
