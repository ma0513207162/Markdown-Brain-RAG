# Plan: 动态页面配置系统（低代码表单/页面设计器）

## TL;DR

基于 Vue3 + TypeScript + Element Plus 技术栈，在现有 CRM 系统（`tq-crm-client` + `tq-crm-server`）的基础上，构建一套完整的"动态页面配置"系统，支持客户/订单相关页面的可视化拖拽配置与 Schema 驱动的动态渲染。

---

## 1. 核心技术选型

### 拖拽库：推荐 **vuedraggable@next** (基于 Sortable.js)[SortableJS/Vue.Draggable: Vue drag-and-drop component based on Sortable.js](https://github.com/SortableJS/Vue.Draggable)

| 方案 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **vuedraggable@next** | ✓ 项目已安装 sortablejs<br/>✓ Vue3 原生支持<br/>✓ 组件式 API，与 Vue template 无缝集成<br/>✓ 社区成熟，文档完善 | drag ghost 样式需要额外处理 | ⭐⭐⭐⭐⭐ |
| vfloat / vue-dndrop | Vue3 友好 | 社区较小 | ⭐⭐⭐ |
| @formkit/drag-and-drop | 轻量、TypeScript 友好 | 相对较新，生态不如 vuedraggable | ⭐⭐⭐ |
| 原生 HTML5 Drag & Drop | 无依赖 | 实现复杂，维护成本高 | ⭐⭐ |

**推荐理由**：项目中已存在 `sortablejs` 依赖，`vuedraggable@next` 是对 Sortable.js 的官方 Vue3 封装，拖拽排序能力经过大量生产验证，适合左侧面板→中间画布的组件拖拽以及画布内组件排序场景。

### 动态渲染：自研 Schema Renderer（不引入额外大库）

| 方案 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **自研 `DynamicFormRenderer`** | ✓ 完全可控<br/>✓ 与现有 Element Plus 组件深度集成<br/>✓ 无额外依赖<br/>✓ 灵活扩展自定义业务组件 | 需要开发人力 | ⭐⭐⭐⭐⭐ |
| Formily (Alibaba) | 功能强大，协议完善 | 太重（包体积大），与现有设计体系集成成本高 | ⭐⭐ |
| Vue Form Generator | 轻量 | 维护停滞，Vue3 支持不完善 | ⭐ |
| Element Plus 原生动态渲染 | 无依赖 | 缺乏布局和条件逻辑引擎，需大量手动封装 | ⭐⭐⭐ |

**推荐理由**：现有系统已经大量使用 Element Plus 组件，自研渲染器可以精确复用现有模式（级联选择器、远程搜索、省市区联动、附件上传等），且不引入额外包体积负担。

### 状态管理：**Pinia Module**（项目已使用）

直接使用现有 Pinia 生态，新增 `useFormDesignerStore` 管理设计器状态，新增 `useDynamicFormStore` 管理渲染态数据。

---

## 2. 数据结构设计 (JSON Schema DSL)

### 核心 Schema 定义

