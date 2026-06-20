<script setup lang="ts">
/**
 * 机构端后台主布局：侧边栏 + 顶栏 + 内容区。
 */
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import AppSidebar from '@/components/layout/AppSidebar.vue'

const collapsed = ref(false)
const route = useRoute()

const pageTitles: Record<string, string> = {
  '/': '数据看板',
  '/health-profile': '心理档案',
  '/alert-center': '预警中心',
  '/course-management': '课程管理',
}

const pageTitle = () => {
  if (route.path.startsWith('/health-profile')) return pageTitles['/health-profile']
  return pageTitles[route.path] ?? '体心共育'
}
</script>

<template>
  <div class="flex h-full min-h-screen">
    <AppSidebar :collapsed="collapsed" @toggle="collapsed = !collapsed" />

    <div class="flex min-w-0 flex-1 flex-col">
      <!-- 顶栏 -->
      <header
        class="flex h-16 shrink-0 items-center justify-between border-b border-slate-200/80 bg-white px-6"
      >
        <div>
          <h1 class="text-lg font-semibold text-slate-800">{{ pageTitle() }}</h1>
          <p class="text-xs text-slate-400">SomaMind · 青少年心理健康服务系统</p>
        </div>
        <div class="flex items-center gap-3">
          <span
            class="hidden rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500 sm:inline"
          >
            演示机构
          </span>
          <div
            class="flex h-9 w-9 items-center justify-center rounded-full bg-brand-100 text-sm font-medium text-brand-700"
          >
            管
          </div>
        </div>
      </header>

      <!-- 主内容 -->
      <main class="flex-1 overflow-auto p-4 sm:p-6 lg:p-8">
        <router-view />
      </main>
    </div>
  </div>
</template>
