import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue')
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('../views/AdminLayout.vue'),
    redirect: '/admin/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('../views/admin/Dashboard.vue')
      },
      {
        path: 'students',
        name: 'Students',
        component: () => import('../views/admin/Students.vue')
      },
      {
        path: 'exams',
        name: 'Exams',
        component: () => import('../views/admin/Exams.vue')
      },
      {
        path: 'video',
        name: 'Video',
        component: () => import('../views/admin/Video.vue')
      }
    ]
  },
  {
    path: '/exam',
    name: 'Exam',
    component: () => import('../views/Exam.vue')
  },
  {
    path: '/student-register',
    name: 'StudentRegister',
    component: () => import('../views/StudentRegister.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && to.path !== '/exam' && to.path !== '/student-register' && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router
