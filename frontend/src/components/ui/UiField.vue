<template>
  <div>
    <label :for="id" class="label">
      {{ label }} <span v-if="optional" class="font-normal text-muted">({{ t('optional') }})</span>
    </label>
    <div class="relative">
      <span v-if="icon" class="pointer-events-none absolute inset-y-0 start-0 grid w-12 place-items-center text-muted">
        <Icon :name="icon" />
      </span>
      <input :id="id" ref="input" v-bind="$attrs" :value="modelValue" :type="inputType"
        class="field" :class="[icon && 'ps-12', type === 'password' && 'pe-12', error && '!border-red-400 focus:!ring-red-200']"
        :aria-invalid="!!error || undefined" :aria-describedby="describedBy"
        @input="$emit('update:modelValue', $event.target.value)" @blur="$emit('blur')" />
      <button v-if="type === 'password'" type="button"
        class="absolute inset-y-0 end-0 grid w-12 place-items-center rounded-e-xl text-muted hover:text-brand-700"
        :aria-label="visible ? t('hide_password') : t('show_password')" :aria-pressed="visible" @click="visible = !visible">
        <Icon :name="visible ? 'eye-off' : 'eye'" />
      </button>
    </div>
    <p v-if="error" :id="`${id}-err`" class="mt-1.5 flex items-center gap-1.5 text-sm font-medium text-red-600" role="alert">
      <Icon name="alert" :size="16" />{{ error }}
    </p>
    <p v-else-if="hint" :id="`${id}-hint`" class="mt-1.5 text-sm text-muted">{{ hint }}</p>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { t } from '@/i18n'
import Icon from './Icon.vue'

defineOptions({ inheritAttrs: false })
const props = defineProps({
  modelValue: [String, Number], label: String, type: { type: String, default: 'text' }, error: String, hint: String,
  icon: String, optional: Boolean,
  id: { type: String, default: () => `f-${Math.random().toString(36).slice(2, 8)}` },
})
defineEmits(['update:modelValue', 'blur'])
const visible = ref(false)
const input = ref(null)
const inputType = computed(() => (props.type === 'password' && visible.value ? 'text' : props.type))
const describedBy = computed(() => (props.error ? `${props.id}-err` : props.hint ? `${props.id}-hint` : undefined))
defineExpose({ focus: () => input.value?.focus() })
</script>
