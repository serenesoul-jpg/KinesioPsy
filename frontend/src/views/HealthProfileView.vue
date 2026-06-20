<script setup lang="ts">
/**
 * 心理档案页面 — 挂载数据大屏组件。
 */
import { ref } from 'vue'
import HealthProfileDashboard from '@/components/health-profile/HealthProfileDashboard.vue'
import { createMockDashboardData } from '@/constants/navigation'
import type { PsychTraitScores } from '@/types/health-profile'

const loading = ref(false)
const dashboardData = ref(createMockDashboardData())

/** 班级均值对比（雷达图基准线，演示数据） */
const classBenchmark: PsychTraitScores = {
  anxietyLevel: 55,
  impulseControl: 65,
  frustrationTolerance: 62,
  selfConfidence: 70,
  socialTendency: 66,
}
</script>

<template>
  <div>
    <HealthProfileDashboard
      :data="dashboardData"
      :class-benchmark="classBenchmark"
      :loading="loading"
    />
  </div>
</template>
