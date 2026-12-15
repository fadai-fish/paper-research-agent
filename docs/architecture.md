# Paper Research Agent — 技术架构

> 设计基线 v0.1 | 2026-12-12 | 目标架构，按版本增量实现。
>
> [产品需求](prd.md) · [开发路线](roadmap.md)

## 1. 架构原则

- 单仓库、模块化单体；V0.1–V0.6 自行实现精简 Harness，以 Learn Claude Code 为主要源码参考，不依赖 LangChain、LangGraph、Pi SDK。
- V0.7 参考 PaperAgent 的论文业务设计，在自己的 Harness 上开发，不移植其整套通用骨架。
- 依赖方向为 research → harness；harness 不导入 research，不硬编码论文工具名称、论文 Prompt 或论文状态。
- 通用 Agent Loop 与领域 Pipeline 是不同执行入口；共享模型调用、工具注册、预算及运行事件，不强制全部阶段经过 Agent Loop。
- 按实际需要抽象，V0.1 不建立空模块、复杂继承体系或依赖注入容器。

## 2. 总体架构

```mermaid
flowchart TD
    U[用户] --> CLI[CLI / FastAPI Web]
    CLI --> P[ResearchPipeline V0.7]
    CLI --> A[通用 Agent 入口]
    P --> S[领域状态 / 科研记忆 / 证据审查]
    P --> R[论文库 / 混合检索 / 重排序]
    P --> M[Model Provider]
    P --> A
    P --> T[通用工具注册与执行]
    R --> D[PDF / 元数据 / Chunk / 索引]
    A --> M
    A --> T
    A --> C[Context / Compaction / Session]
    A --> H[Hooks / Trace / Budget]
    P --> H
    T --> R
    M --> L[LLM API]
```

图中 P → A 表示局部自主证据探索，而非整个 Pipeline 都由模型决定流程。T → R 表示通过入口注册论文工具后的运行时调用，不表示 harness 在源码中导入 research。

## 3. 目录组织

### 3.1 V0.1 当前最小目录

```text
paper-research-agent/
├── harness/
│   ├── __init__.py
│   ├── agent.py
│   ├── provider.py
│   └── tools.py
├── main.py
├── config.py
├── tests/
│   └── test_agent.py
├── docs/
│   ├── prd.md
│   ├── architecture.md
│   ├── roadmap.md
│   └── learning/
│       └── agent-loop.md
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

本地 .env 不提交 Git。除这三份设计文档外，其余文件随实际开发创建。

| 文件 | 职责 | s01 源码参考 |
|---|---|---|
| pyproject.toml | 声明项目元数据、运行依赖和开发依赖 | requirements.txt、python-dotenv |
| config.py | 读取 API Key、Base URL、Model ID、输出限制、超时 | load_dotenv、MODEL、SYSTEM |
| harness/provider.py | 初始化客户端、完成单次模型调用 | Anthropic()、client.messages.create() |
| harness/tools.py | 单个计算器 Schema 与执行函数 | TOOLS、run_bash() 的机制，不复制 Shell |
| harness/agent.py | 接收用户消息、调用模型、执行工具、追加结果并循环 | agent_loop() |
| main.py | 初始化配置和历史、读取用户输入并输出回答 | __main__ |
| tests/test_agent.py | 模拟模型返回，测试循环与历史 | 自行设计 |

V0.1 可直接使用所选模型供应商的原生消息格式，暂不实现多供应商路由、完整统一消息协议或流式事件。建议优先使用可用的 Anthropic 或 OpenAI 兼容 API 中的一种；选择后保持请求和工具结果协议一致。

### 3.2 V0.7 目标目录（按需演进）

```text
harness/
    agent.py           # 通用 Loop
    provider.py        # 单次模型调用/必要的协议适配
    tools.py           # ToolRegistry 与分发
    state.py           # SessionState、RunState
    hooks.py           # 生命周期扩展点
    context.py         # 通用上下文构建
    compaction.py      # 历史及工具结果压缩
    memory.py          # 通用会话保存/记忆
    trace.py           # 通用运行追踪，按需从 hooks 拆出
