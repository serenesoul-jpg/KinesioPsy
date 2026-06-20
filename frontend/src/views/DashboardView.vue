<script setup lang="ts">
/** 数据看板占位页 */
</script>

<template>
  <div class="space-y-6">
    <section class="panel-card">
      <h2 class="panel-title">机构数据概览</h2>
      <p class="panel-subtitle">班级 / 学校多层级统计将在后续阶段接入</p>
      <div class="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div
          v-for="stat in [
            { label: '在册学生', value: '128' },
            { label: '本月评测', value: '86' },
            { label: '预警待处理', value: '5' },
            { label: '课程场次', value: '12' },
          ]"
          :key="stat.label"
          class="rounded-xl bg-slate-50 p-4"
        >
          <p class="text-sm text-slate-500">{{ stat.label }}</p>
          <p class="mt-2 text-3xl font-bold text-slate-800">{{ stat.value }}</p>
        </div>
      </div>
    </section>
  </div>
</template>
