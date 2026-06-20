import type { PsychTraitScores, MentalHealthTrendPoint } from '@/types/health-profile'

/** 侧边栏导航项 */
export interface NavItem {
  name: string
  label: string
  path: string
  icon: string
}

export const NAV_ITEMS: NavItem[] = [
  { name: 'dashboard', label: '数据看板', path: '/', icon: 'chart-bar' },
  { name: 'health-profile', label: '心理档案', path: '/health-profile', icon: 'user-heart' },
  { name: 'alert-center', label: '预警中心', path: '/alert-center', icon: 'bell-alert' },
  { name: 'course-management', label: '课程管理', path: '/course-management', icon: 'academic-cap' },
]

/** 演示用 mock 数据 — 后续替换为 API 响应 */
export function createMockDashboardData(): import('@/types/health-profile').HealthProfileDashboardData {
  return {
    studentId: 'STU-2026-001',
    studentName: '张*明',
    className: '初一（3）班',
    lastAssessmentDate: '2026-06-15',
    riskLevel: 'attention',
    traits: {
      anxietyLevel: 62,
      impulseControl: 71,
      frustrationTolerance: 58,
      selfConfidence: 74,
      socialTendency: 68,
    },
    trend: buildLastSixMonthsTrend(),
  }
}

function buildLastSixMonthsTrend(): MentalHealthTrendPoint[] {
  const months = ['2026-01', '2026-02', '2026-03', '2026-04', '2026-05', '2026-06']
  const values = [72, 70, 68, 65, 67, 71]
  return months.map((month, i) => ({ month, index: values[i] }))
}

/** 将 PsychTraitScores 转为雷达图数值数组（与 RADAR_DIMENSIONS 顺序一致） */
export function traitsToRadarValues(traits: PsychTraitScores): number[] {
  return [
    traits.anxietyLevel,
    traits.impulseControl,
    traits.frustrationTolerance,
    traits.selfConfidence,
    traits.socialTendency,
  ]
}
