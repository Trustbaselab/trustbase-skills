# Verifiable Data Specification (VDS) v1.0

**可验证数据规范 · 让每一条数据都能被独立验证，而不只是被相信。**

一个三层结构，五级置信度，一套可复算的哈希，一个可判定的断言层。


**DOI：[10.5281/zenodo.24977505](https://doi.org/10.5281/zenodo.24977505)** ｜ **Zenodo 记录**：[https://zenodo.org/records/24977505](https://zenodo.org/records/24977505) ｜ **规范页面**：[trustbaselab.com/spec/verifiable-data/](https://trustbaselab.com/spec/verifiable-data/)

---

## 一、这个规范解决什么问题

AI 时代最大的信任问题只有一个：**这条数据是真的吗？**

行业里的常见做法是「加个 source 字段」。但：

- source 可以瞎填
- 一个 URL 不等于内容对得上
- 链接会失效，失效以后无法追溯当时写了什么
- 没有置信度分级，真假混在一起交给模型
- 改过一次的数据，没人知道改了什么
- **最要命的是：AI 说了一句话，没人能判定它对不对**

VDS 定义的是「一条可验证数据记录」的最小充分结构，以及**在这之上如何判定一条断言**。

**本规范不是理论推演。它已经在 36,932 条产业数据上跑了两年多，
有 92.5% 的证据覆盖率、9,717 条带快照哈希的记录、2,508 份实际冻结快照。**

---

## 二、三层分离（核心设计）

一条记录分成三层，各管一件事：

```
┌─────────────────────────────────────────┐
│  public      对外展示的内容             │
│              名称、数值、日期、地区      │
├─────────────────────────────────────────┤
│  sourced     来源与判断                 │
│              置信度、逐字引用、A1/A2 轨  │
├─────────────────────────────────────────┤
│  evidence    物证                       │
│              哈希、快照、可复算配方      │
└─────────────────────────────────────────┘
```

**为什么要分三层：**

`public` 是给用户看的，`sourced` 是给审核看的，`evidence` 是给质疑者看的。

当有人说「你这条数据是编的」，你只需要给他 `evidence` 层——
他不需要看你的数据内容，只用哈希就能验证「这个东西在那个时候确实存在且没被改过」。

---

## 三、五级置信度

放在 `sourced.confidence`。

| 等级 | 名称 | 含义 | 硬要求 |
|---|---|---|---|
| **A** | 一手权威 | 直接来自原始发布方 | `source_url` + `quote` + `evidence` 快照 |
| **B** | 二手可靠 | 权威媒体、行业协会 | `source_url` |
| **C** | 交叉推断 | 多来源推导，无单一原文 | 推理链可复现 |
| **D** | 行业口径 | 通用说法，无公开原始来源 | 标注为行业口径 |
| **E** | 未验证 | 待查 | **不得进入对外交付物** |

**规则：A 级必须同时有 URL、逐字引用、快照。只有 URL 没有 quote 的，最高到 B。**

### 3.1 降级触发条件

| 触发条件 | 降至 |
|---|:-:|
| A 级记录缺 `source_url` | B |
| `quote` 无法在原文中定位 | C |
| 快照缺失且无法重取 | B |
| 来源为厂商自述 | B |
| 来源为媒体报道转述 | C |
| 仅有一条非官方来源 | D |
| 来源链接失效且无备份 | E |

### 3.2 分级不得用于美化

**禁止**为了提升 A 级占比而放宽判定标准。
A 级占比下降是诚实性的代价，不是失败。

---

## 四、A1 / A2 双轨

放在 `sourced.a_track`。

同样是 A 级，来源强度也不同：

- **A1**：一手官方原文（监管机构官网、法规原文、标准正文）
- **A2**：经由权威二手转述的一手内容（律所解读、行业协会引用）

`a_track_rule` 记录判定规则，例如「ec.europa.eu 下政策/法规/新闻页面」。

**为什么要分：** 一条数据是「欧盟官网原文」还是「律所引用欧盟官网」，
在做合规判断时权重不同。不区分就把这两者混为一谈了。

---

## 五、evidence 层（物证）

这是整个规范最关键的部分。字段来自生产环境实战。

| 字段 | 作用 |
|---|---|
| `evidence_version` | 物证格式版本 |
| `r_level` | 物证等级（R1 / R2 …） |
| `release` | 发布范围（如 `FACTS_ONLY` = 只发事实，不发观点） |
| `source_urls` | 来源地址数组 |
| `source_sha256` | 来源内容的哈希 |
| `snapshot_sha256` | **冻结快照的哈希** |
| `snapshot_url` | 快照存放地址 |
| `snapshot_fetched_at` | 快照抓取时间 |
| `snapshot_bytes` | 快照字节数 |
| `record_hash` | 这条记录本身的哈希 |
| `content_hash` | 规范化 JSON 的哈希（v1.0 新增） |
| `hash_recipe` | **哈希怎么算的可复现说明** |

### hash_recipe 是精髓

示例：

```
record_hash = sha256(canonical_json({id, list, public, sourced, description}))
canonical_json = sort_keys=True / UTF-8 / separators=(',',':') / ensure_ascii=False
本字段不在输入内（可复算）
```

**任何人都能照着这段话，用五行代码复算出同一个哈希。**
这就是「可验证」和「声称可验证」的区别。

### 5.1 内容哈希使用 JCS（v1.0 新增）

`content_hash` 必须使用 **JCS（JSON Canonicalization Scheme，RFC 8785）** 计算。

理由：JSON 键序与空白不同会导致哈希不同，必须有一个确定性的序列化方式。
`hash_recipe` 里应同时写明使用的是 JCS 版本。

---

## 六、最小结构

```json
{
  "id": "rcb-pol-001",
  "domain": "carbon",
  "as_of": "2026-07-27",

  "public": {
    "region": "欧盟",
    "name": "碳边境调节机制（CBAM）",
    "doc_number": "Regulation (EU) 2023/956",
    "effective_date": "2026-01-01",
    "verified": true
  },

  "sourced": {
    "issuer": "European Commission / European Parliament",
    "confidence": "A",
    "source_url": "https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism_en",
    "source": "欧盟委员会官网",
    "quote": "The Carbon Border Adjustment Mechanism (CBAM) is the EU's tool to address carbon leakage...",
    "a_track": "A1",
    "a_track_rule": "ec.europa.eu 下政策/法规/新闻页面",
    "locator": "Section 1, paragraph 1",
    "assertion_kind": "observation"
  },

  "evidence": {
    "evidence_version": "1.0",
    "r_level": "R1",
    "release": "FACTS_ONLY",
    "source_urls": ["https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism_en"],
    "source_sha256": "sha256:87b882d1af107081064a4a6e20f75e0876a6d72bdc30ee4a5410616a56443ef2",
    "snapshot_sha256": "sha256:b5cf62426f9a8b314b7c27e8ecb627e2b6763800a56f1de56e15988bc6beee64",
    "snapshot_url": "https://cdn.trustbaselab.com/snapshots/b5cf6242.gz",
    "snapshot_fetched_at": "2026-12-05T20:11:24+08:00",
    "record_hash": "sha256:426fd4d826a92401e9047606f6697e44f98ee4259f0f88fb0700a14ce0e9fd7f",
    "content_hash": "sha256:7c9e3a1b2f4d5e6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a",
    "hash_recipe": "record_hash = sha256(canonical_json({id, list, public, sourced, description})); canonical_json = sort_keys=True / UTF-8 / separators=(',',':') / ensure_ascii=False; content_hash 使用 JCS (RFC 8785); 哈希字段本身不在输入内（可复算）"
  },

  "status": "active"
}
```

**v1.0 新增字段：** `sourced.locator`、`sourced.assertion_kind`、`evidence.content_hash`、顶层 `status`

---

## 七、三条硬规则

### 规则 1：quote 必须逐字

不能写「大意是」，不能翻译，不能删减中间部分。
如果原文是英文，quote 就是英文，翻译另放字段 `quote_translated`。

**为什么：** 逐字引用是可复算的。别人拿到 quote，在原文里 Ctrl+F 就能验证。
这是整个体系的地基。

**v1.0 补充：** quote 长度上限 280 字符。超过的应截取关键片段并用 `…` 标注省略。

### 规则 2：快照必须冻结并写明算法

`source_url` 指向的页面会变、会消失。
A 级记录必须存一份内容快照，并用 SHA-256 锁定，同时写明 `hash_recipe`。

**为什么：** 今天的「官方原文」，三个月后可能被删改。
快照让「当时确实是这么写的」成为可证明的事实。

### 规则 3：降级要留痕

`confidence` 从 A 降为 B，必须写 `downgraded_from`。
记录被排除，必须写 `excluded` 和 `excluded_reason`。

**为什么：** 一个数据集的信用不在于它从不出错，
而在于它出过错以后你能查到。留痕比不出错更值得信任。

---

## 八、断言类型（v1.0 新增）

### 8.1 为什么必须区分

「来源里写着 X」和「我们按公式算出来 X」，在可信度上是两件完全不同的事。
混在一个置信度字段里，会让人把计算结果当成官方事实引用。

**本规范要求用 `sourced.assertion_kind` 显式区分。**

### 8.2 四种类型

| 类型 | 含义 | 强制要求 | 置信度上限 |
|:-:|---|---|---|
| `observation` | 来源里直接写着 | `quote` + `locator` | 等于来源等级 |
| `compilation` | 多来源汇编 | 每条来源都要完整来源信息 | 等于最强来源 |
| `derivation` | 按公开公式计算 | `method_id` + `method_version` + 输入记录 ID + 可复算 | `min(输入)` 且 ≤ `B` |
| `model` | 模型推断 | 模型标识 + 输入 + 推断说明 | `C` |

### 8.3 derivation 的额外要求

```
method_id        方法标识
method_url       方法公开地址
method_version   方法版本
inputs[]         输入记录：{record_id, field, value, content_hash}
recompute_hint   复算说明（公式或步骤）
```

**置信度计算规则：**
- 确定性公式 + 方法公开 + 全部输入为 `A` → 可为 `A`
- 其余情况 ≤ `B`
- 含模型或启发式成分 → `C`

**第三方如何核验：** 按 `method_url` 找到公式，用 `inputs` 中的值与 `content_hash` 复算，比对结果。

### 8.4 禁止事项

- **禁止**把 `derivation` 标成 `observation`
- **禁止**把 `model` 输出的数字当作官方事实引用
- **禁止**省略 `inputs`（否则无法复算）

---

## 九、可追责断言五元组（v1.0 新增）

一条可追责断言必须能回答四个问题：
**谁、什么指标、多少、哪一期**，以及**凭什么**。

```
subject      主体（稳定 ID 或标准名称）
attribute    属性（受控词表内的指标名）
value        值 + 单位
period       期别（年度 / 季度 / 时点）
backing      背书（引用第二节的 sourced + evidence）
```

### 9.1 backing 必填内容

```
issuer          背书机构全称
doc_number      文号 / 标准号
source_url      原文地址
quote           逐字引文
locator         精确位置
snapshot_sha256 快照哈希
confidence      证据等级
valid_from      生效时点
valid_until     失效时点（无则 null）
status          当前状态
```

### 9.2 人可读断言句式

> 【主体】的【属性】为【值 + 单位】，期别【period】。
> 依据【issuer】文件【doc_number】，原文「【quote】」（【locator】）。
> 证据等级【confidence】，有效期【valid_from ～ valid_until】，状态【status】。
> 核验方式：【source_url】，快照哈希【snapshot_sha256】。

### 9.3 断言必须能被机械判定

断言中若包含「数值 + 单位 + 期别」，且三者都可结构化，
第三方应当能在**不调用任何模型**的情况下判定其真伪。

无法满足此条件的内容，应如实标注 `assertion_kind` 并说明限制。

---

## 十、机器可核验的引用（v1.0 新增）

### 10.1 引用端点

每条记录应提供可机器读取的引用端点：

```
GET /citations/{id}.json
→ {
    "id": "...",
    "content_hash": "sha256:...",
    "cite_as": "标准引用文本",
    "sources": [ ... ]
  }
```

### 10.2 第三方三步核验

任何第三方在**不接触建构方**的情况下，应能执行：

**第一步 · 快照核验**
```
抓取 snapshot_url → 计算 SHA-256 → 比对 snapshot_sha256
```

**第二步 · 引文核验**
```
在 locator 指向的位置 → 检索 quote 字符串是否逐字存在
```

**第三步 · 完整性核验**
```
对记录做 JCS 规范化 → 计算 SHA-256 → 比对 content_hash
```

三步全部通过，该引用可被认定为**已核验**。
任一步失败，该引用降级至 `E`。

### 10.3 核验结果的表达

核验结果必须能表达三种状态，不得二元化：

| 状态 | 含义 |
|---|---|
| `verified` | 三步全部通过 |
| `failed` | 某一步失败，附失败原因 |
| `unverifiable` | 无法执行核验（快照缺失、地址不可达等） |

**`unverifiable` 不得当作通过处理。**

---

## 十一、verify 原语（v1.0 新增）

### 11.1 定义

`verify` 与其他查询工具性质不同：其他工具返回**数据**，`verify` 返回**判定**。

```
verify(claim, domain?) -> {
  verdict: "supported" | "refuted" | "unknown",
  evidence: [{
    record_id, quote, locator, source_url,
    snapshot_sha256, as_of, confidence
  }],
  valid_until?, conflicts?, checked_at
}
```

### 11.2 判定语义

| verdict | 含义 | 触发条件 |
|---|---|---|
| `supported` | 有记录支持该断言 | 找到匹配记录且关键值与断言一致 |
| `refuted` | 有记录与断言冲突 | 找到匹配主体但关键值不一致 |
| `unknown` | 无法判定 | 无覆盖记录，或断言无法机械比对 |

**`unknown` 是一等公民。**
返回 `unknown` 不是失败，是诚实。禁止用推测填充。

### 11.3 与 IETF 验证协议的关系

VDS 的 `verify` 输出**应能映射**到 IETF `verification.*` 约束族的回执格式：

| VDS verdict | IETF `v_verdict` |
|---|---|
| `supported` | `supported` |
| `refuted` | `refuted` |
| `unknown` | `unknown` |

映射时应同时提供 `v_claim`（断言文本或哈希）与证据指针。

### 11.4 分页与完整性信号

所有查询类工具必须返回：

```
{ total, returned, next_cursor, has_more }
```

**理由**：静默截断会让使用者得出「只有这么多」的错误结论。
**「数据是完整的」本身必须是一个可被机器信任的信号。**

---

## 十二、版本管理（v1.0 新增）

### 12.1 三条轴

版本必须是三条独立的轴，而不是一条：

| 轴 | 范围 | 示例 |
|---|---|---|
| 数据集版本 | 整批数据的发布 | `v0.203` |
| Schema 版本 | 记录与接口契约 | `1.0` |
| 领域版本 | 单个领域独立演进 | `rcb-1.9` / `telecom-0.3` |

**理由**：多领域共用单一 schema 版本，会让成熟领域被薄领域的频繁改动绑架。

### 12.2 破坏性与非破坏性变更

**破坏性变更**（必须升主版本，双轨支持）：
- 删除或重命名必填字段
- 字段类型变更
- 单位变更
- ID 规则变更
- 枚举**含义**变更（尤其 `confidence` 的语义）
- 可选字段变为必填

**非破坏性变更**（可升次版本）：
- 新增可选字段
- 新增枚举值
- 新增类型
- 新增领域

### 12.3 兼容期

- 同时支持当前版与上一版，**双轨不少于 6 个月**
- 12 个月后退役
- 退役时点必须写入公开的变更日志

---

## 十三、术语对齐（v1.0 新增）

本规范的术语向下列国家与国际文件对齐，以便同一套数据可同时用于
内部治理、政策申报与国际引用。

| 本规范用语 | 国家 / 国际术语 | 出处 |
|---|---|---|
| 可验证数据 | 行业高质量数据集 | 《行业高质量数据集建设行动实施方案》（2026-06） |
| 可核验数据供给 | 可信数据空间 | 国数综资源〔2026〕53 号（2026-11-13，第二批试点） |
| 碳足迹因子记录 | 国家温室气体排放因子库 | 国新办发布会（2026-10-21） |
| 数据确权登记 | 数据产权登记 | 《数据产权登记工作指引（试行）》（2026-07） |
| 溯源与引用 | provenance / cite-as | W3C PROV-O、Croissant 1.1 |
| 断言 | claim | IETF `verification.*` 约束族 |

**要求**：对外发布的数据集描述中，应同时给出本规范用语与对应政策术语。

### 13.1 与既有标准的关系

VDS **兼容而非竞争**下列标准：
IETF `draft-krausz-verification-state`、W3C Verifiable Credentials、
IETF SCITT、IETF RATS（RFC 9334）、MLCommons Croissant 1.1、
W3C PROV-O、DCAT 3。

---

## 十四、校验器

配套 `validate.py`，输入数据文件，输出：

- 总记录数
- 置信度分布
- 证据覆盖率
- 违规清单（哪条 A 级缺 quote、哪条缺快照、哪条哈希格式不对）

```bash
python validate.py data.json
python validate.py data.json --strict    # D/E 级也算违规
python validate.py data.json --json      # 机器可读输出
```

退出码：`0` 通过 / `1` 有违规 / `2` 文件格式错误

---

## 十五、自我声明与第三方核验（v1.0 新增）

### 15.1 自我声明

任何机构采用 VDS，应公开一份**自我声明**，至少包含：

1. 采用的 VDS 版本
2. 数据集的领域与规模
3. 各置信度等级的记录数分布
4. `assertion_kind` 的分布
5. A 级记录中快照覆盖率
6. **已知不足与未达标项**（此项为强制）

### 15.2 第三方核验流程

```
① 取公开的 citations 端点
② 抽样（建议不少于 30 条，覆盖各置信度等级）
③ 对每条执行第十节三步核验
④ 记录 verified / failed / unverifiable 的数量
⑤ 出具核验报告
```

### 15.3 不达标怎么办

不达标不等于造假。处理方式：

1. 修正后重新核验
2. 或按实际水平下调声明的置信度等级
3. 或标注为「部分可核验」并说明范围

**唯一不可接受的做法是：继续宣称已达标的等级。**

---

## 十六、参考实现

Trustbase Lab 用这套规范跑了 **36,932 条**产业数据记录，公开可查：

- MCP 数据端点：`https://trustbaselab.com/mcp`
- 数据库概览：`https://trustbaselab.com/database`
- 规范页面：`https://trustbaselab.com/spec/verifiable-data/`

**当前指标（2026-12-08 实测）：**

| 指标 | 数值 |
|---|---|
| 记录总数 | 36,932 |
| evidence 层覆盖 | 约 99% |
| 逐字引文 quote | 30,430 条（82%） |
| 快照哈希 snapshot_sha256 | 9,717 条（26%） |
| 实际冻结快照文件 | 2,508 份（66 MB + 2.2 GB） |
| A1/A2 双轨标记 | 13,971 条 |
| **精确定位 locator** | **144 条（0.4%）** |
| **内容哈希 content_hash** | **211 条（0.6%）** |

**诚实说明：** 我们在 `locator` 和 `content_hash` 上远未达标，正在补齐。
完整的自查报告见 `SELF-AUDIT.md`。

---

## 十七、最小接入路径

手里有一个数据集，想接入 VDS，五步：

**第一步：拆三层**
把现有记录拆成 public（展示）/ sourced（来源）/ evidence（物证）。
拆不出来的，先放在 public，标 C 级。

**第二步：给 A 级补 quote 和快照**
打开原始来源，把那一句话逐字复制过来。补不出来的，降级到 B。

**第三步：标记断言类型**
每条记录标 `assertion_kind`。算出来的标 `derivation` 并补 `inputs`。

**第四步：跑 validate.py**
看违规清单，逐条修。

**第五步：公开自查报告**
如实写明达标与未达标项。

**不需要重构数据结构，不需要换数据库，不需要引入新依赖。**

---

## 十八、版本与变更

### v1.0 — 2026-12-08

本次升级在 v0.1 的三层结构之上，新增断言层与工具契约：

- **新增** 断言类型 `assertion_kind`（observation / compilation / derivation / model）
- **新增** 可追责断言五元组（主体 / 属性 / 值+单位 / 期别 / 背书）
- **新增** `sourced.locator` 精确定位字段
- **新增** `evidence.content_hash`（JCS 规范化）
- **新增** 机器可核验引用端点 `GET /citations/{id}.json`
- **新增** 第三方三步核验流程
- **新增** `verify` 原语与三态判定
- **新增** 三轴版本管理
- **新增** 术语对齐（国家文件与国际标准）
- **新增** 自我声明与第三方核验要求
- **变更** quote 长度上限 280 字符
- **变更** 降级触发条件表
- **保留** 三层结构、五级置信度、A1/A2 双轨、hash_recipe、validate.py

### v0.1 — 2026-12-05

初稿，基于 Trustbase Lab 生产数据模型归纳。
三层结构、五级置信度、A1/A2 双轨、evidence 与 hash_recipe、validate.py。

---

## 十九、许可

- 规范文本：**CC BY 4.0**（署名即可自由使用，包括商用实施）
- 校验器代码与 schema：**Apache-2.0**

**商标说明：** CC BY 4.0 只覆盖文本，不授予「VDS 认证」标志使用权。
按规范建构数据集是自由的；声称「VDS 认证」需另行授权。

---

*VDS v1.0 · Trustbase Lab · 2026-12-08*
