/**
 * ECharts 按需注册与主题常量。
 * 全局仅注册一次，供 BaseChart / 业务图表复用。
 */
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { RadarChart, LineChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  RadarComponent,
} from 'echarts/components'

let registered = false

export function registerEChartsModules(): void {
  if (registered) return
  use([
    CanvasRenderer,
    RadarChart,
    LineChart,
    TitleComponent,
    TooltipComponent,
    LegendComponent,
    GridComponent,
    RadarComponent,
  ])
  registered = true
}

/** 品牌色板，供各图表统一引用 */
export const CHART_COLORS = {
  primary: '#3384fc',
  primaryLight: 'rgba(51, 132, 252, 0.25)',
  secondary: '#10b981',
  accent: '#8b5cf6',
  grid: '#e2e8f0',
  text: '#64748b',
  textDark: '#334155',
} as const
