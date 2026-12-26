# Exam Sheet Builder · 1.3.0

**用一张纸查到解题所需的公式、条件和例外。** 中英双语课程资料适用。附可独立运行的 XeLaTeX 排版工具、检查报告与示例。

[English guide](README.en.md) · [示例 PDF](examples/series.pdf) · [输入源码](examples/series.tex) · [可直接编译的示例](examples/series-standalone.tex) · [检查报告](examples/series-checks.json) · [使用规则](skills/cheating-paper-builder/SKILL.md)

**默认版式**　A4 竖向三栏，红色行内标题、黄色关键词、浅橙色易错提示。下图截自 [均值与方差示例](examples/quickstart.tex) 的页首。用 `--theme lecture-mono` 可保留相同层次并切换为灰阶。

![默认版式中的公式、条件、易错点和 Python 代码](examples/quickstart.png)

**完整示例**　下图为 [自定义配置](examples/landscape.json) 生成的 A5 横版级数参考纸，可配合题号复核。

![A5 横向，三栏，8 pt。展示无穷级数的判别条件、反例、展开式和端点检验。](examples/series.png)

**先试 Q2**　下载 [离线复核页](examples/series-review.html) 后用浏览器打开，搜索 Q2。在同一张纸上定位幂级数半径、端点和对应的判别法。支持缩放、分题记录和导出修改意见。打印使用原 PDF。

[六道自拟练习与三个目标](examples/questions.md) · [复核索引](examples/series-audit.md) · [同类项目与设计取舍](COMPARISON.md)

## 用法一　交给支持 Agent Skills 的助手

把 [cheating-paper-builder](skills/cheating-paper-builder) **整个目录**复制到客户端指定的技能目录中。保留 SKILL.md、assets 和 scripts 的相对位置。提交讲义和考试要求，例如

> 根据这些讲义和往年卷制作一张 A4 双面参考纸。正面放常用判别法，背面放幂级数和展开式。正文至少 7 pt，不能放完整例题。保留英文术语，易错点用中文。附可编辑源码。

助手按章节整理来源，合并同一试卷的不同版本，把定理假设和边界条件放在公式旁边。规定只允许公式时，提示语和例题应移出纸面。只允许手写的考试可要求手抄参考稿。请先确认课程要求。

## 用法二　在本地排版

已有可信的 LaTeX 正文时，可单独使用命令行。程序只接受正文片段。提炼 PDF、PPT 和扫描件由助手完成。

需要 Python 3.9 或更高版本、XeLaTeX、Poppler 命令行工具和中文字体。Python 仅用标准库。Ubuntu 或 Debian 可按需安装以下包。

~~~bash
sudo apt-get install python3 texlive-xetex texlive-latex-extra texlive-lang-chinese fonts-noto-cjk poppler-utils
~~~

在项目根目录运行下列命令，生成上图的 A4 竖版片段。换字体或系统后，断行可能改变。

~~~bash
python3 skills/cheating-paper-builder/scripts/build.py examples/quickstart.tex --out build/quickstart
~~~

若要生成完整 A5 横向样例和离线复核页，运行以下命令。

~~~bash
python3 skills/cheating-paper-builder/scripts/build.py examples/series.tex \
  --out build/series --layout examples/landscape.json \
  --require Dirichlet --require 幂级数 --audit examples/series-map.json --review
~~~

查看 build/series 下的 CheatSheet.pdf、可单独编译的 CheatSheet.tex、逐页 PNG 和 checks.json。输出目录须为空或尚未创建，重复运行时请换目录名。编辑最终 .tex 文件后可以直接用 XeLaTeX 重新编译。使用插图时同时保留 figures/。

### 写自己的正文

复制以下片段为 body.tex，无需导言区。使用 `\SheetColumns` 时，列数由命令行控制。需要混排可传固定值，例如 `\begin{sheetcols}{2}`。要强制翻面，在两个栏组之间加 `\newpage`。

~~~tex
\begin{sheetcols}{\SheetColumns}
\topic{幂级数 Power series}
\keyterm{半径} 若 \(0<R<\infty\)，则 \(|x-a|<R\) 时绝对收敛。\par
\warningline{两端 \(x=a\pm R\) 分别代回原级数检验。}
\end{sheetcols}
~~~