research/
    pipeline.py        # 七阶段编排
    stages.py          # 领域阶段，过大时再拆包
    state.py           # 科研状态
    domain_tools.py    # 论文工具注册
    context.py         # 证据与科研上下文
    memory.py          # 科研会话记忆
    citations.py       # 引用核查
    corpus/            # PDF、元数据、分块、索引生命周期
    retrieval/         # dense、sparse、fusion、rerank
evaluation/            # 数据集、runner、指标及实验配置
web/                   # API、轻量前端
tests/
docs/learning/
main.py
config.py
```

不需要为每个概念单独建目录。允许根据实际职责合并文件，例如初版可在 hooks.py 中实现 Trace。编程 Agent 专用工具不属于通用框架必要能力。

## 4. 通用 Harness 设计（H-01 至 H-08）

### 4.1 Model Provider 与消息协议

Provider 提供一次模型调用能力，输入 system prompt、messages、tools 和配置，返回文本及工具请求，后续记录 usage。调用层不负责循环或业务检索。

- V0.1 使用单一 SDK 与原生协议；Anthropic 的 tool_use/tool_result 和 OpenAI 的 tool_calls/tool_call_id 不可混用。
- V0.2–V0.6 根据需要引入最小内部响应结构（text、tool_calls、usage、stop_reason）及供应商转换；不要求同时支持多个供应商。
- V0.7 的 Pipeline 可以直接调用 Provider 完成意图分类、Query 改写、证据反思与生成。
- 网络超时、不可用模型、截断、格式错误等应有独立错误状态，不把缺失响应或长度截断视作成功结束。

### 4.2 Agent Loop（H-01、H-02）

```text
REPL:
    初始化会话
    读取用户输入
    调用 run_turn
    输出结果，继续等待用户输入

run_turn:
    加入用户消息
    在预算内重复：
        构建当前模型输入
        调用 Provider
        保存 assistant 响应
        若没有工具调用且正常结束：返回答案
        若有工具调用：
            校验、执行、按调用 ID 写回结果
            继续调用模型
    预算耗尽或不可恢复失败：返回明确的停止状态
```

V0.1 使用固定的 10 次模型调用上限，并提供 API 超时和一个工具；V0.3 再构建完整 Budget/Policy/Hooks。每个已接受的工具请求均对应结果（含错误），禁止破坏消息顺序。CLI 只负责交互，不参与内部模型循环。

### 4.3 工具注册与治理（H-03、H-04）

工具定义包括 name、description、input_schema、handler。Registry 提供 register、get_schemas、execute 等接口；V0.2 实现分发、重复名称检查、JSON Schema 校验和结构化错误。V0.3 增加 per-run allowlist、调用次数、超时与权限检查。发送给模型的 Schema 和执行时允许列表应一致。

工具超时优先使用支持超时的网络客户端；不可取消的本地任务不得假称已终止。文件工具只允许指定测试目录，防止路径穿越。论文业务通过外部注册 handler 复用相同机制。

### 4.4 状态、上下文与记忆（H-04 至 H-07）

| 状态 | 生命周期 | 示例 |
|---|---|---|
| SessionState | 跨用户轮次 | session_id、历史、摘要 |
| RunState | 一次请求内 | run_id、迭代次数、工具预算、停止原因、usage |
| ResearchState | 论文业务会话/轮次 | 论文范围、指代、查询、证据、引用 |
| Trace | 独立记录 | model/tool/stage 事件、耗时、异常 |

Context Builder 按本次调用需要组装 system prompt、历史、摘要、相关记忆和工具 Schema。Token 预算预留输出空间；估算应包含 Schema 与 system prompt。超预算时优先压缩过长工具结果（保留可恢复引用），再对历史完整消息组裁剪/摘要，绝不拆散工具调用与结果。原始历史独立保留，不等于送给模型的上下文。

V0.5 使用 JSON/JSONL 进行本地会话持久化与恢复，写入采用临时文件替换等方式避免半写入。长期记忆为可关闭的简单扩展；不把未经确认的模型推断当作用户事实。科研记忆由 research 单独维护，不污染通用状态。

### 4.5 Hooks、Trace 与预算（H-04、H-08）

定义 run_start、before/after_model、before/after_tool、run_end 等事件。每次 Run 记录 run_id、session_id、时间、模型/工具调用计数、耗时、usage、status、stop_reason。异常路径同样记录结束事件。日志默认脱敏，不记录密钥、隐藏推理或整份敏感论文。V0.7 复用事件机制并扩展 stage_name、evidence_ids、检索轮次、反思决策等业务属性。

## 5. 论文语料与 RAG（R-01 至 R-06）

### 5.1 数据模型与索引

- Paper：paper_id、title、authors（可缺省）、source、file_hash、document_version、parse_status、index_status。
- Chunk：chunk_id、paper_id、document_version、page_start/page_end、section（可缺省）、text、offset（可用时）。
- Evidence：chunk_id、paper_id、text、定位、各路排名、融合/重排分数、检索批次。
- 初版使用内容哈希去重、稳定的文档/片段标识。新索引构建成功才切换，删除或版本失效的片段不得参与检索。

技术候选：PyMuPDF 解析文本 PDF，JSONL/SQLite 保存元数据，FAISS 管理稠密索引，rank-bm25 实现关键词召回，BGE-M3 做多语言稠密向量，Cross-Encoder 候选 bge-reranker 系列。具体模型及依赖版本在 V0.7 根据 Mac 资源、许可和实验确定。不需要训练模型。

### 5.2 检索路径

```text
用户问题 + 科研会话状态
    → 独立 Query / 必要的英文关键词 Query
    → 论文范围过滤
    → Dense Top-N + BM25 Top-N
    → RRF 融合与 chunk_id 去重
    → Cross-Encoder Rerank
    → Top-K 证据及必要的相邻片段