```typescript
// ========== 核心 DSL 类型定义 ==========

/** 组件类型枚举 — 涵盖 Element Plus + 业务组件 */
type WidgetType =
  | 'input' | 'textarea' | 'number' | 'select' | 'multi-select'
  | 'radio' | 'checkbox' | 'switch' | 'date' | 'datetime'
  | 'cascader' | 'tree-select' | 'upload' | 'rate' | 'slider'
  | 'divider' | 'text' | 'html'
  // 业务组件
  | 'customer-source-cascader'   // 客户来源级联
  | 'area-cascader'              // 省市区级联
  | 'town-select'                // 乡镇/街道选择
  | 'remote-customer-select'     // 远程客户搜索
  | 'customer-tag-select'        // 客户标签多选
  | 'stage-select'               // 客户阶段
  | 'category-select'            // 客户分类
  | 'user-select'                // 员工选择器
  | 'goods-table'                // 商品表格
  | 'file-upload'                // 附件上传
  | 'order-goods-table'          // 订单商品表格
  | 'performance-split'          // 业绩占比

/** 字段元数据 */
interface FieldSchema {
  /** 字段唯一标识（对应 API 字段名） */
  model: string
  /** 展示标签 */
  label: string
  /** 组件类型 */
  type: WidgetType
  /** 默认值 */
  defaultValue?: any
  /** 占位文本 */
  placeholder?: string
  /** 组件宽度（栅格数 1-24），默认 6 */
  span: number
  /** 是否可见 */
  visible: boolean
  /** 校验规则（复用 Element Plus 规则格式） */
  rules?: FormItemRule[]
  /** 组件特有 props */
  props?: Record<string, any>
  /** 选项数据源（select / cascader 等用到） */
  options?: SchemaOption[]
  /** 选项数据源标识（运行时从 store 提取） */
  optionSourceKey?: string
  /** 子字段（用于表格或分组） */
  children?: FieldSchema[]
}

/** 选项数据结构 */
interface SchemaOption {
  label: string
  value: string | number
  children?: SchemaOption[]
  color?: string
}

/** 表单分组（对应一个 section） */
interface FormSection {
  /** 分组标识 */
  key: string
  /** 分组标题 */
  title: string
  /** 图标 */
  icon?: string
  /** 是否折叠 */
  collapsed?: boolean
  /** 分组内的字段列表 */
  fields: FieldSchema[]
}

/** 完整页面配置 */
interface PageSchema {
  /** Schema 版本号 */
  version: string
  /** 页面类型标识 */
  pageType: 'customer-form' | 'customer-detail' | 'order-form' | 'customer-list' | 'order-list'
  /** 布局模式 */
  layout: 'single-row' | 'grid'
  /** 表单分组 */
  sections: FormSection[]
  /** 全局配置 */
  global?: {
    labelWidth?: number | 'auto'
    labelPosition?: 'left' | 'right' | 'top'
    size?: 'large' | 'default' | 'small'
  }
}
```

### 示例 JSON

```json
{
  "version": "1.0",
  "pageType": "customer-form",
  "layout": "grid",
  "global": {
    "labelWidth": 100,
    "labelPosition": "right",
    "size": "default"
  },
  "sections": [
    {
      "key": "basic",
      "title": "基础信息",
      "icon": "User",
      "fields": [
        { "model": "name", "label": "客户名", "type": "input", "span": 6, "visible": true, "rules": [{ "required": true, "message": "请输入客户名" }] },
        { "model": "nickName", "label": "昵称", "type": "input", "span": 6, "visible": true },
        { "model": "phone", "label": "电话号码", "type": "input", "span": 6, "visible": true, "rules": [{ "required": true, "message": "请输入电话号码" }] },
        { "model": "phone2", "label": "备用号码", "type": "input", "span": 6, "visible": true }
      ]
    },
    {
      "key": "location",
      "title": "地址信息",
      "icon": "Location",
      "fields": [
        { "model": "area", "label": "省/市/区", "type": "area-cascader", "span": 6, "visible": true },
        { "model": "town", "label": "乡镇/街道", "type": "town-select", "span": 6, "visible": true, "props": { "dependsOn": "area" } },
        { "model": "address", "label": "详细地址", "type": "input", "span": 12, "visible": true }
      ]
    },
    {
      "key": "attributes",
      "title": "客户属性",
      "icon": "Collection",
      "fields": [
        { "model": "sourceId", "label": "来源", "type": "customer-source-cascader", "span": 6, "visible": true, "optionSourceKey": "sources" },
        { "model": "categoryId", "label": "客户分类", "type": "category-select", "span": 6, "visible": true, "optionSourceKey": "categories" },
        { "model": "status", "label": "客户阶段", "type": "stage-select", "span": 6, "visible": true, "optionSourceKey": "stages" },
        { "model": "tagIds", "label": "客户标签", "type": "customer-tag-select", "span": 6, "visible": true, "optionSourceKey": "tags" }
      ]
    },
    {
      "key": "attachment",
      "title": "附件",
      "icon": "Upload",
      "fields": [
        { "model": "files", "label": "附件", "type": "file-upload", "span": 24, "visible": true }
      ]
    }
  ]
}
```

