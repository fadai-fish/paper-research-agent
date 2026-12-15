# Paper Research Agent — 开发路线

> 设计基线 v0.1 | 2026-12-12 | 当前从 V0.1 开始，所有版本均为待开发计划。
>
> [产品需求](prd.md) · [技术架构](architecture.md)

## 1. 开发主线

本项目始终维护同一仓库。V0.1–V0.6 学习 Learn Claude Code 并独立手写通用 Harness；V0.7 参考 PaperAgent 实现科研论文业务。前六版不要求阅读 PaperAgent 源码，不提前创建论文业务模块；不按教程章节建立 17 套项目。

| 版本 | 核心交付 | 主要参考 | 需求 | 建议学习日 |
|---|---|---|---|---|
| V0.1 | 最小 Agent Loop | s01 | H-01、H-02 | 2 |
| V0.2 | 通用工具系统 | s02 | H-03 | 2 |
| V0.3 | 状态、执行控制与 Hooks | s03、s04 | H-04 | 2 |
| V0.4 | 上下文工程与压缩 | s08 | H-05 | 3 |
| V0.5 | Session 与 Memory | s09 | H-06、H-07 | 3 |
| V0.6 | 集成、可观测性与测试 | s15 | H-08 | 2 |
| V0.7 | 论文领域化开发与评测 | PaperAgent | R、Q、E 系列 | V0.6 后细化 |

前六版合计 14 个学习日，按每天约 3–4 小时粗略估计；其他进阶章节可另安排约 3 天阅读，不计入强制开发。与 Java 游戏推荐项目协调安排，实际进度以掌握程度和验收结果为准。

## 2. V0.1 最小 Agent Loop

