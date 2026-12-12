# RegPilot v3.0 迭代 SDD 系统规格说明书（企业级真实 IT-Mapping 资产目录引擎）

- **版本**：v3.0
- **创建日期**：2026-12-13
- **隐私安全红线**：所有真实客户 IT-Mapping CSV 资产仅在运行期通过服务端本地目录动态挂载读取，**严禁将任何客户私有 CSV 文件提交至 Git 仓库**；自动化测试与 CI 使用脱敏最小夹具（fixture）。

## 1. 支持的工业级 CSV 资产格式
1. **标准 RDM 模型 Mapping 表（17~19 列）**：`编号, 字段名称, 类型, 主键, 是否可空, 中文名称, 值域, 值域链接, 使用位置, 过滤条件, 源系统, 表中文名称, (ODS表), 表英文名称, 字段中文名称, (ODS字段), 字段英文名称, 加工逻辑, (备注), 访谈纪要`。
2. **监管标准码值字典（`代码目录.csv`）**：`码表编号, 码表名称, 排序号, 代码, 名称, 上级代码, 代码级别, 特别说明, 是否存值, 启用日期`。
3. **业务调研访谈排期表（`预约访谈*.csv`）**：自动汇总访谈场次、涉及业务部门与覆盖表清单，自动注入项目周报。

## 2. 核心新增 API 契约
| 方法 & 路径 | 职责 |
| :--- | :--- |
| `POST /api/mapping-catalog/mount` | 动态挂载指定本地 IT-Mapping 目录，全量解析所有业务表、`代码目录.csv` 与 `预约访谈*.csv` |
| `GET /api/mapping-catalog/summary` | 返回已挂载目录总览：表总数、总字段数、已映射完成率、监管制度引用统计矩阵、访谈进度 |
| `GET /api/mapping-catalog/tables` | 支持按关键词与监管制度（`CBRC`/`EAST5.0`/`新CAR`/`IMAS`/`征信`/`自贸区`）筛选表清单 |
| `GET /api/mapping-catalog/tables/{table_name}` | 返回单张 RDM 表全部字段明细、关联的 `代码目录` 合法值域预览与源表过滤条件 |
| `POST /api/mapping-catalog/tables/{table_name}/generate-etl` | 依据全表字段加工逻辑（`直取`/`默认`/`CASE WHEN`）与源表关联清单，自动生成完整生产级 ETL SQL 与缺失逻辑 TODO 清单 |
| `POST /api/mapping-catalog/tables/{table_name}/synth-validate` | 依据字段类型、主键/非空约束与 `代码目录.csv` 真实合法码值，在 DuckDB 沙箱建表并注入正常/边界/异常合成数据执行质量验证 |
