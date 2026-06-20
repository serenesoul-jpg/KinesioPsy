<script setup lang="ts">
/**
 * 机构端通用侧边栏导航。
 * 包含：数据看板、心理档案、预警中心、课程管理。
 */
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NAV_ITEMS } from '@/constants/navigation'

const props = withDefaults(
  defineProps<{
    collapsed?: boolean
  }>(),
  { collapsed: false },
)

const emit = defineEmits<{
  toggle: []
}>()

const route = useRoute()
const router = useRouter()

const navItems = NAV_ITEMS

function isActive(path: string): boolean {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

function navigate(path: string) {
  router.push(path)
}

/** SVG 路径映射（内联图标，避免额外依赖） */
const iconPaths: Record<string, string> = {
  'chart-bar':
    'M3 13h4v8H3v-8zm5-10h4v18H8V3zm5 6h4v12h-4V9zm5 4h4v8h-4v-8z',
  'user-heart':
    'M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z',
  'bell-alert':
    'M12 22c1.1 0 2-.9 2-2h-4c0 1.1.9 2 2 2zm6-6V11c0-3.07-1.63-5.64-4.5-6.32V4c0-.83-.67-1.5-1.5-1.5s-1.5.67-1.5 1.5v.68C7.64 5.36 6 7.92 6 11v5l-2 2v1h16v-1l-2-2zm-2 1H8v-6c0-2.48 1.51-4.5 4-4.5s4 2.02 4 4.5v6z',
  'academic-cap':
    'M12 3L1 9l4 2.18v6L12 21l7-3.82v-6l2-1.09V17h2V9L12 3zm6.82 6L12 12.72 5.18 9 12 5.28 18.82 9zM17 15.99l-5 2.73-5-2.73v-3.72L12 15l5-2.73v3.72z',
}

const sidebarWidth = computed(() => (props.collapsed ? 'w-[72px]' : 'w-64'))
</script>

<template>
  <aside
    :class="[
      'flex h-full flex-col border-r border-slate-200/80 bg-white transition-all duration-300',
      sidebarWidth,
    ]"
  >
    <!-- Logo -->
    <div class="flex h-16 items-center gap-3 border-b border-slate-100 px-4">
      <div
        class="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-sm font-bold text-white"
      >
        体
      </div>
      <div v-if="!collapsed" class="min-w-0">
        <p class="truncate text-sm font-semibold text-slate-800">体心共育</p>
        <p class="truncate text-xs text-slate-400">机构管理端</p>
      </div>
    </div>

    <!-- 导航菜单 -->
    <nav class="flex-1 space-y-1 p-3" aria-label="主导航">
      <button
        v-for="item in navItems"
        :key="item.name"
        type="button"
        :title="item.label"
        :class="[
          'flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
          isActive(item.path)
            ? 'bg-brand-50 text-brand-700'
            : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900',
        ]"
        @click="navigate(item.path)"
      >
        <svg
          class="h-5 w-5 shrink-0"
          viewBox="0 0 24 24"
          fill="currentColor"
          aria-hidden="true"
        >
          <path :d="iconPaths[item.icon]" />
        </svg>
        <span v-if="!collapsed" class="truncate">{{ item.label }}</span>
      </button>
    </nav>

    <!-- 折叠切换 -->
    <div class="border-t border-slate-100 p-3">
      <button
        type="button"
        class="flex w-full items-center justify-center rounded-lg py-2 text-slate-400 transition hover:bg-slate-50 hover:text-slate-600"
        :aria-label="collapsed ? '展开侧边栏' : '折叠侧边栏'"
        @click="emit('toggle')"
      >
        <svg class="h-5 w-5" viewBox="0 0 24 24" fill="currentColor">
          <path
            :d="
              collapsed
                ? 'M10 6L8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6-6-6z'
                : 'M15.41 7.41L14 6l-6 6 6 6 1.41-1.41L10.83 12l4.58-4.59z'
            "
          />
        </svg>
      </button>
    </div>
  </aside>
</template>