~~~bash
python3 skills/cheating-paper-builder/scripts/build.py body.tex --out build/my-sheet
~~~

| 参数 | 默认 | 用途 |
|---|---|---|
| --pages | 2 | 按 PDF 面数计。一张双面为 2，单面为 1 |
| --paper | a4 | a4、a5、letter。横向另加 --landscape |
| --columns | 3 | 2、3、4 或 auto |
| --theme | lecture | lecture-mono 为同版灰阶。mono、ink 保留旧版黑白与彩色主题 |
| --layout | 无 | 复用上一次的 layout.json。--portrait 可覆盖横向配置 |
| --audit | 无 | 传入目标与标记清单 |
| --review | 关闭 | 导出独立的复核页 |
| --min-pt / --max-pt | 6 / 6.5 | 正文字号范围。省略上限时至少采用规定的下限。旧版主题默认 5.5 / 7 |
| --margin-mm | 7 | 四边页边距，按打印机调整。旧版主题默认 5 mm |
| --require | 无 | 可重复指定，按提取出的文本检查关键词 |
| --figures | 无 | 仅放直接引用的 PDF、PNG、JPG、JPEG 文件，例如 `\includegraphics[width=\linewidth]{figures/curve.pdf}` |

### 如何判断结果

- 从字号上限开始尝试，每次缩小 0.5 pt，必要时尝试下限。保留原始正文，不删段落。若仍超页或越界，请拆长公式、改栏数或重新筛选内容。
- 发现缺字、未解析引用、超宽或超高盒子、纸型不符、空白页、边缘墨迹或缺少指定关键词等问题时，检查脚本的退出状态和 checks.json。通过为 0，构建失败为 1，参数错误为 2。
- 边缘检查用 144 dpi 灰度图，允许约 0.8 mm 的字形外伸。仍需目视检查表格、上下标、重叠及打印机可用边界。正文下限不约束显式改过字号的片段或所有数学标记。
- 关键词可受 PDF 提取顺序、断字或字体影响。公式、来源、考试规定和实印效果由使用者复核。
- 仅编译自行编写或已经检查过的 TeX。程序用临时目录且关闭 shell escape，TeX 仍可能读取本地文件。请避免上传个人讲义、未公开试题、构建日志和包含个人路径的报告。

## 用法三　给公式加定位，给题目查漏

1. 按考试范围，从题目或学习目标独立列出需要的公式与条件。参照 [series-map.json](examples/series-map.json)，为每项填写 id、topic、source、needs。可加 note 和 required。每个 needs 名称对应正文中一处不印在纸上的标记，例如 `\sheetmark{radius}`。标记贴着对应内容放置，不要放在单独的空行。
2. 用 --audit 传入清单。生成的 audit.md 按题列出来源及页码。必需标记缺失时保留诊断并停止导出，可选项缺失时保留提示。检查结果只说明标记能否找到。对照原题复核适用条件、步骤与边界。详见 [定位格式](skills/cheating-paper-builder/references/topic-index.md)。
3. 加 --review 生成自包含的 review.html。导出的 revision-notes.txt 可交给助手进行下一轮修改。关页前记得导出，程序不自动保存输入，也不改写 PDF。索引、检查报告和复核页可能含私人内容，只在本地使用。项目样例均为自拟。
4. 下一轮可用 --layout build/series/layout.json 复用最终版面。命令行覆盖配置文件。页数、方向、纸型、主题、正文范围、边距和最终栏数会保存，输入文件路径及来源不会写入布局。新一轮仍需单独传入 --audit 和 --review。

用 --columns auto 允许在当前字号下先试其他栏数。可调的正文必须包含 \SheetColumns，已有 \columnbreak 时请直接选定栏数。column_depth 估计每栏最后一处墨迹相对于可打印高度的位置。此值不表示面积占用率。混排和页脚会影响估计。

## 运行测试

~~~bash
python3 -m unittest discover -s tests -v
~~~

测试调用实际的 XeLaTeX 和 Poppler。覆盖双语源码重编、双面输出、页数限制、空白页、越界、关键词、字号回退、已有文件保护、缺字、边距、图片、未定义引用、跨页定位、缺少必需标记、非法配置和纸面像素一致性、默认版式和灰阶输出等。