---

## 3. 架构设计与组件拆分

### 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                      管理端（设计器）                              │
│  ┌─────────────┐  ┌──────────────────┐  ┌──────────────────┐   │
│  │   物料面板   │  │   设计器画布      │  │   属性配置面板    │   │
│  │ Materials   │  │   Canvas/Editor   │  │   SettingsPanel  │   │
│  │             │  │                  │  │                  │   │
│  │ 文本输入     │  │ [字段1][字段2]   │  │ 字段名: ____     │   │
│  │ 数字输入     │  │ [字段3][字段4]   │  │ 是否必填: [x]    │   │
│  │ 下拉选择     │  │ [字段5         ] │  │ 宽度: [▼] 6      │   │
│  │ 日期选择     │  │                  │  │ 默认值: ____     │   │
│  │ 省市区级联   │  │ (拖拽排序)       │  │                  │   │
│  │ 客户来源     │  │                  │  │                  │   │
│  └─────────────┘  └──────────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                            │ 保存为 JSON
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      运行时（渲染端）                              │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           DynamicFormRenderer / DetailRenderer            │   │
│  │                                                          │   │
│  │  Schema JSON ──► 解析器 ──► 组件工厂 ──► 渲染出完整表单   │   │
│  │                                                          │   │
│  │  支持：校验、联动、条件显隐、远程数据加载                   │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### 组件树

```
src/
├── modules/
│   └── page-designer/                    # 页面设计器模块
│       ├── index.vue                      # 设计器入口（三栏布局）
│       ├── store/
│       │   └── useFormDesignerStore.ts    # 设计器状态管理 Pinia
│       ├── types/
│       │   └── schema.ts                  # DSL 类型定义
│       ├── materials/
│       │   ├── index.vue                  # 物料面板容器
│       │   ├── MaterialItem.vue           # 单个物料项
│       │   └── material-list.ts           # 物料注册清单
│       ├── canvas/
│       │   ├── DesignerCanvas.vue         # 中间画布
│       │   ├── CanvasSection.vue          # 画布中的分组区域（可拖拽排序）
│       │   ├── CanvasField.vue            # 画布中的单个字段（可拖拽、选中）
│       │   └── CanvasToolbar.vue          # 画布工具栏（添加分组、保存等）
│       ├── settings/
│       │   ├── SettingsPanel.vue          # 右侧属性配置面板
│       │   ├── FieldSettings.vue          # 字段属性配置
│       │   └── SectionSettings.vue        # 分组属性配置
│       └── preview/
│           └── DesignerPreview.vue        # 设计器内的预览模式
├── components/
│   └── dynamic-form/                      # 动态渲染引擎（运行时）
│       ├── DynamicFormRenderer.vue        # 表单渲染器入口
│       ├── DynamicDetailRenderer.vue      # 详情页渲染器入口
│       ├── DynamicListRenderer.vue        # 列表页渲染器入口（列配置）
│       ├── render-widgets/
│       │   ├── index.ts                   # 组件注册映射表
│       │   ├── BaseInput.vue              # 文本输入
│       │   ├── BaseNumber.vue             # 数字输入
│       │   ├── BaseSelect.vue             # 下拉选择
│       │   ├── BaseCascader.vue           # 级联选择
│       │   ├── BaseDate.vue               # 日期选择
│       │   └── ...                        # 其他基础组件封装
│       └── business-widgets/
│           ├── AreaCascader.vue           # 省市区级联（复用现有 utils/chinaArea）
│           ├── TownSelect.vue             # 乡镇选择（联动现有逻辑）
│           ├── CustomerSourceCascader.vue # 客户来源级联
│           ├── CustomerTagSelect.vue      # 客户标签多选
│           ├── RemoteCustomerSelect.vue   # 远程客户搜索
│           ├── GoodsTable.vue             # 商品表格
│           ├── FileUploadWidget.vue       # 附件上传
│           └── ...
│       ├── hooks/
│       │   ├── useFormData.ts             # 表单数据管理与校验
│       │   ├── useSchemaParser.ts         # Schema 解析与预处理
│       │   └── useFieldDeps.ts            # 字段联动逻辑
│       └── utils/
│           └── schema-validator.ts        # Schema 校验工具
├── api/
│   └── page-config.ts                     # 页面配置 CRUD API
└── store/
    └── modules/
        └── dynamicForm.ts                 # 运行时表单数据状态
```

