好的，以下是本次全部创建和改动的模块总结：

---

## 后端（Service + Controller + Entity）

| 文件                                             | 操作       | 说明                                                         |
| ------------------------------------------------ | ---------- | ------------------------------------------------------------ |
| `src/modules/customer/service/merge.ts`          | **新增**   | 合并核心 Service：`searchKeyword()` 搜索 + `merge()` 合并（含 phone 去重、tagIds 合并、9张关联表迁移、回收站写入、日志记录、双方通知） |
| `src/modules/customer/controller/app/merge.ts`   | **新增**   | 两个接口：`POST /app/customer/merge/searchMerge` 和 `POST /app/customer/merge/merge` |
| `src/modules/customer/controller/admin/merge.ts` | **已删除** | 原在 admin 目录，已移至 app 目录                             |
| `src/modules/customer/entity/log.ts`             | **修改**   | action dict 追加 `'合并'`（index 11）                        |
| `src/modules/notice/entity/notice.ts`            | **修改**   | 通知类型 dict 追加 `'合并'`（index 12）                      |
| `src/modules/notice/service/notice.ts`           | **修改**   | typeLabel/title 映射表追加 type=12，新增 `createMergeNotice()` 方法 |

---

## 前端（页面 + API + 路由）

| 文件                                 | 操作     | 说明                                                         |
| ------------------------------------ | -------- | ------------------------------------------------------------ |
| `src/views/customer/merge/index.vue` | **新增** | 合并客户独立页面：搜索框 + el-table（checkbox 多选 + radio 保留）+ 确认弹窗 + 合并按钮 |
| `src/api/customer.ts`                | **修改** | 新增 `MergeCustomerItem` 接口、`searchMergeCustomers()` 和 `mergeCustomer()` API |
| `src/router/modules/remaining.ts`    | **修改** | 新增 `/customer/merge/index` 路由（`CustomerMerge`）         |