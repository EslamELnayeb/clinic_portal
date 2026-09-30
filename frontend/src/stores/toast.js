import { defineStore } from 'pinia'

let seq = 0
export const useToast = defineStore('toast', {
  state: () => ({ items: [] }),
  actions: {
    show(text, kind = 'info', ms = 4500) {
      if (this.items.some((i) => i.text === text)) return // no duplicate stacks
      const id = ++seq
      this.items.push({ id, text, kind })
      if (this.items.length > 3) this.items.shift()
      setTimeout(() => this.remove(id), ms)
    },
    remove(id) { this.items = this.items.filter((i) => i.id !== id) },
    error(text) { this.show(text, 'error', 7000) },
    success(text) { this.show(text, 'success') },
  },
})
