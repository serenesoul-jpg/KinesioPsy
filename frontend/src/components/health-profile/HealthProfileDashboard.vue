<script setup lang="ts">
/**
 * 心理档案数据大屏组件。
 *
 * 聚合展示：
 * - 学生基本信息与风险等级
 * - 五维心理特质雷达图（PsychRadarChart）
 * - 近半年心理健康指数折线图（MentalHealthTrendChart）
 *
 * 高复用：通过 props 注入数据，mock / API 均可对接。
 */
import { computed } from 'vue'
import PsychRadarChart from '@/components/charts/PsychRadarChart.vue'
import MentalHealthTrendChart from '@/components/charts/MentalHealthTrendChart.vue'
import {
  RADAR_DIMENSIONS,
  RISK_LEVEL_LABELS,
  RISK_LEVEL_STYLES,
  type HealthProfileDashboardData,
  type PsychTraitScores,
} from '@/types/health-profile'

const props = withDefaults(
  defineProps<{
    data: HealthProfileDashboardData
    loading?: boolean
    /** 班级均值对比线（雷达图） */
    classBenchmark?: PsychTraitScores
  }>(),
  { loading: false },
)

const riskBadgeClass = computed(
  () => RISK_LEVEL_STYLES[props.data.riskLevel],
)

/** 特质卡片列表，便于网格展示各维度数值 */
const traitCards = computed(() =>
  RADAR_DIMENSIONS.map((dim) => ({
    label: dim.label,
    value: props.data.traits[dim.key],
  })),
)

const latestTrendIndex = computed(() => {
  const points = props.data.trend
  return points.length ? points[points.length - 1].index : 0
})

const trendDelta = computed(() => {
  const points = props.data.trend
  if (points.length < 2) return 0
  return points[points.length - 1].index - points[points.length - 2].index
})
</script>

<template>
  <div class="space-y-6">
    <!-- 顶部信息栏 -->
    <section class="panel-card">
      <div
        class="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between"
      >
        <div class="flex items-start gap-4">
          <div
            class="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-500 to-brand-700 text-xl font-bold text-white shadow-panel"
          >
            {{ data.studentName.charAt(0) }}
          </div>
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <h2 class="text-xl font-bold text-slate-800">
                {{ data.studentName }}
              </h2>
              <span
                :class="[
                  'inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset',
                  riskBadgeClass,
                ]"
              >
                {{ RISK_LEVEL_LABELS[data.riskLevel] }}
              </span>
            </div>
            <p class="mt-1 text-sm text-slate-500">
              {{ data.className }} · ID {{ data.studentId }}
            </p>
            <p class="text-xs text-slate-400">
              最近评测：{{ data.lastAssessmentDate }}
            </p>
          </div>
        </div>

        <!-- 关键指标摘要 -->
        <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:gap-4">
          <div class="rounded-xl bg-slate-50 px-4 py-3 text-center">
            <p class="text-xs text-slate-500">当前健康指数</p>
            <p class="mt-1 text-2xl font-bold text-brand-600">
              {{ latestTrendIndex }}
            </p>
          </div>
          <div class="rounded-xl bg-slate-50 px-4 py-3 text-center">
            <p class="text-xs text-slate-500">较上月变化</p>
            <p
              :class="[
                'mt-1 text-2xl font-bold',
                trendDelta >= 0 ? 'text-emerald-600' : 'text-rose-600',
              ]"
            >
              {{ trendDelta >= 0 ? '+' : '' }}{{ trendDelta }}
            </p>
          </div>
          <div
            class="col-span-2 rounded-xl bg-slate-50 px-4 py-3 text-center sm:col-span-1"
          >
            <p class="text-xs text-slate-500">评测维度</p>
            <p class="mt-1 text-2xl font-bold text-slate-700">5</p>
          </div>
        </div>
      </div>
    </section>

    <!-- 五维特质数值卡片 -->
    <section class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
      <div
        v-for="card in traitCards"
        :key="card.label"
        class="panel-card !p-4 text-center transition hover:shadow-panel"
      >
        <p class="text-xs text-slate-500">{{ card.label }}</p>
        <p class="mt-2 text-2xl font-bold text-slate-800">{{ card.value }}</p>
        <div class="mx-auto mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            class="h-full rounded-full bg-brand-500 transition-all"
            :style="{ width: `${card.value}%` }"
          />
        </div>
      </div>
    </section>

    <!-- 图表双栏：雷达 + 折线 -->
    <section class="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <div class="panel-card">
        <p class="panel-title">五维心理特质雷达图</p>
        <p class="panel-subtitle">
          基于动捕行为指纹与多模态评测融合结果
        </p>
        <div class="mt-4">
          <PsychRadarChart
            :traits="data.traits"
            :benchmark="classBenchmark"
            :loading="loading"
            height="380px"
          />
        </div>
      </div>

      <div class="panel-card">
        <p class="panel-title">心理健康指数趋势</p>
        <p class="panel-subtitle">近半年综合指数变化（含动捕 + 量表）</p>
        <div class="mt-4">
          <MentalHealthTrendChart
            :trend="data.trend"
            :loading="loading"
            height="380px"
          />
        </div>
      </div>
    </section>
  </div>
</template>
