import "@unocss/reset/tailwind.css"; // 核心补丁：引入 Tailwind 重置样式，防止基本布局坍塌
import "virtual:uno.css"; // 引入 UnoCSS 核心虚拟样式
import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./App.vue";
import "./assets/style.css";

const app = createApp(App);
app.use(createPinia());
app.mount("#app");