### 数据流

```
用户拖拽操作
    │
    ▼
useFormDesignerStore (设计器状态)
    │  ├─ schema: PageSchema       ← 当前编辑的 Schema
    │  ├─ selectedField: string    ← 当前选中的字段 key
    │  ├─ dragSource: WidgetType   ← 当前拖拽的物料
    │  └─ history: SchemaSnapshot[] ← 撤销/重做栈
    │
    ├─ actions: addField, removeField, moveField, updateFieldProps, addSection, ...
    │
    ▼
保存 ──► POST /api/page-config ──► 数据库 page_config 表
    │
    ▼
运行时加载 ──► GET /api/page-config?pageType=customer-form
    │
    ▼
useDynamicFormStore (渲染态)
    │  ├─ schema: PageSchema       ← 从 API 加载
    │  └─ formData: Record<string, any> ← 表单数据
    │
    ▼
DynamicFormRenderer ──► 解析 Schema ──► 渲染组件树
```

---

## 4. 与现有代码的集成策略

### 4.1 可复用为"物料"的现有组件

| 现有组件 | 对应物料类型 | 复用方式 |
|----------|-------------|----------|
| `customer-form.vue` 中的字段模式 | 可作为新配置的"参考模板" | 提取其渲染逻辑到 render-widgets，配置化后不直接复用组件 |
| `ReCol` (components/ReCol) | 栅格布局包装器 | 直接复用，`DynamicFormRenderer` 内部用 ReCol 包裹每个字段 |
| `SearchMultiSelect` | 搜索多选 | 封装为 business-widget/SearchMultiSelectWidget |
| `SearchTreeSelect` | 树选择 | 封装为 business-widget/SearchTreeSelectWidget |
| `ReDialog` | 弹窗管理 | 动态生成的表单也可以使用 ReDialog 弹窗 |
| `utils/chinaArea.ts` | 省市区联动 | 直接复用，封装到 AreaCascader widget |
| `utils/useUpload.ts` | 文件上传 | 直接复用，封装到 FileUploadWidget |
| 各 tab 组件 (address-tab, record-tab 等) | 详情页 tab 配置 | 作为详情页 schema 的子 section 配置 |
| `order-goods-table` 相关代码 | 商品表格 | 封装为 GoodsTableWidget |

### 4.2 数据库层面配合

在 `tq-crm-server` 中新增实体：

```typescript
// server/src/modules/page-designer/entity/page-config.ts
@Entity('sys_page_config')
class PageConfigEntity {
  @PrimaryGeneratedColumn()
  id: number

  @Column({ comment: '页面类型标识' })
  pageType: string        // 'customer-form' | 'customer-detail' | 'order-form' | ...

  @Column({ type: 'text', comment: '页面名称' })
  name: string

  @Column({ type: 'json', comment: '页面配置 JSON Schema' })
  schema: PageSchema

  @Column({ comment: '是否启用', default: true })
  isActive: boolean

  @Column({ comment: '版本号', default: 1 })
  version: number

  @Column({ type: 'bigint', comment: '租户ID', nullable: true })
  tenantId: number

  // 时间戳由 BaseEntity 提供
}
```

每个页面类型可以有多条配置，但只有一个 `isActive=true` 的版本。也可以简化设计：每个 pageType 对应一条记录（升级时直接覆盖）。

### 4.3 平滑迁移策略

**不破坏现有业务逻辑的渐进式迁移方案：**