参考：[s01/code.py](https://github.com/shareAI-lab/learn-claude-code/blob/main/s01_agent_loop/code.py)。

当前仅需阅读 s01 的文档和代码，不必同时阅读 PaperAgent。将原教学文件按职责拆成五个核心 Python 文件。

| 顺序 | 任务 | 文件 | 验收 |
|---|---|---|---|
| 1 | 初始化 Python 环境、依赖、Git 忽略规则，读取模型配置 | pyproject.toml、config.py、.env.example、.gitignore | 缺少必要配置时给出明确提示；密钥不入库 |
| 2 | 实现单次普通模型调用 | harness/provider.py | 能取得文本回答；API 错误可识别 |
| 3 | 定义并实现一个加法计算器工具 | harness/tools.py | Schema 与实际参数对应，独立调用结果正确 |
| 4 | 在模型调用中接入 Function Calling | harness/provider.py | 可识别工具名称、参数及调用 ID |
| 5 | 将模型调用、工具执行和消息反馈连接成循环 | harness/agent.py | 普通问答、连续工具调用、错误反馈、正常结束及最多 10 次模型调用的循环上限 |
| 6 | 实现外层 CLI 多轮交互 | main.py | 历史保留、退出命令、能区分 REPL 与 Agent Loop |
| 7 | 单元测试、一次真实 API 冒烟测试与复盘 | tests/test_agent.py、docs/learning/agent-loop.md | 模拟模型测试可离线运行；记录真实测试结果 |

初始化 harness/__init__.py 即可，不提前实现 AgentState、Registry、Hooks、Compaction 或 Memory。使用单一模型供应商的原生消息协议；不要求流式、统一中立消息格式或多供应商支持。不直接复制教程的 Bash 执行功能。

阶段验收：能够独立画出用户输入 → 模型 → 工具 → 工具结果 → 模型 → 最终回答的链路，解释消息协议及两个循环的区别。

## 3. V0.2 通用工具系统

参考：[s02](https://github.com/shareAI-lab/learn-claude-code/tree/main/s02_tool_use)。

- [ ] 理解 Schema、Handler、Dispatcher 的职责。
- [ ] 在 harness/tools.py 实现 ToolRegistry、注册、Schema 获取、按名称分发、重复名称检查。
- [ ] 实现参数校验、未知工具和异常结果封装。
- [ ] 改造 agent.py 通过 Registry 执行工具，移除单工具硬编码。
- [ ] 增加简单文本搜索等测试工具；文件工具限定测试目录。
- [ ] 测试多个工具选择、连续调用、未知工具及错误参数。

验收：注册新工具不需要修改 Agent Loop；模型请求与工具结果正确关联。记录 docs/learning/tool-system.md。

## 4. V0.3 运行状态、执行控制与 Hooks

参考：[s03](https://github.com/shareAI-lab/learn-claude-code/tree/main/s03_permission)、[s04](https://github.com/shareAI-lab/learn-claude-code/tree/main/s04_hooks)。

- [ ] 新增 harness/state.py，区分跨轮 SessionState 与单次 RunState。
- [ ] 管理 run_id、session_id、消息、迭代次数、工具次数、usage 和停止原因。
- [ ] 在原有基础上实现可配置模型/工具预算、执行超时、工具 allowlist 和权限校验。
- [ ] 新增 harness/hooks.py，定义 run_start/end、before/after_model、before/after_tool。
- [ ] 接入基础结构化日志；记录正常与异常结束。
- [ ] 测试权限拒绝、预算耗尽、超时、模型失败、Hook 触发顺序。

验收：不能无限循环；未授权工具不可执行；失败状态可识别。记录 runtime-state.md、permission-and-hooks.md。

## 5. V0.4 Context Engineering 与上下文压缩

参考：[s08](https://github.com/shareAI-lab/learn-claude-code/tree/main/s08_context_compact)。

- [ ] 新增 harness/context.py：从配置、历史、摘要、工具定义构建每次模型输入。
- [ ] 新增 harness/compaction.py：Token 估算、输出空间预留、预算触发。
- [ ] 实现长工具结果裁剪/外置引用，原始结果可恢复。
- [ ] 实现历史消息组裁剪与 LLM 摘要，保证工具请求和结果完整配对。
- [ ] 接入统一 Agent Loop；原始历史与压缩上下文分离。
- [ ] 使用小预算强制触发压缩，比较压缩前后 Token 与关键信息保留。

验收：长会话可继续运行，压缩不破坏消息协议，压缩失败有明确处理。记录 context-engineering.md、compaction.md。

## 6. V0.5 Session 与 Memory

参考：[s09](https://github.com/shareAI-lab/learn-claude-code/tree/main/s09_memory)。

- [ ] 新增 harness/memory.py，使用 JSON/JSONL 保存原始消息与会话摘要。
- [ ] 实现会话加载、恢复、损坏文件处理及安全写入。
- [ ] CLI 支持选择、恢复或新建会话。
- [ ] P1：简单长期记忆提取、去重、选择、更新与注入，提供关闭选项。
- [ ] 将相关记忆接入 Context Builder，避免无限积累与未经确认的推断。
- [ ] 测试重启恢复、会话隔离、摘要恢复和记忆开关。

验收：关闭程序后可恢复指定会话并继续交流，能够解释 Session、Context、Compaction、Memory 的差异。长期记忆不要求复杂向量检索。记录 memory.md。

## 7. V0.6 Harness 集成、可观测性与测试

参考：[s15](https://github.com/shareAI-lab/learn-claude-code/tree/main/s15_integrated_harness)。

- [ ] 按 Many Mechanisms, One Loop 整合已有模块，不重写第二套 Loop。
- [ ] 检查 Provider、Registry、Context、Memory、State 的依赖与职责。
- [ ] 基于 Hooks 完善结构化 Trace，必要时新增 harness/trace.py。
- [ ] 记录模型/工具耗时、Token、状态和停止原因；脱敏日志。
- [ ] 完善单元与集成测试，覆盖错误、预算、压缩、恢复等组合场景。
- [ ] 在不导入任何论文业务模块的条件下运行基础 Agent。
- [ ] 更新 README、architecture.md 与学习笔记；标记实际实现范围。

验收：Harness 独立可运行，替换工具不修改核心循环，可通过 Trace 还原一次运行。完成后不再无目的扩展通用框架。

## 8. V0.7 PaperAgent 领域化开发

参考：[PaperAgent](https://github.com/DaoshanGui/PaperAgent)。以下为按依赖顺序安排的业务子阶段，不是另外七个主版本。V0.6 完成后确定具体工期及模型选型。

### V0.7-A：领域设计与基线确认

- 阅读 README、pipeline/orchestrator.py、pipeline/stages.py、pipeline/client.py、domain_tools.py、retrieval/、corpus/ 与 eval/。
- 区分原项目通用 Agent Loop 和 ResearchPipeline；理解直接 Provider 调用与局部工具循环。
- 根据 prd.md 确认 P0/P1 边界、语料选择、评测问题及数据许可。
- 新建 research/，制定 Paper、Chunk、Evidence、ResearchState 的最小契约。
- 验收：形成源码差异与复用映射；harness 不依赖 research。

### V0.7-B：论文库、解析与基础 RAG（R-01、R-02、R-03、Q-03、Q-06 基线）

- 导入文本 PDF、提取元数据与页码、分块、内容哈希去重。
- 实现本地持久化、索引版本、更新及删除处理。
- 构建稠密索引、论文范围过滤、Top-K 召回。
- 实现最小单轮证据问答与有效引用 ID 校验。
- 建立小规模人工标注评测集和基础向量 RAG 对照。
- 验收：可导入、检索、问答并定位证据；旧索引不返回失效片段；保留基线结果。

### V0.7-C：混合检索与领域工具（R-04、R-05）

- 实现 BM25、稠密/稀疏双路召回、RRF、Cross-Encoder 重排。
- 支持单路/混合/重排配置切换；去重及相邻片段扩展。
- 封装 search_papers、retrieve_chunk，在入口注册到通用 Registry。
- 测试多论文范围、证据定位、工具参数及检索异常。
- 验收：在相同语料和评测题下对比 Recall@K、MRR、延迟，保存实际结果。

### V0.7-D：论文工作流与证据闭环（Q-01 至 Q-06、Q-08、Q-09）

- 实现 Guardrails、NLU、Retrieve、Rerank、Reflect、Generate、Memory 的编排接口，Memory 先保留最小状态更新。
- 实现意图识别、结构化输出校验、指代消解、Query 改写、跨论文比较。
- Reflect 判断证据覆盖和缺口，执行有限追加检索，默认最多两次。
- 在需要模型自主选工具的证据缺口场景接入通用 Agent Loop；设置论文工具 allowlist，与外层共享总预算。
- 生成带引用的答案，校验 ID、文档版本、论文范围和关键论断支撑；不足时降级或拒答。
- 验收：单篇、比较、追问、无证据、越界、预算耗尽等场景通过；每个阶段按需执行而非固定强制调用。

### V0.7-E：科研会话记忆与 Trace（Q-07、E-02）

- 独立 research/state.py、context.py、memory.py（按实际需要拆分）。
- 管理论文主题、讨论对象、已确认结论与来源，支持话题切换和历史筛选。
- 复用 Harness 会话存储和 Token 预算，记录 Turn/Stage Trace。
- 在相同多轮轨迹上测试无记忆、完整历史、选择/压缩记忆的效果与开销。
- 验收：追问可正确恢复对象，不错误携带旧论文；Trace 可解释检索和反思过程。

### V0.7-F：系统评测与优化（E-03、E-04）

- 冻结开发集与保留测试集、语料版本、模型配置和评测标准。
- 建立组件级与端到端 runner，记录原始输出及指标。
- 对比基础 RAG、混合召回、重排、Query 改写、Reflect、记忆等逐项消融。
- 统计检索、答案、引用、多轮一致性、拒答、Token、P50/P95 延迟。
- 归因 Badcase（解析、检索、重排、指代、反思、生成、引用），开发集优化后再验证保留集。
- 验收：结果可复现，有真实基线及改进结果，不预设效果提升。

### V0.7-G：交互展示与项目交付（E-01）

- 基于 FastAPI 实现轻量 Web 入口，保留 CLI。
- 论文导入、索引状态、范围选择、问答、引用片段、会话与 Trace 展示。
- 完善部署文档、架构图、演示流程及测试记录。
- P1 按需实现 arXiv 发现（R-06）、PDF 阅读器/批注（Q-10）、用户研究偏好（Q-11）。
- 验收：从导入论文到多轮问答及引用核查的完整演示可运行；总结实际成果及已知限制。

## 9. 学习与交付规则

每版采用同一流程：阅读教程文档 → 阅读对应源码 → 解释新增机制 → 设计最小接口 → 独立手写 → 对照源码 → 测试 → 复盘 → 更新文档 → Git Commit。

- AI 优先讲解、给出提示和审查代码，不直接代写核心实现；如需生成代码由开发者明确决定。
- 每阶段都维护可运行版本及真实验收结果，不能仅以文件存在判断完成。
- 不预建无业务需求的空模块；架构变更同步更新三份设计文档。
- 学习笔记按模块组织：agent-loop.md、model-provider.md、tool-system.md、runtime-state.md、permission-and-hooks.md、context-engineering.md、compaction.md、memory.md、harness-integration.md；每份记录原理、源码位置、自己的实现、差异、测试与问题。
- 参考仓库优先直接读取远程源码，不擅自克隆到本地。
- Muse 根据实际可支配时间细化每日源码阅读、手写、测试和复盘；先规划 V0.1–V0.6，再细化 V0.7。

## 10. 暂缓范围

Learn Claude Code 的 TodoWrite、Subagent、Skill Loading、Task System、Background Tasks、Cron、Agent Teams、MCP Plugin、完整 Workflow Runtime、Goal Loop 等可阅读理解，但不是首版 Harness 必做机制。Pi SDK 与 LangGraph 在当前项目完成后另行学习，不改变本项目自研 Harness 路线。

## 11. 参考仓库

- [Learn Claude Code](https://github.com/shareAI-lab/learn-claude-code)：通用机制学习。
- [PaperAgent](https://github.com/DaoshanGui/PaperAgent)：论文业务参考。
- [PaperAgent 评测文档](https://github.com/DaoshanGui/PaperAgent/blob/main/docs/evaluation.md)：评测设计参考，不复用成绩作为本项目结果。
