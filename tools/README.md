# 从字稿到发行包

这是一套静态页面。可直接打开仓库根目录的 `index.html`。部署到 GitHub Pages 时，选择 `main` 分支和根目录 `/` 即可，仓库中的 `.nojekyll` 用于保留静态文件。站点采用相对路径，适配 `/BoatyTideFont/` 项目路径。项目不设置独立的 `CNAME`。

## 日常维护

改字时直接编辑 [五档 UFO 字稿](../source/masters/)，排版表、墨色算法和单字编辑方法见[字体构建说明](../source/README.md)。字体构建不需要旧版发行包。静态字体和墨色版通过检查后，制版工具会读取真实的字数、字形和字宽。

| 操作 | GitHub 的处理方式 |
| --- | --- |
| 只修改官网、文档、制版工具或发布说明 | 跳过字体工作流。推送到 `main` 后，GitHub Pages 自动更新官网 |
| 修改母稿、排版数据、字体脚本、字体构建依赖、规范字表或许可，版本号不变 | 向 `main` 提交合并请求或推送时，编译、校验、重排字样并保留五天的构建结果 |
| 将根目录 [VERSION](../VERSION) 提升到新版本，随改动推送到 `main` | 优先使用同版本、同一文件树的已验收候选制品。没有匹配记录时，完整构建并验收后再发布 |
| 手动运行[字体构建与发布](https://github.com/W-Boat/BoatyTideFont/actions/workflows/font.yml)，标签留空且不勾选同步 | 只做构建和检查 |
| 在 `release/3.003` 这样对应的同版本分支手动运行，标签留空并勾选同步 | 全部检查通过后仅写回对应分支。复核后把完整版本合入 `main`，避免官网先读到旧字库 |

发版说明放在 [releases/v3.003.md](../releases/v3.003.md)，文件名与新版本对应。3.003 合并两轮更新，按 3.001 至 3.003 的实际差异列出增改字表。[逐项改字索引](../releases/v3.003/changes.txt)列出变动字重与字形编号，[排版索引](../releases/v3.003/layout.txt)列出 24,066 条输入映射。正式发布前会逐字比对草稿与仓库中的发版说明。无需手动打标签或上传本地编译的字体。发布后，先执行 `git pull --ff-only` 取回 GitHub 自动提交的字体和制版结果，再开始下一次改动。

GitHub 并行编译五个字重。每个任务只检出本档母稿，常规档另行并行计算墨色。汇总后，制版、全量轮廓与排版检查、Windows WPF 和 macOS Core Text 绘制、Chromium 和 WebKit 的浏览器测试并行进行。全部任务通过后才允许发版。版本和收字数徽章使用仓库相对路径，制版时按实编字库核对数值。

候选分支写回成功后，GitHub 会按版本和完整 Git 文件树保存五天验收记录。保留候选提交历史合入 `main`，工作流会核实来源、验收结果和制品编号，直接取回该次构建结果，逐文件与主线比较后再核对草稿。合入时改过文件、记录过期、查询失败或手动补发都会走完整构建。下载的内容与主线不符时停止发布。

发布流程先检查远端 `main` 仍指向本次构建的提交，再将成品与字稿保存在同一版本中。候选与正式发布均会核对[本版定稿指纹](../releases/v3.003.sha256)，覆盖五档母稿、排版数据、十二个字体文件、十张更新图示、PDF 校样及索引。每版的 `BoatyTide-Update.zip` 从同版本图示生成。

工作流重新下载草稿中的四个使用包、更新图示包、全字谱、Word 校样和校验清单，逐项确认内容后才公开。版本号回退、同名标签或已有同名草稿都会阻止发布。构建期间如有新提交，先检查最新的 `main`，在手动运行界面填写与 `VERSION` 一致且还未发布的标签即可补发。如果已有草稿，先核对草稿的目标提交和附件。已发布版本发现问题时另发更高版本。

## 在本地复核

只编译字体可在仓库根目录运行前两行。完整演练请使用干净的临时副本和 Python 3.13，最后一步会更新副本中的字体、字样、页面、说明和下载包，并把公开成品放在新建的 `dist` 目录。Linux 上首次安装 Chromium 可增加 `--with-deps`。

```sh
python -m pip install -r source/requirements.txt
python -B source/build.py --jobs 3 --out build
python -m pip install -r source/requirements-checks.txt -r tools/requirements.txt
python -m playwright install chromium
python -B tools/release/test_plan.py
python -B tools/release/check.py --jobs 2
python -B tools/compat/browser.py --build build --browser chromium
python -B tools/release/stage.py
```

逐字查验、日文排版、数学符号和 GRAD 插值的命令见[完整回归](../source/README.md#完整回归)。验证 WebKit 时，安装 Playwright 对应的引擎并把 `--browser` 改为 `webkit`。浏览器测试比较两组不同的后备字体，给出实际回退、字形切换、竖排、异体与墨色的结果。系统 API 验证直接从文件加载字体，不向系统安装。

- `catalog` 从五份 TTF 读取 Unicode 映射、进宽和未编码字形。`standard.txt` 是供检索用的《通用规范汉字表》字符清单。
- `book` 包含 24 页手册的排印源稿和阅读器模板。印刷版和在线版使用相同的轮廓与测量数据。阅读器交互、窄屏排版和纸页样式分别维护在 `manual` 内的 JS 与 CSS 中。
- `proofs` 重排全字谱、Word 校样、A4 印样和双面明信片。
- `site` 生成标题轮廓、界面字体子集、缺字索引、蓝帆图标和仓库字样。打包程序会重读每个压缩包并核对其中的文件。

单独运行 `python tools/site/poem.py` 可以用五档舟汐体重新排印宽屏和窄屏的矢量字样，并生成仓库首页的四个导航按钮。欧阳修《采桑子·轻舟短棹西湖好》的词句与标点据[新华号所载文本](https://app.xinhuanet.com/news/article.html?articleId=d14cd548-4e38-43d6-a485-82db8d36d4e0)排印。

## 字源与许可

`assets` 和 `manual` 里的字体子集按本站界面和手册所需字符裁切，仍适用 [SIL OFL 1.1](../OFL.txt)。其他项目建议选用[完整字体](../fonts/)，以免缺字。再分发字体时请保留版权声明与许可全文。

核对 3.003 的[字源记录](../source/data/sources.json)时，可查阅 Noto Sans CJK 2.004 的[简体中文常规与粗体](https://github.com/notofonts/noto-cjk/tree/523d033d6cb47f4a80c58a35753646f5c3608a78/Sans/OTF/SimplifiedChinese)、[简体中文与日文可变字体](https://github.com/notofonts/noto-cjk/tree/523d033d6cb47f4a80c58a35753646f5c3608a78/Sans/Variable/OTF)，以及 Google Fonts 收录的 [Noto Sans 2.015](https://github.com/google/fonts/tree/2984c575fdce412ee02b2baaba67672b9a9434d8/ofl/notosans) 和 [Noto Serif Hentaigana 1.000](https://github.com/google/fonts/tree/3bfbfd71d24f2290f22a16567ae169f955c50797/ofl/notoserifhentaigana)。

[规范字清单](catalog/standard.txt)可从 [Unihan 17.0](https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip) 复现。在 `Unihan_OtherMappings.txt` 中取 `kTGH` 值以 `2013:` 开头的 8,105 个字符，按码位升序连接，末尾加一个 LF，保存为不带 BOM 的 UTF-8。分发适用的 Unicode 数据时请保留 [Unicode 许可](../Unicode-LICENSE.txt)。Unicode 码表 PDF 另有[使用条款](https://www.unicode.org/copyright.html)。

字体许可不自动涵盖网站图文和品牌标志。部分制版脚本调用 [PyMuPDF 1.26.3](https://pypi.org/project/PyMuPDF/1.26.3/)，该依赖提供 [GNU AGPL v3](https://www.gnu.org/licenses/agpl-3.0.html) 和商业许可。分发集成工具或用它提供网络服务时，请按实际用法核对所选许可的要求。
