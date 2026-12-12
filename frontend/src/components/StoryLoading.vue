<script setup lang="ts">
import { store } from '../store'
import SectionSkeleton from './SectionSkeleton.vue'
</script>

<template>
  <SectionSkeleton v-if="store.searchingArchive" :question="store.startingQuestion || 'Near you'"
    :steps="['Looking for matching archive entries…']" />
  <SectionSkeleton
    v-else-if="store.startingQuestion"
    :question="store.startingQuestion"
    :steps="['Searching verified pages…', 'Reading what they say…', 'Writing your answer…']"
  />
  <SectionSkeleton v-else question="What can I do here?" :steps="['Finding your spot in Camerino…', 'Searching verified pages…', 'Writing its story…']" />
</template>
