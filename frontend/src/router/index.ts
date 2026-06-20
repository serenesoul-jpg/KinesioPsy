import { createRouter, createWebHistory } from 'vue-router'
import AdminLayout from '@/layouts/AdminLayout.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      component: AdminLayout,
      children: [
        {
          path: '',
          name: 'dashboard',
          component: () => import('@/views/DashboardView.vue'),
          meta: { title: '数据看板' },
        },
        {
          path: 'health-profile',
          name: 'health-profile',
          component: () => import('@/views/HealthProfileView.vue'),
          meta: { title: '心理档案' },
        },
        {
          path: 'alert-center',
          name: 'alert-center',
          component: () => import('@/views/AlertCenterView.vue'),
          meta: { title: '预警中心' },
        },
        {
          path: 'course-management',
          name: 'course-management',
          component: () => import('@/views/CourseManagementView.vue'),
          meta: { title: '课程管理' },
        },
      ],
    },
  ],
})

export default router
