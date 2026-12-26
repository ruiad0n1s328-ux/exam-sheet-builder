# 参考项目与设计取舍

v1.3 延续了 v1.2 的按题复核和版面复用，默认改用 7 mm 页边距、6 至 6.5 磅的三栏版式。下面记录早期设计的由来。

以下比较基于项目公开的说明、技能规则和可读取的模板。没有运行第三方项目，也没有复制它们的模板或脚本。测试数据仅来自 Exam Sheet Builder。

| 参考项目 | 最值得学的地方 | v1.1 已具备 | v1.2 新增 | 有意保留的差异 |
|---|---|---|---|---|
| [wyc79 / cheatsheet-creator-skill](https://github.com/wyc79/cheatsheet-creator-skill/blob/main/cheatsheet-creator/SKILL.md) | 分开精简稿和带出处的复习稿。用原题检查单看纸面能否完成解题，区分缺知识、条件不全和计算失误。还提出用对照组检验例题价值。 | 分文件阅读、同卷去重、内部记录出处和关键词检查 | 为每道小题建立需求清单。把公式与易漏条件分别定位到最终 PDF，单独输出来源索引。按题检查选法、条件、步骤与边界。 | 默认不做多组模型模拟考试，减少资源消耗。定位率不代表可解题率。 |
| [Jennifer-00 / dense-cheatsheet-latex](https://github.com/Jennifer-00/dense-cheatsheet-latex/blob/main/SKILL.md) · [排版说明](https://github.com/Jennifer-00/dense-cheatsheet-latex/blob/main/references/style-guide.md) | 从学习目标提取核对项。计算保留关键代入，解释题保留因果。观察每栏底部，找出可以移动的表格。 | 给定字号上下限后试排，检查超页、越界与缺字 | 自动换栏后再缩字。估计各栏墨迹下沿，识别空栏。学习目标也可关联多处内容。 | 常用 A4 纵向三栏，v1.2 正文默认不低于 5.5 pt。遵守课程下限，空白不靠重复例题填充。 |
| [Evan715823 / cheatsheet-generator-skill](https://github.com/Evan715823/cheatsheet-generator-skill) · [工作流程](https://github.com/Evan715823/cheatsheet-generator-skill/blob/main/skills/cheatsheet-generator/SKILL.md) | 可配置版面和内容，按主题组织。用户在预览中提出修改并补充图片。 | 支持局部修改、按章节整理、选择纸型与栏数 | 可复用的布局配置、可选彩色强调和独立离线复核页。按题号或来源查找，跳到公式，导出本地修改意见。 | 不依赖浏览器服务。复核页不运行 TeX，不自动提交修改。助手收到意见后再次编译。 |

## 如何重现实质改进

1. [示例清单](examples/series-map.json) 中 Q1 同时需要比值判别、失效条件和备用判法。若去掉 limit-one 标记，单独搜 Ratio 仍可命中。启用清单后，缺项会出现在诊断文件中，程序不会输出正式 PDF。若标记还在、公式本身写错，须由助手或使用者对照原题判断。
2. 在 7 mm 页边距的 A4 纵向纸上，不可断开的 80 mm 内容在三栏中太宽。auto 会先尝试两栏，在集成测试中保留了 6.5 pt 正文。强制三栏时要重写长式或改变排版。
3. [示例 PDF](examples/series.pdf) 与 [复核页](examples/series-review.html) 使用相同的页面图像。下载后用浏览器打开 HTML，搜索 Q2，逐个检查半径、左右端点和所需判别法。打印时用原 PDF，复核页留作修改。

示例题均为自拟，不能据此推断任何课程的真题频率或成绩提升。
