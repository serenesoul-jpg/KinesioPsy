import type { EChartsOption } from 'echarts'

import {
  RADAR_DIMENSIONS,
  type PsychTraitScores,
  type MentalHealthTrendPoint,
} from '@/types/health-profile'
import { traitsToRadarValues } from '@/constants/navigation'
import { CHART_COLORS } from '@/composables/useECharts'

export interface BuildRadarChartOptions {
  traits: PsychTraitScores
  /** 对比基准（如班级均值），可选 */
  benchmark?: PsychTraitScores
  title?: string
}

/**
 * 构建五维心理特质雷达图 ECharts 配置。
 * 维度：焦虑水平、冲动控制、抗挫折能力、自信心、社交倾向。
 */
export function buildPsychRadarChartOption(
  options: BuildRadarChartOptions,
): EChartsOption {
  const { traits, benchmark, title = '五维心理特质' } = options

  const indicator = RADAR_DIMENSIONS.map((d) => ({
    name: d.label,
    max: d.max,
  }))

  const seriesData: Record<string, unknown>[] = [
    {
      name: '当前评测',
      value: traitsToRadarValues(traits),
      areaStyle: { color: CHART_COLORS.primaryLight },
      lineStyle: { color: CHART_COLORS.primary, width: 2 },
      itemStyle: { color: CHART_COLORS.primary },
    },
  ]

  if (benchmark) {
    seriesData.push({
      name: '班级均值',
      value: traitsToRadarValues(benchmark),
      areaStyle: { color: 'rgba(16, 185, 129, 0.12)' },
      lineStyle: { color: CHART_COLORS.secondary, width: 2, type: 'dashed' },
      itemStyle: { color: CHART_COLORS.secondary },
    })
  }

  return {
    color: [CHART_COLORS.primary, CHART_COLORS.secondary],
    title: {
      text: title,
      left: 0,
      top: 0,
      textStyle: { fontSize: 14, fontWeight: 600, color: CHART_COLORS.textDark },
    },
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255,255,255,0.96)',
      borderColor: CHART_COLORS.grid,
      textStyle: { color: CHART_COLORS.textDark, fontSize: 12 },
    },
    legend: {
      bottom: 0,
      itemWidth: 12,
      itemHeight: 12,
      textStyle: { color: CHART_COLORS.text, fontSize: 12 },
    },
    radar: {
      center: ['50%', '52%'],
      radius: '62%',
      splitNumber: 4,
      axisName: {
        color: CHART_COLORS.text,
        fontSize: 12,
      },
      splitLine: { lineStyle: { color: CHART_COLORS.grid } },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(248,250,252,0.8)', 'rgba(255,255,255,0.4)'],
        },
      },
      indicator,
    },
    series: [
      {
        type: 'radar',
        symbol: 'circle',
        symbolSize: 6,
        data: seriesData,
      },
    ],
  }
}

export interface BuildTrendChartOptions {
  trend: MentalHealthTrendPoint[]
  title?: string
}

/**
 * 构建近半年心理健康指数折线图 ECharts 配置。
 */
export function buildMentalHealthTrendChartOption(
  options: BuildTrendChartOptions,
): EChartsOption {
  const { trend, title = '近半年心理健康指数趋势' } = options
  const months = trend.map((p) => p.month)
  const values = trend.map((p) => p.index)

  return {
    color: [CHART_COLORS.primary],
    title: {
      text: title,
      left: 0,
      top: 0,
      textStyle: { fontSize: 14, fontWeight: 600, color: CHART_COLORS.textDark },
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255,255,255,0.96)',
      borderColor: CHART_COLORS.grid,
      textStyle: { color: CHART_COLORS.textDark, fontSize: 12 },
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [params]
        const item = list[0] as { axisValue: string; value: number }
        return `${item.axisValue}<br/>心理健康指数：<strong>${item.value}</strong>`
      },
    },
    grid: {
      left: 48,
      right: 24,
      top: 48,
      bottom: 32,
      containLabel: false,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: months,
      axisLine: { lineStyle: { color: CHART_COLORS.grid } },
      axisLabel: { color: CHART_COLORS.text, fontSize: 11 },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      splitNumber: 5,
      axisLine: { show: false },
      axisLabel: { color: CHART_COLORS.text, fontSize: 11 },
      splitLine: { lineStyle: { color: CHART_COLORS.grid, type: 'dashed' } },
    },
    series: [
      {
        name: '心理健康指数',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 3, color: CHART_COLORS.primary },
        itemStyle: { color: CHART_COLORS.primary, borderWidth: 2, borderColor: '#fff' },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(51, 132, 252, 0.28)' },
              { offset: 1, color: 'rgba(51, 132, 252, 0.02)' },
            ],
          },
        },
        data: values,
        markLine: {
          silent: true,
          symbol: 'none',
          lineStyle: { type: 'dashed', color: CHART_COLORS.secondary },
          label: { formatter: '健康基准 70', color: CHART_COLORS.secondary, fontSize: 11 },
          data: [{ yAxis: 70 }],
        },
      },
    ],
  }
}

/** 深拷贝并合并 ECharts option（浅层覆盖） */
export function mergeChartOption<T extends EChartsOption>(
  base: T,
  override?: Partial<T>,
): T {
  if (!override) return base
  return { ...base, ...override } as T
}
