---
name: tailwind-to-unocss
description: 专门用于将 Vue+Vite 项目从 Tailwind CSS 平滑迁移到 UnoCSS 的全自动技能，包含样式防坍塌补丁。
---

# Tailwind CSS 至 UnoCSS 完美迁移 SOP 规范

当你激活此技能时，请作为资深前端架构师，严格按照以下步骤对当前的 Vue + Vite 项目进行无缝迁移，必须确保已有样式绝不坍塌：

## 第一步：清理旧依赖
1. 从 `package.json` 中卸载 Tailwind 相关包：`tailwindcss`、`postcss`、`autoprefixer` 及其专属插件。

## 第二步：安装新依赖与防坍塌补丁
1. 安装 UnoCSS 核心包及重置样式包：
   `npm install -D unocss @unocss/reset`

## 第三步：创建全新的 `uno.config.ts`
1. 在项目根目录创建 `uno.config.ts`。
2. **必须**配置 `transformerDirectives` 以兼容原有的 `@apply` 语法。
3. 示例配置：
   ```typescript
   import { defineConfig, presetAttributify, presetUno, transformerDirectives } from 'unocss'

   export default defineConfig({
     presets: [
       presetUno(), // 完美兼容 Tailwind 所有类名
       presetAttributify(), // 开启 Vue 最爱的属性模式
     ],
     transformers: [
       transformerDirectives(), // 核心补丁：让 @apply 生效
     ],
   })
   ```

## 第四步：修改 `vite.config.ts`
1. 引入并注册 UnoCSS 的 Vite 插件：
   ```typescript
   import { defineConfig } from 'vite'
   import vue from '@vitejs/plugin-vue'
   import UnoCSS from 'unocss/vite'

   export default defineConfig({
     plugins: [
       vue(),
       UnoCSS(),
     ],
   })
   ```

## 第五步：重置入口文件 `main.ts`（关键顺序）
1. 找到项目的全局 CSS 引入，删除旧的 `@tailwind` 指令。
2. 在 `main.ts` 的**最顶部**引入样式，**严格遵循以下顺序**：
   ```typescript
   import '@unocss/reset/tailwind.css' // 核心补丁：引入 Tailwind 重置样式，防止基本布局坍塌
   import 'virtual:uno.css' // 引入 UnoCSS 核心虚拟样式
   ```

## 第六步：编译验证
1. 自动运行 `npm run build` 或 `npm run dev`，检查控制台是否有未解析的 Tailwind 指令报错，并进行定向修复。