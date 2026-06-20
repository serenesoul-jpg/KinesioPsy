<script setup lang="ts">
/**
 * 五维心理特质雷达图。
 * 展示焦虑、冲动控制、抗挫折、自信心、社交倾向。
 */
import { computed } from 'vue'
import BaseChart from './BaseChart.vue'
import type { PsychTraitScores } from '@/types/health-profile'
import type { EChartsOption } from 'echarts'
import { buildPsychRadarChartOption, mergeChartOption } from '@/utils/chart-options'

const props = withDefaults(
  defineProps<{
    traits: PsychTraitScores
    benchmark?: PsychTraitScores
    title?: string
    height?: string
    loading?: boolean
    optionOverride?: Partial<EChartsOption>
  }>(),
  {
    title: '五维心理特质',
    height: '360px',
    loading: false,
  },
)

const chartOption = computed(() => {
  const base = buildPsychRadarChartOption({
    traits: props.traits,
    benchmark: props.benchmark,
    title: props.title,
  })
  return mergeChartOption(base, props.optionOverride)
})
</script>

<template>
  <BaseChart :option="chartOption" :height="height" :loading="loading" />
</template>
