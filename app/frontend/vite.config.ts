import { defineConfig } from 'vite-plus'

export default defineConfig({
  fmt: { singleQuote: true, semi: false },
  lint: {
    rules: {
      'no-debugger': 'off',
      'no-alert': 'error',
    },
  },
})
