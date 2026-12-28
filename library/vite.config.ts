import { defineConfig } from "vite-plus";

export default defineConfig({
  fmt: { singleQuote: false, semi: true },
  lint: {
    rules: {
      "no-debugger": "error",
      "no-alert": "off",
    },
  },
});
