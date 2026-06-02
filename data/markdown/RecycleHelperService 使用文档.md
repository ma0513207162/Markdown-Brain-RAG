---

## `RecycleHelperService` 使用文档

当你在 service 中覆写了 `delete` 方法（直接调用 `entity.delete(ids)` 绕过框架默认回收机制时），需要手动调用 `recycleHelper.record()` 来确保数据进入回收站。

### 1. 注入

```typescript
import { Inject } from '@midwayjs/core';
import { RecycleHelperService } from '../../recycle/service/helper';

export class SomeService extends BaseService {
  @Inject()
  recycleHelper: RecycleHelperService;
```

### 2. 调用

**最简单方式（自动推断 userId 和 dataName，不建议）：**

```typescript
async delete(ids: any) {
  // 1. 业务校验...
  // 2. 查询待删数据（必须）
  const dataList = await this.entityRepo.find({ where: { id: ids } });
  // 3. 记录回收站
  await this.recycleHelper.record(EntityClass, dataList, this.baseCtx);
  // 4. 物理删除
  await this.entityRepo.delete(ids);
}
```

**推荐方式（显式传入 userId 和 dataName，更可靠，强烈推荐）：**

```typescript
async delete(ids: any) {
  // 1. 业务校验...
  // 2. 查询待删数据
  const dataList = await this.entityRepo.find({ where: { id: ids } });
  // 3. 获取操作人
  const userId = this.baseCtx.admin?.userId || this.baseCtx.user?.id;
  // 4. 记录回收站，传入明确参数
  await this.recycleHelper.record(
    EntityClass,
    dataList,
    this.baseCtx,
    userId,
  );
  // 5. 物理删除
  await this.entityRepo.delete(ids);
}
```

### 3. 参数说明

| 参数          | 类型           | 必填 | 说明                                           |
| ------------- | -------------- | ---- | ---------------------------------------------- |
| `entityClass` | `Function`     | ✅    | 实体类，如 `CustomerStageEntity`               |
| `data`        | `any \| any[]` | ✅    | 被删除的数据（**必须先查询出来再传入**）       |
| `ctx`         | `any`          | ✅    | 请求上下文，传 `this.baseCtx` 即可             |
| `userId`      | `number`       | 可选 | 操作人 ID，不传则从 ctx 推断，但建议传         |
| `dataName`    | `string`       | 可选 | 删除内容描述，不传则自动从 data 提取，但建议传 |

### 4. 完整示例（带业务校验）

以 `customer/service/stage.ts` 为例：

```typescript
async delete(ids: number[]) {
  // 业务校验
  for (const id of ids) {
    const count = await this.customerInfoEntity.count({ where: { status: id } });
    if (count > 0) {
      const stage = await this.customerStageEntity.findOneBy({ id });
      throw new CoolCommException(`阶段「${stage?.name || id}」已被 ${count} 个客户使用`);
    }
  }
  // 回收站记录
  const dataList = await this.customerStageEntity.find({ where: { id: ids } });
  const userId = this.baseCtx.admin?.userId || this.baseCtx.user?.id;
  await this.recycleHelper.record(CustomerStageEntity, dataList, this.baseCtx, userId);
  // 物理删除
  await this.customerStageEntity.delete(ids);
}
```

### 5. 不需要改动的场景

- 没有覆写 `delete`、走框架默认删除的 service → 自动触发回收
- 已调用 `super.delete(ids)` 的自定义 delete → 自动触发回收
- 明确标注「不经过回收站」的模块（如 `plugin`）→ 无需调用