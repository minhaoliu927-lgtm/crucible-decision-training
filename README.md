# Crucible Decision Training

**Crucible（坩埚）** 决策训练技能的 Codex 入口 —— 连接本地 Crucible Server，为 AI 助手提供交易复盘、盘前决策约束、原则声明、快速记录和回嘴挑战的路由能力。

> 技能定位：薄客户端。不持有历史、不运行模型、不给出投资建议。所有状态、检索、沉淀和回嘴逻辑由本地 Crucible 产品负责。

## 架构概览

```
Codex (AI 助手)
  └─ SKILL.md                              ← 技能入口，路由用户意图
       ├─ scripts/crucible_client.py        ← Python stdlib HTTP 客户端
       ├─ references/api-contract.md        ← Crucible Server API 契约
       ├─ references/workflows.md           ← 对话模板与工作流
       └─ agents/openai.yaml               ← 多平台接口声明
                    │
                    ▼
            Crucible Server (http://127.0.0.1:3001)
```

## 核心规则：连接优先

**一切操作从连接检查开始。** 技能每次处理请求时，首先探测本地 Crucible Server 是否可达。

- **已连接**：通过本地 API 发送请求，策略卡、原则、回嘴均来自 Crucible 真实产品输出。
- **未连接**：仅整理事实、列出缺失字段、生成草稿，不检索历史、不引用原则、不声称保存。

## 路由表

| 用户意图 | 连接态 | 未连接 |
|---|---|---|
| **复盘**（"帮我复盘这笔"） | `send` → The Loop，呈现策略卡 + 回嘴 | 整理事实 + 缺失字段 + 草稿 |
| **盘前决策**（"能不能做/仓位"） | `send` → The Loop，条件仓位上限 | 策略卡草稿 + 缺失风险字段 |
| **声明原则**（"记住这条规则"） | `declare-principle` | `/rule <原文>` 草稿 |
| **放弃交易**（"我忍住了"） | `quick-pass` | `/pass <标的 + 原因>` 草稿 |
| **快速记录**（"记一笔"） | `quick-record` | `/quick <事实>` 草稿 |

## 目录结构

```
crucible-decision-training/
├── SKILL.md                          # 技能定义（Codex 加载入口）
├── README.md                         # 本文件
├── scripts/
│   └── crucible_client.py            # HTTP 客户端（Python stdlib，无依赖）
├── references/
│   ├── api-contract.md               # API 契约（端点、请求/响应格式）
│   └── workflows.md                  # 对话工作流模板
└── agents/
    └── openai.yaml                   # 多平台接口声明
```

## 使用方式

### 连接检查

```bash
python scripts/crucible_client.py check
```

### 发送复盘/盘前决策

```bash
python scripts/crucible_client.py send --text "复盘这笔 NVDA 交易：..."
python scripts/crucible_client.py send --text "TSLA 能不能做多，仓位怎么定？..."
```

### 声明原则

```bash
python scripts/crucible_client.py declare-principle --statement "单一标的最大亏损不超过账户 1%"
```

### 快速记录

```bash
python scripts/crucible_client.py quick-pass --statement "NVDA 忍住没追"
python scripts/crucible_client.py quick-record --statement "NVDA 盘中观察"
```

全部命令支持 `--base-url` 指定非默认服务器地址。

## 金融边界

- **不** 给出买卖建议，不声称可以下单，不生成可执行订单。
- 仓位计算只给出"条件上限"，标注"待用户确认"。
- 缺价格/止损/最大可亏时，追问而非猜测。
- 不主动获取实时行情；即使获取也标注为外部、时敏数据。

## 公开技能卫生

本仓库不含：
- 本地数据库文件
- API 密钥
- 私有交易数据
- 用户专属原则
- 模型配置细节

所有私有状态由本地 Crucible 应用自行管理。本技能可安全公开分发。

## 相关仓库

- [Crucible 主仓库](https://github.com/minhaoliu927-lgtm/Crucible) —— 坩埚决策训练系统

## License

MIT