1. **双轨并行**：现有硬编码页面（`customer-form.vue`、`order/add.vue` 等）保持原样，动态配置引擎作为"可选模式"同时存在
2. **配置覆盖开关**：在路由或页面 store 中增加一个 `useDynamicLayout: boolean` 开关。当启用且存在有效配置时，使用 DynamicFormRenderer 渲染；否则使用传统硬编码页面
3. **迁移路径**：
   - 阶段一：先用设计器配置出与现有硬编码页面"功能等价"的 Schema
   - 阶段二：管理员通过配置管理界面为特定角色/部门启用动态配置
   - 阶段三：验证稳定后，逐步废弃硬编码版本
4. **兼容层**：动态渲染器生成的表单数据格式与现有 API 接口完全一致，后端无感知

---

## 5. 详细的实施步骤

### 阶段一：基础设施与 DSL 定义（预计 3-5 天）

| 步骤 | 任务 | 文件 | 并行 |
|------|------|------|------|
| 1.1 | 定义完整的 DSL 类型（`PageSchema`, `FieldSchema`, `FormSection`, `WidgetType` 等） | `tq-crm-client/src/modules/page-designer/types/schema.ts` | - |
| 1.2 | 开发 Schema 校验工具函数 | `tq-crm-client/src/modules/page-designer/utils/schema-validator.ts` | 与 1.1 并行 |
| 1.3 | 后端新增 `sys_page_config` 实体 + CRUD API | 服务端 `src/modules/page-designer/` | 与 1.1 并行 |
| 1.4 | 前端新增 `page-config.ts` API 层 | `tq-crm-client/src/api/page-config.ts` | 与 1.3 并行 |
| 1.5 | 新增 Pinia Store：`useFormDesignerStore` | `tq-crm-client/src/modules/page-designer/store/useFormDesignerStore.ts` | 依赖 1.1 |
| 1.6 | 物料注册表 `material-list.ts`（定义所有可用组件及其默认属性） | `tq-crm-client/src/modules/page-designer/materials/material-list.ts` | 依赖 1.1 |

**验证**：DSL 类型编译通过，后端 API 可 CRUD 配置，Store 状态可正常操作。

### 阶段二：设计器核心功能（预计 5-7 天）

| 步骤 | 任务 | 文件 | 并行 |
|------|------|------|------|
| 2.1 | 实现物料面板（MaterialPanel） | `materials/index.vue` + `MaterialItem.vue` | - |
| 2.2 | 实现设计器画布（支持拖入、排序、选中） | `canvas/DesignerCanvas.vue` + `CanvasSection.vue` + `CanvasField.vue` | 依赖 2.1 |
| 2.3 | 实现属性配置面板 | `settings/SettingsPanel.vue` + `FieldSettings.vue` + `SectionSettings.vue` | 依赖 1.5 |
| 2.4 | 设计器三栏布局入口页面 | `modules/page-designer/index.vue` | 依赖 2.1-2.3 |
| 2.5 | 实现画布分组管理（增删分组、分组排序） | 集成到 `DesignerCanvas.vue` | 依赖 2.2 |
| 2.6 | 实现保存/加载配置流程 | 设计器入口 + API | 依赖 2.4 + 阶段一 API |
| 2.7 | 可选：撤销/重做功能 | `useFormDesignerStore` 增加历史栈 | 依赖 1.5 |

**验证**：设计器可正常拖拽物料到画布、调整顺序、修改属性、保存配置并重新加载。

### 阶段三：动态渲染引擎（预计 5-7 天）

| 步骤 | 任务 | 文件 | 并行 |
|------|------|------|------|
| 3.1 | 组件注册映射表 + 基础 widget 封装（input, number, select, date 等） | `render-widgets/index.ts` + `BaseInput.vue` + `BaseNumber.vue` + ... | - |
| 3.2 | 业务 widget 封装（AreaCascader, CustomerSourceCascader, TagSelect, FileUpload 等） | `business-widgets/*.vue` | 与 3.1 并行 |
| 3.3 | 实现表单渲染器 `DynamicFormRenderer` | `dynamic-form/DynamicFormRenderer.vue` | 依赖 3.1 + 3.2 |
| 3.4 | 表单数据管理与校验 Hooks | `hooks/useFormData.ts` + `useSchemaParser.ts` | 与 3.3 并行 |
| 3.5 | 字段联动逻辑（如省市区→乡镇联动、条件显隐） | `hooks/useFieldDeps.ts` | 依赖 3.3 |
| 3.6 | 实现详情页渲染器 `DynamicDetailRenderer` | `DynamicDetailRenderer.vue` | 依赖 3.1 |
| 3.7 | 实现列表列配置渲染器 `DynamicListRenderer`（按配置渲染表格列） | `DynamicListRenderer.vue` | 依赖 3.1 |

