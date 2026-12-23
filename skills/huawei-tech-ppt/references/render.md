# 单文件 HTML 制作

脚本路径相对本技能根目录。工作用 JSON 和图片放在用户的任务目录中。Python 3.10 以上。完整流程见 [融合工作流](workflow.md)。只需快速预览融合页时也可直接使用 render.py。

```text
python -X utf8 scripts/render.py deck.json report.html
node scripts/check.cjs report.html previews
```

第二条为可选的本地浏览器检查，需要 Node.js、可解析的 playwright 包和 Chrome。使用 Edge 时设环境变量 PPT_BROWSER=msedge。检查器会离线打开本技能生成的文件，在两个视窗检查越界，输出逐页 PNG，核对打印页数和翻页。请给每次检查单独的输出目录。没有 Playwright 时直接在可用浏览器打开 HTML，查看每页及打印预览。检查器无法判断图中文字是否可读、数据是否正确。

## 文件结构

新报告按[内容提纲](story.md)生成。下例及其按栏数判断的规则用于已有 panes 底稿和低层排版。使用 evidence 时先按证据分类，不会依据图表块数倒推类别。

可直接运行下例。仅演示任务分工，不含真实测量值。

```json
{
  "title": "推理服务性能分析",
  "slides": [{
    "layout": "auto",
    "title": "首个输出与后续生成的耗时要分别统计",
    "conclusion": "先按输入和输出长度对请求分组，再分别看首个 token 的等待时间和后续 token 的生成间隔。",
    "split": 55,
    "panes": [
      {"title":"观测指标","blocks":[
        {"table":[["指标","计时区间"],["首个 token 时延","请求发出至收到首个 token"],["后续生成间隔","相邻两次收到输出 token 之间"]],"widths":[39,61]},
        {"note":"客户端计时包括网络传输。"}
      ]},
      {"title":"如何比较版本","blocks":[
        {"sub":"固定测试条件"},
        "保持硬件、并发和请求集合一致，单独记录前缀缓存命中情况。",
        {"sub":"比较相同分组"},
        "按相同分位数对比两个版本，给出各组的样本量。"
      ]}
    ],
    "source":"测试方案示例"
  }]
}
```

顶层可选 logo 字段为本地图像路径。做样张选择器时，顶层 labels 填与 slides 等长的字符串数组，如 ["关联分析","独立专题"]。正式演示省略 labels。演示支持方向键、空格、Home、End、全屏、点击原图放大、Esc 退出放大、打印。文件末尾 #2 直接跳到第二页。

## 组织页面

画布 1600 × 900，16∶9。每页用 title，选填 source。默认省略 layout 或设为 auto。标题控制在一行，结论栏控制在两行。正文在 panes 中按顺序放区块，每个区块有可选 title 和必填 blocks 数组。文字多且间距不均时可在区块设置 "spread":true，让内容上下分布。split 为左栏百分比，范围 25 到 75。

页首与正文分别选择。任意正文页可用 "conclusion":"判断与条件" 启用红色分析结论栏。普通副标题用 lead，二者择一，没有就都省略。旧文件显式 layout 为 brief 或 wide 且只有 lead 时沿用旧版结论栏，要改成普通副标题就设 "conclusion":false。封面只用 lead。加栏后重新检查正文高度，优先删除重复判断、让图片自动分配高度或拆表。