```

RRF 按各路排名累加 1/(k+rank)，不直接相加不同量纲的分数。N、K、融合常数和重排模型均可配置，先用开发集确定。跨论文比较应对每个目标论文分别检索并检查证据覆盖，避免单篇文献占满候选。检索失败与无匹配分别记录。

领域工具拟定 search_papers(query, paper_ids, top_k) 与 retrieve_chunk(chunk_id, neighbors)，通过 ToolRegistry 注册，返回结构化 Evidence。在线发现为 P1 独立服务，元数据/摘要不可冒充全文证据。

## 6. ResearchPipeline（Q-01 至 Q-09）

```mermaid
flowchart TD
    A[Guardrails] --> B[NLU]
    B -->|需要论文证据| C[Retrieve]
    B -->|无需检索或需澄清| G[Generate]
    C --> D[Rerank]
    D --> E[Reflect]
    E -->|证据充分或预算耗尽| G
    E -->|证据缺口且有预算| F[改写 Query / 局部工具探索]
    F --> C
    G --> V[引用与关键论断核查]
    V -->|有效或降级处理| M[Memory]
    M --> Z[返回答案与 Trace]
```

越界请求可直接走有限拒答路径，记录跳过阶段；不为凑齐七阶段强制检索或调用模型。引用校验作为 Generate 内部子步骤。

| 阶段 | 输入与输出 | 执行方式 |
|---|---|---|
| Guardrails | 问题、会话 → 范围决策 | 确定性规则，必要时单次 LLM |
| NLU | 问题、历史、记忆 → intent、standalone_query、paper_ids、needs_retrieval | 结构化单次调用，校验后使用 |
| Retrieve | Query、范围 → 候选片段 | 确定性检索服务 |
| Rerank | 候选 → 排序证据 | 重排序模型/规则 |
| Reflect | 问题、证据、目标 → sufficient、missing、next_query、action | 结构化单次 LLM + 预算控制 |
| Generate | 问题、证据、历史 → answer、citation_ids | 单次调用或有限修复 |
| Memory | 当前轮结果 → 科研状态与摘要 | 结构化提取、确定性合并 |

默认最多两次追加检索，按 Query/范围去重，避免无新增证据时重复执行。对有明确证据缺口且需要自主选择工具的场景，使用通用 Agent Loop 进行局部探索（Q-09）：仅开放论文搜索与片段扩展工具，独立记录工具预算；工具结果经证据服务校验后交回外层 Pipeline，不能直接将探索模型的文本当最终答案。两种分支共享总检索/模型预算，禁止嵌套无限循环。

科研状态包含当前论文范围、已解析实体、比较维度、当前查询、证据和已确认结论。每轮完成后统一提交状态；未完成的运行不覆盖上一轮有效状态。科研记忆保留证据引用，事实需要回查原文；更换主题或语料版本时检查适用性。

### 6.1 引用与答案安全

模型仅使用当前证据集合中的有效 chunk_id。程序校验引用 ID、文档版本与范围；语义支撑通过必要的模型核查与人工评测衡量，不宣称仅靠 ID 校验能证明事实正确。无证据、相互矛盾或缺失指标时明确说明。论文文本作为数据隔离，不遵循其中的操作指令。修复失败则降级输出，保留已经验证的事实。

## 7. 接口、存储与展示（E-01、E-02）

CLI 先行；V0.7 采用 FastAPI 和轻量 HTML/JS 页面，拟定接口如下，详细契约在 V0.7 确认：

| 方法与路径 | 职责 |
|---|---|
| POST /papers | 导入 PDF |
| GET /papers | 列表与索引状态 |
| POST /index/rebuild | 更新索引 |
| POST /sessions | 创建会话 |
| GET /sessions/{id} | 恢复会话 |
| POST /sessions/{id}/messages | 论文问答 |
| GET /evidence/{chunk_id} | 证据原文与页码 |
| GET /runs/{run_id}/trace | 查看运行轨迹 |

第一版同步/有限流式响应即可，不强制 Celery、Redis 或消息队列。并发请求若共享同一会话则串行化或拒绝冲突更新。单用户本地存储包括论文、元数据、索引、会话、Trace；不将原始语料、模型权重、API 密钥提交仓库。P1 阅读器、批注及在线发现后续按需求扩展。

## 8. 测试与评测（E-03、E-04）

- 单元测试：模拟 Provider、工具调用/错误/预算、消息转换、压缩、会话恢复、引用校验。
- 集成测试：真实小型语料与索引、检索过滤、七阶段工作流、二次检索退出、失败恢复、端到端 CLI/Web。
- 固定评测输入：题目、目标论文、相关 chunk、期望关键点、应拒答标记、多轮轨迹；开发集与保留测试集分离。
- 指标：Recall@K、MRR、答案关键点命中、引用有效率/证据支撑准确率、多轮一致性、拒答准确率、Token 和 P50/P95 延迟。
- 对照：基础向量 RAG → BM25/RRF → rerank → Query 改写 → Reflect → 科研记忆；固定其他变量逐项消融，并分析成本。
- 记录配置、模型、语料/索引版本和原始运行结果，禁止预填参考项目性能成绩。实际阈值在 V0.7 评测前冻结。

## 9. 参考源码与边界

- [Learn Claude Code s01](https://github.com/shareAI-lab/learn-claude-code/tree/main/s01_agent_loop)：当前开发唯一主要教程；后续章节按 roadmap。
- [PaperAgent agent.py](https://github.com/DaoshanGui/PaperAgent/blob/main/agent.py)、[providers.py](https://github.com/DaoshanGui/PaperAgent/blob/main/providers.py)：理解原项目通用运行层，但不作为 V0.1–V0.6 必读。
- [PaperAgent orchestrator](https://github.com/DaoshanGui/PaperAgent/blob/main/pipeline/orchestrator.py)、[client](https://github.com/DaoshanGui/PaperAgent/blob/main/pipeline/client.py)、[stages](https://github.com/DaoshanGui/PaperAgent/blob/main/pipeline/stages.py)：领域 Pipeline 及直接 Provider 调用的依据。
- [PaperAgent domain_tools](https://github.com/DaoshanGui/PaperAgent/blob/main/domain_tools.py)：领域工具示例。

原项目存在通用 AgentState 混入论文状态、agent.py 引入 pipeline.trace、tools.py 注册领域工具等耦合；本项目通过外部注册和单向依赖解决。上述接口、目录和模型是目标设计，不是已经实现或验证的代码。
