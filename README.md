# Huawei Tech PPT

面向技术评审、模型分析和论文汇报的 Codex 技能，可生成离线 HTML 演示文稿。先整理每页的问题、结论和证据，再选择图表与版式。

## 安装

需要 Git 和 Python 3.10 或更高版本。请使用以下命令获取包含上游核心的完整仓库。

~~~sh
git clone --recurse-submodules https://github.com/Orla-see/huawei-tech-ppt.git
cd huawei-tech-ppt
python tools/install_ppt.py
~~~

默认安装到 `~/.codex/skills/huawei-tech-ppt`。已有目录会保留，可用 `--dest` 指定新目录。仅下载源码 ZIP 不包含上游核心。

## 使用

在 Codex 新开对话，附上材料并输入“用 $huawei-tech-ppt 做一份技术评审汇报，说明核心机制、实验结果和适用边界”。

[技能说明](skills/huawei-tech-ppt/SKILL.md) · [工作流](skills/huawei-tech-ppt/references/workflow.md) · [滑动窗口示例](examples/ppt-mixed.json)

本项目原创内容采用 MIT 许可。技术汇报核心引用 [LookAround0301/huawei-html-ppt](https://github.com/LookAround0301/huawei-html-ppt)，该子模块的许可以上游项目为准。
