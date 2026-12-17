// src/utils/stat.js
// 统计相关纯函数。第七周 date.js 合并后可改为从 './date' 引入

/** Date 或时间字符串 → YYYY-MM-DD */
export function formatDate(d) {
  const date = d instanceof Date ? d : new Date(d)
  if (Number.isNaN(date.getTime())) return ''
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

/** 今天 YYYY-MM-DD（本地时区，避免 toISOString 的 UTC 偏移） */
export function todayStr() {
  return formatDate(new Date())
}

/** 最近 n 天日期数组，升序，最后一个是 endDate（默认今天） */
export function lastNDays(n = 7, endDate = new Date()) {
  const res = []
  const end = endDate instanceof Date ? new Date(endDate) : new Date(endDate)
  for (let i = n - 1; i >= 0; i--) {
    const d = new Date(end)
    d.setDate(d.getDate() - i)
    res.push(formatDate(d))
  }
  return res
}

/** 平均值，空数组返回 0，digits 为保留小数位 */
export function calcAverage(list, digits = 0) {
  if (!Array.isArray(list) || list.length === 0) return 0
  const sum = list.reduce((acc, v) => acc + (Number(v) || 0), 0)
  const p = Math.pow(10, digits)
  return Math.round((sum / list.length) * p) / p
}

/** 最大值，空数组返回 0 */
export function calcMax(list) {
  if (!Array.isArray(list) || list.length === 0) return 0
  return Math.max(...list.map((v) => Number(v) || 0))
}

/** 达标天数：热量 > 0 且 <= 目标值 */
export function countReached(list, target) {
  const t = Number(target) || 0
  if (!Array.isArray(list) || t <= 0) return 0
  return list.filter((v) => {
    const c = Number(v) || 0
    return c > 0 && c <= t
  }).length
}

/** 达标率 0~100 整数 */
export function reachRate(reached, total) {
  if (!total) return 0
  return Math.round((reached / total) * 100)
}

/** 达标情况标签 */
export function reachLabel(reached, total) {
  if (!total) return { text: '暂无数据', type: 'info' }
  const rate = reachRate(reached, total)
  if (rate >= 85) return { text: '保持得很好', type: 'success' }
  if (rate >= 60) return { text: '基本达标', type: 'warning' }
  return { text: '需要加强', type: 'danger' }
}

/** 热量差值文案 */
export function diffText(total, target) {
  const diff = (Number(total) || 0) - (Number(target) || 0)
  if (diff > 0) return `超出 ${diff} 千卡`
  if (diff < 0) return `还可摄入 ${Math.abs(diff)} 千卡`
  return '刚好达标'
}
