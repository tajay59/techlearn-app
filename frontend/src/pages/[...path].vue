<script setup lang="ts">
import { useRoute } from 'vue-router'
import PageNotFound from '@/components/PageNotFound.vue'

const route = useRoute()
</script>

<template>
  <PageNotFound :path="route.path" />
</template>
