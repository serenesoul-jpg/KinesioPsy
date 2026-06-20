<script setup lang="ts">
/**
 * 近半年心理健康指数折线图。
 */
import { computed } from 'vue'
import BaseChart from './BaseChart.vue'
import type { MentalHealthTrendPoint } from '@/types/health-profile'
import type { EChartsOption } from 'echarts'
import {
  buildMentalHealthTrendChartOption,
  mergeChartOption,
} from '@/utils/chart-options'

const props = withDefaults(
  defineProps<{
    trend: MentalHealthTrendPoint[]
    title?: string
    height?: string
    loading?: boolean
    optionOverride?: Partial<EChartsOption>
  }>(),
  {
    title: '近半年心理健康指数趋势',
    height: '360px',
    loading: false,
  },
)

const chartOption = computed(() => {
  const base = buildMentalHealthTrendChartOption({
    trend: props.trend,
    title: props.title,
  })
  return mergeChartOption(base, props.optionOverride)
})
</script>

<template>
  <BaseChart :option="chartOption" :height="height" :loading="loading" />
</template>
