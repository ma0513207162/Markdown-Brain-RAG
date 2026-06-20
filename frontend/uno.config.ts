import {
  defineConfig,
  presetAttributify,
  presetUno,
  transformerDirectives,
} from "unocss";

export default defineConfig({
  presets: [
    presetUno(), // 完美兼容 Tailwind 所有类名
    presetAttributify(), // 开启 Vue 最爱的属性模式
  ],
  transformers: [
    transformerDirectives(), // 核心补丁：让 @apply 生效
  ],
  theme: {
    colors: {
      brandBg: "#f3f3f1",
      brandAccent: "#99afb5",
      brandGray: {
        50: "#f8f8f6",
        100: "#eaeaec",
        200: "#d4d6d8",
        300: "#a9adb3",
        400: "#7e848c",
        500: "#5a6069",
        600: "#3d434d",
        700: "#2d3748",
        800: "#1a202c",
        900: "#0f141e",
      },
    },
    fontFamily: {
      sans: [
        "Inter",
        "system-ui",
        "-apple-system",
        "BlinkMacSystemFont",
        "Segoe UI",
        "Helvetica Neue",
        "Arial",
        "sans-serif",
      ],
    },
    animation: {
      "fade-in": "fadeIn 0.5s ease-out forwards",
      "slide-up": "slideUp 0.5s ease-out forwards",
      "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
      typewriter: "typewriter 2s steps(40) 1s forwards",
      blink: "blink 1s step-end infinite",
    },
    keyframes: {
      fadeIn: {
        "0%": { opacity: "0", transform: "translateY(10px)" },
        "100%": { opacity: "1", transform: "translateY(0)" },
      },
      slideUp: {
        "0%": { opacity: "0", transform: "translateY(20px)" },
        "100%": { opacity: "1", transform: "translateY(0)" },
      },
      typewriter: {
        "0%": { width: "0" },
        "100%": { width: "100%" },
      },
      blink: {
        "0%, 100%": { opacity: "1" },
        "50%": { opacity: "0" },
      },
    },
  },
});
