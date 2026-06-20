/**
 * 心理档案相关类型定义。
 * 与 backend summary_scores / ai_engine PsychologicalScores 键名对齐。
 */

/** 五维心理特质（雷达图维度） */
export interface PsychTraitScores {
  anxietyLevel: number
  impulseControl: number
  frustrationTolerance: number
  selfConfidence: number
  socialTendency: number
}

/** 心理健康指数趋势数据点 */
export interface MentalHealthTrendPoint {
  /** 月份标签，如 "2025-12" */
  month: string
  /** 综合心理健康指数 0-100 */
  index: number
}

/** 心理档案大屏完整数据 */
export interface HealthProfileDashboardData {
  studentId: string
  studentName: string
  className: string
  lastAssessmentDate: string
  riskLevel: 'normal' | 'attention' | 'warning' | 'critical'
  traits: PsychTraitScores
  trend: MentalHealthTrendPoint[]
}

/** 雷达图维度元信息 */
export interface RadarDimensionMeta {
  key: keyof PsychTraitScores
  label: string
  max: number
}

export const RADAR_DIMENSIONS: RadarDimensionMeta[] = [
  { key: 'anxietyLevel', label: '焦虑水平', max: 100 },
  { key: 'impulseControl', label: '冲动控制', max: 100 },
  { key: 'frustrationTolerance', label: '抗挫折能力', max: 100 },
  { key: 'selfConfidence', label: '自信心', max: 100 },
  { key: 'socialTendency', label: '社交倾向', max: 100 },
]

export const RISK_LEVEL_LABELS: Record<HealthProfileDashboardData['riskLevel'], string> = {
  normal: '正常',
  attention: '需关注',
  warning: '预警',
  critical: '严重',
}

export const RISK_LEVEL_STYLES: Record<HealthProfileDashboardData['riskLevel'], string> = {
  normal: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  attention: 'bg-amber-50 text-amber-700 ring-amber-200',
  warning: 'bg-orange-50 text-orange-700 ring-orange-200',
  critical: 'bg-rose-50 text-rose-700 ring-rose-200',
}
