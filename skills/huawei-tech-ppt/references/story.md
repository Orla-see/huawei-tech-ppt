# 从技术提纲到页面

新建融合汇报用此接口。已有 panes / panels 的报告保留原接口。下面是一页尚未排版的提纲示例。规划时先写 question 和 claim，再列出各证据，最后标 kind。没有可靠结论时把 claim 写成已有证据能支持的范围。

```json
{"deck":{"title":"部署评审","density":"dense","slides":[
  {"question":"并发提高后，吞吐变化能归因到哪一段？",
   "claim":"应先拆分等待与有效计算，再决定优化顺序",
   "evidence":[
     {"kind":"trace","title":"同一窗口内的计算和传输","source":"本地时间线"},
     {"kind":"measurement","title":"同负载的分阶段占比","source":"配对运行记录"}
   ]}
]}}
```

- `python scripts/ppt.py outline request.json` 无需图片、栏或正文。输出每页分类、选版原因、证据分组和候选图。默认省略 palette，首项证据决定[配色](render.md#按主证据配色)，查看 palette 和 palette_reason 后再绘制图表。作者复查来源、因果和重复度。缺具体证据时不可把这个示例当成实测。
- `python scripts/ppt.py plan request.json` 结合原版路由和内容规划。输出的 story 与原版用途信息并存。
- 在 evidence 中补充 blocks，格式见 [渲染指南](render.md)。也可填简短 summary。默认把 claim 用作页面标题，可用 title 精简标题，判断及边界另放 conclusion 或 lead。若填 title，确保 claim 仍出现在页面正文或结论。source 仅写可见出处，避免私人路径。
- `python scripts/ppt.py render request.json build` 生成 HTML、plan.json、deck-model.json、SVG 与 draw.io。前两步可只用提纲，渲染必须补全内容。改动主张或证据后重跑规划。保留 request.json 来重新规划，deck-model.json 用于重放排版。
- [完整示例](../assets/planning-example.json) 用独立构造数据演示三类页面，不含论文实测值。运行 `python scripts/ppt.py render assets/planning-example.json ../example-out`。技术分类由模型基于语义赋给证据，脚本不从任意文章自动抽取结论。

## 区块关系与排列

先确定问题、判断、证据类型和阅读顺序。新提纲默认省略 layout、relation、split 和 top。脚本按每个区块第一项证据的 kind 逐页选版，outline 和 plan.story 返回 layout、reason、indices 与 geometry。geometry 只记录对样式默认值的调整，split 是左栏宽度百分比，top 是上排高度百分比。明确的 layout 优先于 relation，指定的比例优先于自动比例。已有 panes、原版模板和已保存的 deck-model.json 按各自接口重放。

### 混排示例

下表各行描述一类问题。可按材料增删、合并、重排。避免把五种问题当成固定页数或依次出现的章节。

| 本页回答什么 | 主证据和辅助证据举例 | 编排和读法 |
|---|---|---|
| 优化发生在哪里、分母多大 | architecture、measurement、contrast、trace | 独立专题。左上原图定位，右上拆解时间，左下对齐改动和验收指标，右下看细分耗时。右侧数值表略宽。 |
| 波动主要来自哪里 | response、distribution、quantile、quantile | 科研图组。上方趋势图与就近短判断，下方用原始点、分位数表和累计分布区分典型值与长尾。 |
| 机制、另一实现的测量和故障案例各说明什么 | optimization、measurement、risk | 独立专题。左侧用整列画同对象的前后变化，右上量化实测，右下画反例。各区写明适用实现，避免将另一实现的降幅归给主图。 |
| 一个改动省了什么、还要付出什么 | optimization、contrast、measurement、boundary | 关联分析。上排主图与同口径表，公式紧跟表格。下排展示仍需执行的工作和正确性约束。 |
| 何时命中、未命中如何处理 | optimization、boundary、response、mapping | 关联分析。上排对齐原路径与新路径，旁边列启用条件。下排宽曲线解释命中概率或敏感性，再对照回退负载。 |

单组证据用 wide，双组保留已有的机制、对照、评测或简报双栏。成对标记 baseline 和 change 时保留专用对照。其余三至四组优先匹配科研图组、独立专题或关联分析。同一 slot 的附加证据留在主证据旁。四块分区的下排 response 曲线会优先使用宽画布，已指定的 science.wide 保留。

**模型复核语义，脚本负责排列**。类型只提供初选，不能证明因果。若风险案例直接验证同一机制，或同名指标来自不同硬件、不同版本，依据材料用下表覆盖初选。两组证据也可用 relation 明确选择分区。

| 判断 | relation | 例子 |
|---|---|---|
| 各块互为依据、共享对照或形成一条论证 | linked | 分配策略变化、最大负载、实测瓶颈和失效条件 |
| 各块答不同问题，可以分别汇报 | independent | 同期评审的缓存容量、构建环境、精度验收及排期，各自有结论 |

每个独立小标题对应一个区块，每页支持 2–4 块。两块左右排列，三块主图居左、右侧上下两块，四块按先上后下、先左后右排列。不必凑四块。按叙述顺序放置证据，分区页不自动调换基线和改动的顺序。每项 evidence 默认自成一块，合并支撑材料可直接放入同一项 blocks，或为各项明确指定从 1 开始的连续 slot。单块用 wide。多组独立专题若连总问题都没有，先考虑分开汇报。

同样的证据类型可以导向不同的分区。例如同一次优化的机制和实测用 linked，两个项目各报一组实测用 independent。分区小标题直接写内容名，不加字母前缀。确认图中自身的数学符号、方案名和来源编号未被删改。

## 根据主问题标记证据

| 证据 kind | 适合表达的内容 | 优先查看的图形 |
|---|---|---|
| architecture / mapping / matrix / routing / formula | 主干定位、地址映射、矩阵运算、稀疏路由、代数差异 | stack、blocks / memory、tile / windows、experts / route、公式 |
| optimization | 讲改动怎样生效，含前后动作、触发条件或输出约束 | [同对象对照图](optimization.md)，再配规格表或测量 |
| baseline + change / contrast | 同范围的两个实现或版本差异，重在查值、选型 | 对齐同类型图或差异表 |
| trace / sweep / tradeoff / measurement | 时间重叠、阈值扫描、两个指标之间的取舍、单项度量 | lanes、sweep、tradeoff、实测记录 |
| decision / boundary / risk | 行动、适用范围、反例 | 短结论配主证据，允许不画图 |
| response / distribution / replicates / quantile | 参数响应、组内分布、多次测量、分位数 | [科研图表](science.md)的曲线、雨云、带点分组柱和经验累积分布 |
| association / uncertainty / composition / multivariate / field | 相关性、效应区间、构成、指标轨迹与场 | 联合密度、热图、区间图、堆叠图、轮廓图、曲面或极坐标 |

若第一项是 optimization，内容归入机制类，允许同时有 contrast 表和 measurement 图。类别与分区分开决定。只有一组证据时仍整幅展示。其余情形脚本优先识别同口径变更、决策主证据和专项数据，其余按类别数量判断，同票时优先第一项。混合页若有更明确的问题，可标 focus 为 mechanism、compare、benchmark 或 brief。它只确定语义类别。layout 供用户明确指定模板等情况使用。单组证据用 wide。对比页有四组证据时依次为上左、上右、下左、下右，其余通常左、右交替排列。补充证据可用 slot 从 1 起绑定对应位置。不要为填满模板增加无关内容。

未指定区块关系且四组主证据全部属于上述科研类型，且首组为 response 时，自动选用 research。上方为宽幅响应图，下方按顺序排三项补充证据。若问题不需要四图，保留原有版式。切勿为了触发版式拆分数据或补造样本。

讲优化时可在提纲写可选的 variable 来缩小候选范围。补入 data 后也可根据字段自动推断，不用指定图名。复用原图时直接填 blocks，不填 data。示例和校验规则见[优化前后](optimization.md)。

## 图形库取材与数据约束

[参数目录](../assets/figures.json) 保存可替换数据的示例、用途、论文图号和链接。取材于原图的表达方式，组件数据为演示输入。把 JSON 中的 diagram 复制进 blocks，替换输入、单位和 alt，检查来源和图例。需要准确呈现原始实验时优先复用原图。原图提取另见 [图源说明](render.md#原图截取和审计)。

| 组件 | 论文参考与提炼方法 | 输入约束 |
|---|---|---|
| tile | [FlashAttention 图 1](https://arxiv.org/pdf/2205.14135#page=2) 的分块访存思路，扩展示意因果掩码 | n 为 4–16 的方阵边长，block 整除 n，active 为从 0 起的块行、列。有效单元比例不代表计算节省 |
| blocks | [PagedAttention 图 6](https://arxiv.org/pdf/2309.06180#page=6) 的逻辑块与物理页映射 | mapping 按逻辑块顺序给物理页编号，used 按同序给已用槽数，暂限一对一映射 |
| lanes | [Megatron-LM 图 4](https://arxiv.org/pdf/2104.04473#page=3) 的多资源共轴时序 | rows 含资源与按时间排序的 [开始,结束,阶段] 列表，同一行不重叠。不同方案共用 duration 和 axis |
| experts | [DeepSeek-V2 图 2](https://arxiv.org/pdf/2405.04434#page=5) 的共享与稀疏路由关系，改用矩阵展示 | routes 每行含 topk 个不同的路由专家，顺序为优先级，编号从 0 起。共享专家不计入 |
| sweep | [DSpark 图 5](https://arxiv.org/pdf/2607.05147#page=15) 的接受量、拒绝量与概率，分层展示 | points 为 [阈值,接受量,拒绝量]，档位递增、等距陈列，概率由两量计算 |
| tradeoff | [DSpark 图 7](https://arxiv.org/pdf/2607.05147#page=18) 的服务目标切面 | series 每组为名称和按 x 递增的非负点对。at 画出对齐的 x 参考线，禁止把插值当实测 |

新增资源时把出处、原图支持的关系、重绘的数据要求和示例同时保存。实现增加到 scripts/paper_plots.py，关联 scripts/story.py，回归测试同时核对有效和异常输入。