新建分区页按[区块关系](story.md#区块关系与排列)选版。panes 接口同样支持页面级 relation，值为 linked 或 independent。无关系标记的旧稿按原规则处理，四块用 compare，一块用 wide。两块中有数字表且属于成本性能对比或多表评测时用 benchmark，有公式、多图或长说明时用 mechanism，其余用 brief。两块可用 purpose 指明 benchmark、mechanism 或 brief。指定 layout 优先级最高。封面显式用 cover。在同一页混用 blocks，例如 compare 下排左侧用 steps，右侧放 math 与 table。正文不要显示字母编号或样式名称。

| layout | panes 数和阅读顺序 | 调整建议 |
|---|---|---|
| linked | 2–4，各有短标题 | 浅蓝灰标题带，按逻辑顺序组织。无分图编号。 |
| independent | 2–4，各有短标题 | 居中题签，主区轻框、辅区横线。与 linked 均可用 split 调左右比例，top 调上下比例。 |
| mechanism | 2，左、右 | 左图可给主图 height 为 400 左右，第二张自动填余量。右侧用 sub 分段，末尾放 finding。 |
| compare | 4，左上、右上、左下、右下 | top 为上排占比，默认 57。上排必须给两个区块写标题以显示红底题签。右上单张表自动撑高。下排用 steps 与图。 |
| benchmark | 2，左、右 | 开放双栏，用红色小标题与灰线分组，勿加黑框。小节用 sub，分组数值用 numeric，表后用 point。用不同列底色区分实测、估计与目标，并在表头写明。 |
| brief | 2，左、右 | 推荐 split 取 55 至 60。左图右文，右侧小表建议 3 至 5 行。 |
| wide | 1 | 只给一幅宽图或一张宽表。 |
| cover | 0 | 正式多页汇报需要封面时用 title 与 lead，省略 panes。 |

## 按主证据配色

新融合页默认 `palette: "auto"`，通常省略。首项 evidence.kind 表示本页主要问题，辅助表格或小图不改变选色。先查 `outline` 或 `plan.json` 的 `story.pages` 中的 `palette` 和 `palette_reason`。自绘图和 PowerPoint 复用 [palettes.json](../assets/palettes.json) 对应项。每页只用一套，不按页码交替，也不要求两套都出现。

| 主证据 | 配色 | 视觉重点 |
|---|---|---|
| 架构、映射、规格、版本对照、总览、决策及其他信息页 | 浅蓝绛红 `blue-crimson` | 蓝色基线 `#2D6BA0`，浅蓝表头 `#E2ECF7`，重点数据用绛红 `#B10020` 配淡粉底。 |
| 优化、测量、时序、扫描、权衡，或响应、分布、重复观测、分位数、区间分析 | 靛蓝琥珀 `indigo-amber` | 基线 `#234D82`，对照条 `#EEA310`，重点数字用深棕 `#943D04` 配淡琥珀底。浅色块用深字。 |

例如同一组材料，先讲架构位置时用浅蓝绛红。下一页解释三次调用如何合并时，按行对齐蓝色层块，写入位置保持同色，单独用琥珀色标出耗时变化。若还需解释读错版本，保留红色错误标记和版本号。缩小到放映尺寸，应该能先看到改动与读数，再查条件。

- 单页 `palette` 优先于 `deck.palette`。设为 `auto` 可恢复本页自动判断。指定 `legacy` 沿用旧融合色，`neutral` 使用下节中性方案。已有 panes 稿按显式用途、优化标记和首个技术图类型辅助选色。原版 panels 与 topics 继续走原接口。
- 普通表格用 `[[关键值]]` 标记要读的单元格，自动使用本页的重点字色和底色。正文中的相同记号保留红字。显式表格列色和图表系列的 `color` 优先。简单对照图把基线放首项、对照放第二项，若顺序不同或同系列跨页复用，直接指定一致的系列色。
- 技术图优先使用 `layers` 追踪对象，`before` 与 `after` 区分合并前后，`baseline` 与 `result` 区分对照数据，`bad` 标记错误。连续量、正负量、科研图组保留原有色标和点形。外部图片和已有 SVG 保留原色，重绘时从图源按语义赋色。

自绘 SVG 或原生 PPT 图元时，先把 `outline` 的输出读作 `outline`，再按原页码取色。先生成图源，再把导出的文件放入 `image`。修改主证据后重新生成受影响的自绘图。

```python
colors = json.loads((skill_root / 'assets/palettes.json').read_text(encoding='utf8'))
by_page = {p['page']: colors[p['palette']] for p in outline['pages'] if p['palette'] in colors}
# 矩形用 result，旁边的数字用对比度更高的 result-text
fill, label = by_page[page_no]['result'], by_page[page_no]['result-text']
```

## 中性配色与图内语义

指定红标题、黑正文、浅灰表头的中性页时，按页设置 `"palette":"neutral"`。此选项独立于分区样式。中性页保留细分区线和标题位置，独立专题用黑色居中小标题，表格弱化竖线。避免另加下划线、标题底色或成排徽章。

| 元素 | 参考色 | 使用方法 |
|---|---|---|
| 总标题、分析结论标签、少量异常值 | `#C00000` | 只有独立结论才用红色标签。已有标题和强调值时，不再把全部分区标题铺红。 |
| 正文和注解 | `#1D1D1A`、`#606060` | 主次用字号、字重、位置和明度区分。 |
| 表头、公式说明底色 | `#F2F4F6` | 表身留白，用列对齐和浅横线支持查数。仅在确需强调的单元格用淡粉 `#F8EDEC`，仍保留数值或符号。 |
| 技术图的有效路径与淡底 | `#1E77B4`、`#DAE7F3` | 不参与的元素退到灰色 `#D9D9D9`。同一物理量的不同层优先用层号与行位置。错误读取标红并写出旧值。 |

颜色服务于数据含义。若有新增预算、通过与拒绝等独立状态，可局部增加黄、青绿等区别色并解释图例。图内同一颜色避免在不同区块交替表示层号、方案、正确与错误。跨图同组数据优先保留原有科研色标与点形。

脚本将此选项传给内置 fusion、replay 图，HTML、SVG 和可编辑图源采用同一配色。外部图片、已有 SVG、科研图表和其他专用图保留原色。自绘图、原生 PowerPoint 表格和数据图按上表分配颜色，不对论文原图全局替色。

## blocks 按需组合

自绘技术图用 {"diagram":{...}}，内部字段见 [图源接口和示例](figures.md#图源接口和示例)。与 image 一样，外层可加 height，缺省自动分配空间。左右对照的设备图、块图使用 split 50、相同画布与等高图区，图下说明写成相同的行数。查看放大图，检查 SVG 内部的箭头和标签，HTML 越界检测不能代替这一步。

- 字符串生成段落。**重点** 加粗，[[差异]] 红字，~~判断~~ 蓝字。支持换行符，内容按文本转义，不插入 HTML。
- {"image":"img/topology.png","alt":"双塔结构"} 保持比例。图片相对 JSON 文件，置于同目录或其子目录，支持 PNG、JPEG、WebP、SVG。仅使用来源明确、无外链的静态图。可选 height 指定像素高度，省略时图平分余量。
- {"table":[["配置","时延（ms）"],["基线","10"],["新方案","[[8]]"]],"widths":[60,40],"numeric":true,"colors":["","green"]} 是示例数据。首行表头，行列对齐，列宽合计 100。numeric 将第一列以外数字右对齐。colors 按列使用空字符串、blue、green、peach、rose、gray。
- {"steps":["**第一项。** 说明","**第二项。** 说明"]} 自动编号。
- 其他单字段对象为 sub 小节、math 单行公式、caption 居中图注、note 灰色口径说明、finding 红色结论、point 居中加粗。math 使用 Unicode 字符，不解析 LaTeX。

## 原图截取和审计

先读原文图注和实验设置，在 72 dpi 的整页预览上选矩形。使用 Poppler 的 pdftoppm 渲染原始区域，原件保持不变。以下坐标仅示范命令，按实际页面调整。

```sh
pdftoppm -f 5 -l 5 -singlefile -r 72 -png paper.pdf page5
python scripts/paper_figure.py paper.pdf 5 img/fig1.png --box 70 84 520 345 --dpi 288
```

页号从 1 起，矩形依次为左、上、右、下，单位为显示页左上角起算的 PDF 点。可用 `--renderer` 指定 pdftoppm 路径。预览每张成果，确保图例、轴名、色阶和单位完整，去除邻段正文。无 Poppler 时用可用的 PDF 渲染器等比导出同一区域。无法读取原文时说明来源缺口。

图片块示例 `{"image":"img/fig1.png","alt":"请求随并发变化的验证预算","origin":"paper","citation":"作者，论文标题，图号，页码，版本"}`。origin 可用 paper、report、user、data（数据绘制）、redraw（有据重绘）。在 citation 记录出处或数据范围，另在页脚 source 写明可见引用。简化重绘写出省略项。手写 SVG 也需登记。对于同组证据给页面填相同的 `evidence_group`，例如同一平台、批量、版本的同一次采集。

详版设置 `deck.density="dense"`，简版仍可用 brief 或 wide。plan 的 editorial_review 和 render 的 diagram-audit.json 会把插入图列在 images，把生成图留在 diagrams。validate 返回合页、来源、密度及结论栏提醒。审计不判断引文真实性、图意和读图效果。涉及多版本时，确认原图仅支持其对应的结论。

## 首页与重复图形

技术详版可给图片标注 `role` 为 example（辅助示例）或 evidence（主证据），用 `visual_kind="flow"` 标识流程图，尤其是无法解析的位图。仅在教学场景用 `deck.audience="intro"`。版式由内容选取时省略 layout。高度未指定的图会平分栏内剩余空间，辅助示例优先缩成一句，保留小图时显式限定高度。

详版审查会在首个正文页检查未限高或超过 180 像素的辅助示例，识别范围包括明确声明的图片与部分含示例字样的图注。possible_flow_figures 根据显式标注或常见矩形加箭头特征提示疑似重复图形，不能识别所有位图、路径和自定义图。检查页面实际尺寸、原图适配性、图与正文是否重复，再决定保留或改图。验证结果的 ok 只反映结构能否通过校验。

## 复核

先查标题、对比口径和数值，再看图表。若图过小，优先拆出次图或改用 wide。长表先改列宽、删重复单位或按语义拆页。检测到越界时按返回的页码与标签定位，禁止用裁切掩盖溢出。保持图片四边、图例和来源完整，避免标题尾字孤行。
