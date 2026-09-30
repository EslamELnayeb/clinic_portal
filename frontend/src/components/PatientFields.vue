<template>
  <div class="space-y-4">
    <UiField v-if="show('full_name')" v-model="model.full_name" :label="t('full_name')" autocomplete="name"
      :error="errors.full_name" :readonly="locked('full_name')" :hint="locked('full_name') ? t('locked_hint') : ''" />

    <fieldset v-if="show('gender')">
      <legend class="label">{{ t('gender') }}</legend>
      <div class="grid grid-cols-2 gap-2" role="radiogroup">
        <ChoiceCard v-for="g in ['Female', 'Male']" :key="g" :title="t(g.toLowerCase())" :selected="model.gender === g"
          :disabled="locked('gender')" @click="model.gender = g" />
      </div>
      <p v-if="errors.gender" class="mt-1.5 text-sm font-medium text-red-600" role="alert">{{ errors.gender }}</p>
    </fieldset>

    <UiField v-if="show('date_of_birth')" v-model="model.date_of_birth" :label="t('date_of_birth')" type="date" :max="today"
      :error="errors.date_of_birth" :readonly="locked('date_of_birth')" />

    <div v-if="show('city')">
      <label for="pf-city" class="label">{{ t('city') }}</label>
      <select id="pf-city" v-model="model.city" class="field" :disabled="locked('city')" :aria-invalid="!!errors.city || undefined"
        :class="errors.city && '!border-red-400'">
        <option value="" disabled>{{ t('choose') }}</option>
        <option v-for="c in options?.cities || []" :key="c" :value="c">{{ c }}</option>
      </select>
      <p v-if="errors.city" class="mt-1.5 text-sm font-medium text-red-600" role="alert">{{ errors.city }}</p>
    </div>

    <div v-if="show('district')">
      <UiField v-model="model.district" :label="t('district')" icon="search" list="pf-districts" autocomplete="off"
        :placeholder="t('search_district')" :error="errors.district" :readonly="locked('district')" />
      <datalist id="pf-districts"><option v-for="d in options?.districts || []" :key="d" :value="d" /></datalist>
    </div>

    <UiField v-if="show('email')" v-model.trim="model.email" :label="t('email')" type="email" dir="ltr" autocomplete="email"
      optional :error="errors.email" />
  </div>
</template>

<script setup>
import { t } from '@/i18n'
import { todayISO } from '@/format'
import UiField from './ui/UiField.vue'
import ChoiceCard from './ui/ChoiceCard.vue'

const model = defineModel({ type: Object, required: true })
const props = defineProps({
  errors: { type: Object, default: () => ({}) },
  options: Object,
  fields: { type: Array, default: null },
  editable: { type: Array, default: null }, // Customer fieldnames the patient may still fill
})
const today = todayISO()
const show = (f) => !props.fields || props.fields.includes(f)
const locked = (f) => !!props.editable && !props.editable.includes(f === 'full_name' ? 'customer_name' : f)
</script>
