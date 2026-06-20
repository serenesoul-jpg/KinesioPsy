<script setup lang="ts">
/**
 * 通用 ECharts 容器组件。
 * 封装 vue-echarts，统一 loading / 空态 / 响应式高度。
 */
import { computed } from 'vue'
import VChart from 'vue-echarts'
import type { EChartsOption } from 'echarts'
import { registerEChartsModules } from '@/composables/useECharts'

registerEChartsModules()

const props = withDefaults(
  defineProps<{
    option: EChartsOption
    height?: string
    loading?: boolean
    autoresize?: boolean
  }>(),
  {
    height: '320px',
    loading: false,
    autoresize: true,
  },
)

const isEmpty = computed(() => {
  const series = props.option.series
  if (!series) return true
  const list = Array.isArray(series) ? series : [series]
  return list.every((s) => {
    const data = (s as { data?: unknown[] }).data
    return !data || (Array.isArray(data) && data.length === 0)
  })
})
</script>

<template>
  <div class="relative w-full" :style="{ height }">
    <div
      v-if="loading"
      class="absolute inset-0 z-10 flex items-center justify-center rounded-xl bg-white/70"
    >
      <span class="text-sm text-slate-500">加载中…</span>
    </div>

    <div
      v-else-if="isEmpty"
      class="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50"
    >
      <span class="text-sm text-slate-400">暂无图表数据</span>
    </div>

    <VChart
      v-else
      class="h-full w-full"
      :option="option"
      :autoresize="autoresize"
    />
  </div>
</template>
