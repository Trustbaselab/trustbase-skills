# Verifiable Data Specification (VDS) v0.1

**让每一条数据都能被独立验证，而不只是被相信。**

一个三层结构，五级置信度，一套可复算的哈希。

---

## 一、这个规范解决什么问题

AI 时代最大的信任问题只有一个：**这条数据是真的吗？**

行业里的常见做法是「加个 source 字段」。但：

- source 可以瞎填
- 一个 URL 不等于内容对得上
- 链接会失效，失效以后无法追溯当时写了什么
- 没有置信度分级，真假混在一起交给模型
- 改过一次的数据，没人知道改了什么

VDS 定义的是「一条可验证数据记录」的最小充分结构。

**本规范不是理论推演。它已经在 36,352 条产业数据上跑了两年，
有 92.5% 的证据覆盖率和 8,330 份冻结快照。**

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
    "a_track_rule": "ec.europa.eu 下政策/法规/新闻页面"
  },

  "evidence": {
    "evidence_version": "1.0",
    "r_level": "R1",
    "release": "FACTS_ONLY",
    "source_urls": ["https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism_en"],
    "source_sha256": "sha256:87b882d1af107081064a4a6e20f75e0876a6d72bdc30ee4a5410616a56443ef2",
    "record_hash": "sha256:426fd4d826a92401e9047606f6697e44f98ee4259f0f88fb0700a14ce0e9fd7f",
    "hash_recipe": "record_hash = sha256(canonical_json({id, list, public, sourced, description})); canonical_json = sort_keys=True / UTF-8 / separators=(',',':') / ensure_ascii=False; 本字段不在输入内（可复算）"
  }
}
```

---

## 七、三条硬规则

### 规则 1：quote 必须逐字

不能写「大意是」，不能翻译，不能删减中间部分。
如果原文是英文，quote 就是英文，翻译另放字段。

**为什么：** 逐字引用是可复算的。别人拿到 quote，在原文里 Ctrl+F 就能验证。
这是整个体系的地基。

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

## 八、校验器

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

## 九、参考实现

Trustbase Lab 用这套规范跑了 **36,352 条**产业数据记录，公开可查：

- MCP 数据端点：`https://trustbaselab.com/mcp`
- 数据库概览：`https://trustbaselab.com/database`
- 当前指标：证据覆盖 92.5%，A 级占比 78%，冻结快照 8,330 份

---

## 十、最小接入路径

手里有一个数据集，想接入 VDS，三步：

**第一步：拆三层**
把现有记录拆成 public（展示）/ sourced（来源）/ evidence（物证）。
拆不出来的，先放在 public，标 C 级。

**第二步：给 A 级补 quote 和快照**
打开原始来源，把那一句话逐字复制过来。补不出来的，降级到 B。

**第三步：跑 validate.py**
看违规清单，逐条修。

**不需要重构数据结构，不需要换数据库，不需要引入新依赖。**

---

## 十一、版本

- v0.1 — 2026-12-05 初稿，基于 Trustbase Lab 生产数据模型归纳
- 字段定义完整版见 `schema.json`

---

*Apache-2.0 · Trustbase Lab*