**验证**：渲染器加载任意有效 Schema 能正确渲染出完整表单，提交的数据格式符合后端预期。

### 阶段四：集成与迁移（预计 4-6 天）

| 步骤 | 任务 | 文件 | 并行 |
|------|------|------|------|
| 4.1 | 为现有客户表单页面创建"等价"配置数据 | 管理后台设计器操作 | - |
| 4.2 | 改造客户表单页 `customer/form/index.vue`：增加配置开关，可选使用动态渲染 | `customer/form/index.vue` | 依赖 3.3 + 4.1 |
| 4.3 | 改造客户详情页 `customer/detail/index.vue`：信息卡片区域使用动态渲染 | `customer/detail/index.vue` | 依赖 3.6 + 4.1 |
| 4.4 | 改造订单新建页 `order/list/add.vue`：基本信息区域使用动态渲染 | `order/list/add.vue` | 依赖 3.3 + 4.1 |
| 4.5 | 改造客户列表页 `customer/index.vue`：表格列配置动态化 | `customer/index.vue` | 依赖 3.7 |
| 4.6 | 设计器管理路由 + 权限控制（仅管理员可进入设计器） | 路由模块 + store/permission | 依赖 2.4 |
| 4.7 | 端到端测试与 Bug 修复 | - | 依赖 4.2-4.6 |

**验证**：所有改造页面功能与原硬编码页面一致，可通过配置开关无缝切换，管理员可在线修改配置并立即生效。

### 阶段五：优化与增强（预计 3-5 天，可选）

| 步骤 | 任务 |
|------|------|
| 5.1 | 支持配置多版本管理（版本比对、回滚） |
| 5.2 | 支持按角色/部门分配不同的页面配置 |
| 5.3 | Schema 导出/导入功能 |
| 5.4 | 设计器响应式预览（移动端/平板适配） |
| 5.5 | 性能优化：大数据量 Schema 的虚拟列表渲染 |

---

## 决策记录

| 决策 | 选择 | 理由 |
|------|------|------|
| 拖拽库 | vuedraggable@next | 项目已装 sortablejs，生态成熟，Vue3 友好 |
| Schema 渲染 | 自研 DynamicFormRenderer | 完全可控，与现有组件深度集成，无额外依赖 |
| 状态管理 | 新增 Pinia Store | 复用现有架构，与项目一致 |
| 存储方式 | 后端 JSON 字段 (typeorm json column) | 简单灵活，Schema 结构变更无需改表 |
| 迁移策略 | 双轨并行 + 配置开关 | 零风险渐进式迁移，不影响现有业务流程 |
| 设计器路由 | 独立模块，管理员权限 | 与业务页面解耦，安全性好 |

## 排除范围（明确不做）

- 不实现代码生成器（不根据 Schema 生成 .vue 文件）
- 不实现自定义脚本/公式引擎
- 不实现移动端 H5 适配（仅桌面端）
- 不实现跨租户的配置模板市场

---

## 亟待澄清的问题

1. **配置粒度**：每个客户表单配置是"全局唯一"还是"可按部门/角色分配不同配置"？推荐先用全局唯一，后续扩展多版本。
2. **设计器访问入口**：独立路由 `/page-designer` 还是嵌入到系统设置菜单？推荐独立路由并受权限控制。
3. **订单表单的特殊性**：订单包含商品表格（GoodsTable）这种复杂组件，其内部逻辑（增删行、批量计算）是保留现有 JS 逻辑还是也抽象为配置的一部分？推荐保留现有逻辑，用 `GoodsTableWidget` 作为整体组件包装。