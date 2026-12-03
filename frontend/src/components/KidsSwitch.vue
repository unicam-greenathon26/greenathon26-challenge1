<script setup lang="ts">
import Icon from './Icon.vue'
defineProps<{ modelValue: boolean }>()
defineEmits<{ 'update:modelValue': [v: boolean] }>()
</script>

<template>
  <button
    type="button"
    role="switch"
    :aria-checked="modelValue"
    class="flex h-10 items-center gap-2 rounded-full pl-3 pr-1.5 text-[14px] font-semibold transition-colors"
    :class="modelValue ? 'bg-sun-soft text-sun-ink' : 'bg-well text-ink-2 hover:bg-well-2'"
    @click="$emit('update:modelValue', !modelValue)"
  >
    <Icon name="kids" :size="18" />
    Kids
    <span class="relative h-6 w-10 rounded-full transition-colors duration-200" :class="modelValue ? 'bg-sun' : 'bg-[#cfd3d0]'">
      <span
        class="absolute top-0.5 left-0.5 h-5 w-5 rounded-full bg-white shadow-[0_1px_3px_rgb(0_0_0/0.25)] transition-transform duration-300 ease-[var(--ease-out-expo)]"
        :class="modelValue ? 'translate-x-4' : ''"
      />
    </span>
  </button>
</template>
