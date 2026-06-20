<script setup lang="ts">
/** 预警中心占位页 */
</script>

<template>
  <section class="panel-card">
    <h2 class="panel-title">预警通知中心</h2>
    <p class="panel-subtitle">异常指标自动预警与处理工单（阶段三后续接入）</p>
    <div
      class="mt-8 flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 py-16 text-slate-400"
    >
      <svg class="mb-3 h-12 w-12" viewBox="0 0 24 24" fill="currentColor">
        <path
          d="M12 22c1.1 0 2-.9 2-2h-4c0 1.1.9 2 2 2zm6-6V11c0-3.07-1.63-5.64-4.5-6.32V4c0-.83-.67-1.5-1.5-1.5s-1.5.67-1.5 1.5v.68C7.64 5.36 6 7.92 6 11v5l-2 2v1h16v-1l-2-2z"
        />
      </svg>
      <p class="text-sm">暂无待处理预警</p>
    </div>
  </section>
</template>
