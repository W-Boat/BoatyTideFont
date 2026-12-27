[![舟汐体 Boaty Tide，海面上一叶帆迎着落日](assets/cover.png)](https://w-boat.github.io/BoatyTideFont/)

<p align="center">
  <a href="OFL.txt"><img alt="字体许可 OFL 1.1" src="tools/site/badges/license.svg"></a>
  <a href="#收字范围"><img alt="收录 21,249 个汉字" src="tools/site/badges/han.svg"></a>
  <a href="https://w-boat.github.io/BoatyTideFont/"><img alt="官网可用状态" src="https://img.shields.io/website?url=https%3A%2F%2Fw-boat.github.io%2FBoatyTideFont%2F&amp;label=%E5%AE%98%E7%BD%91&amp;up_message=%E5%9C%A8%E7%BA%BF&amp;down_message=%E7%A6%BB%E7%BA%BF&amp;style=flat&amp;labelColor=0a1c41&amp;up_color=174dec&amp;down_color=53647d"></a>
</p>

<p align="center">
  <a href="#下载与安装">下载字体</a> · <a href="https://w-boat.github.io/BoatyTideFont/#try">在线试排</a> · <a href="https://w-boat.github.io/BoatyTideFont/glyphs/">查字</a> · <a href="https://w-boat.github.io/BoatyTideFont/manual/">设计手册</a>
</p>

**舟汐体**（Boaty Tide）是一款笔端微圆的开源中文黑体，有五档字重和可变墨色版，可免费商用。

> 无风水面琉璃滑，不觉船移。<br>
> 微动涟漪，惊起沙禽掠岸飞。
>
> —— 欧阳修《采桑子》

这是一款为我个人的创作而设计的字体。<br>
我希望它拥有像潮汐一般的呼吸感，像涟漪一样的灵动感，以及像小舟一样的俏皮感。

「舟」中间的一横向两边伸出，笔端收成圆角。「汐」的三点水顺势向下，末笔轻轻往上一提。再看词里的「涟漪」，「漪」的这一提比「涟」收得短些，给右边的「猗」多留了一点空隙。

## 下载与安装

当前字体版本为 **3.000**。日常排版选桌面字体包即可。

| 用途 | 文件 | 内容 |
| --- | --- | --- |
| 桌面排版 | [下载 TTF](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-TTF.zip) | 五款静态字体 |
| 网页嵌入 | [下载 WOFF2](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Web.zip) | 五种字重及 CSS 样式表 |
| 微调墨色 | [下载墨色版](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Grade.zip) | 常规字重的可变 TTF、WOFF2 及 CSS 样式表 |
| 离线试读 | [下载离线版](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Offline.zip) | 完整解压后打开 `index.html`，即可试排、查字和翻阅手册 |

解压桌面包后，在 Windows 上选中五个 TTF 文件，右键选择「安装」。在 macOS 上用「字体册」添加。使用 fontconfig 的 Linux 桌面可将字体放入 `~/.local/share/fonts/`，再运行 `fc-cache -f`。

重新打开排版软件，搜索 **舟汐体** 或 **Boaty Tide**。部分软件会单独列出细体、中等和半粗。可变墨色版和静态常规版共用家族名，桌面上建议择一安装。

[按字重单独下载](fonts/README.md#桌面)　·　[网页嵌入示例](fonts/README.md#网页)　·　[仓库中的压缩包](downloads/)

## 字重与墨色

[![一叶舟，千里月。由上至下为 300 细体、400 常规、500 中等、600 半粗、700 粗体。](assets/weights.png)](https://w-boat.github.io/BoatyTideFont/#weights)

排一页书，可以用 400 常规排正文，500 中等标出段内的关键词，600 半粗排小标题。扉页上的一句引文，试试 300 细体。封面上只留几个大字时，可以用 700 粗体。

同一段字换成深底白字，有时会显得稍粗。在[墨色试排](https://w-boat.github.io/BoatyTideFont/#grade)里把滑杆往左移一点，笔画就会变轻，字宽保持不变。`GRAD` 的范围为 −30 至 +30，0 对应 400 常规。部分笔画密集的字、附标和符号保留原轮廓。五档字重各自独立，当前没有连续字重轴 `wght`。

## 收字范围

每一档收录 **23,344 个 Unicode 码位**，其中有 **21,249 个汉字**。另有缺字框、时间冒号等 8 个未单独编码的字形。

| 字表与区段 | 收录情况 |
| --- | --- |
| [《通用规范汉字表》](tools/catalog/standard.txt) | 全部 8,105 字，含一级 3,500 字、二级 3,000 字、三级 1,605 字 |
| GB 2312 | 全部 6,763 个汉字 |
| [《常用国字标准字体表》](https://github.com/NightFurySL2001/cjktables/blob/8f66005626c2b740691c569bd2dc856da8f48f2c/taiwan/standard/edu_standard_1.txt) | 全部 4,808 个字的码位 |
| CJK 统一汉字基本区 | 20,976 / 20,992 字，收至 `U+9FEF` |
| [汉字扩展 A 至 E 区](https://w-boat.github.io/BoatyTideFont/manual/#extensions) | 选收 273 字，各区依次为 77、36、44、8、108 字 |

各字表彼此有重叠。上表按码位统计。另收录全部 214 个康熙部首，以及拉丁、希腊和西里尔字母、假名、注音符号和常用标点。

舟汐体主要为简体中文横排设计，尚未专门适配中文竖排。港台常用字沿用同一套字形，当前没有独立的港台或日文字形版本。韩文收录了部分半角字母，未收录预组音节。

排人名、地名或古籍前，可把原文粘进[试排页](https://w-boat.github.io/BoatyTideFont/#try)，点选未收录的字即可回到它在原文中的位置。[查字页](https://w-boat.github.io/BoatyTideFont/glyphs/)支持直接输入文字、码位或 Unicode 名称。试试 [U+6C50](https://w-boat.github.io/BoatyTideFont/glyphs/#U+6C50)，再切换字重看看「汐」的疏密变化。

[下载 327 页全字谱](https://w-boat.github.io/BoatyTideFont/specimens/Atlas.pdf)　·　[查看多语种字样](https://w-boat.github.io/BoatyTideFont/manual/#scripts)

## 排版细节

- **数字与时间**　同一字重下，十个数字等宽。排一列时刻表，`07:35` 和 `11:00` 可以上下对齐。启用 `calt` 后，夹在数字之间的半角冒号会上移，`A:B` 中的冒号保持原样。英文字母采用比例宽度。
- **标点**　排到「潮汐」《听海》这样的连续标点时，`kern` 会收紧 `」《` 之间的空白。`locl` 让中西文共用的引号、间隔号和省略号随文字环境换用相应的宽度。
- **附标**　`mark` 把组合附标放到基字上，`mkmk` 再把后一枚附标叠到前一枚上方或下方。舟汐体为 16 种组合附标提供了定位，实际效果取决于排版软件。
- **帆船**　拉丁字母取形于 [boatylab 的字标](https://w-boat.github.io/BoatyTideFont/manual/#sail)。选中独立单词 `boatylab`，开启样式集 01（`ss01`），第一个 `a` 就变成了一叶帆，复制出来仍是原文。也可单独输入私用区字符 [U+E000](https://w-boat.github.io/BoatyTideFont/glyphs/#U+E000)，换字体后它可能显示成别的图形。

## 纸上字样

在 [24 页设计手册](https://w-boat.github.io/BoatyTideFont/manual/)里，可以沿着同一条竖线，量一量五种字重的「舟」各留下多少空白。翻到后半册，还有[海湾渡轮的船票](https://w-boat.github.io/BoatyTideFont/manual/#boarding)、[早班船上的见闻](https://w-boat.github.io/BoatyTideFont/manual/#reading)和[鱼市的价目单](https://w-boat.github.io/BoatyTideFont/manual/#market)。

[![手册内页，舟和汐的笔画、字面宽度和留白](manual/inside.webp)](https://w-boat.github.io/BoatyTideFont/manual/#skeleton)

[手册 PDF](https://w-boat.github.io/BoatyTideFont/manual/BoatyTide.pdf)　·　[《雨后的第一班船》A4 印样](specimens/Ferry.pdf)　·　[可编辑校样](https://w-boat.github.io/BoatyTideFont/specimens/Ferry.docx)　·　[小䴙䴘明信片](specimens/Postcard.pdf)

打印可选用嵌入字体的 PDF，按实际大小输出。编辑 Word 校样前建议先安装桌面字体，部分软件会忽略文档中的嵌入字体。

## 反馈与参与

欢迎在 [GitHub Issues](https://github.com/W-Boat/BoatyTideFont/issues) 提交字形建议、缺字用例和使用问题。可以先搜索同一个字，已有讨论时直接补充用例。

- **字形建议**　请附上原字、字重和截图，指出希望调整的笔画或部件。
- **缺字**　请贴出可复制的字或 Unicode 码位，并举一个实际用例。是否收录会结合用例和字形资料来判断。
- **显示或安装问题**　请注明字体版本、操作系统、软件名称，以及能复现问题的一小段文字。

提交前请隐去文稿和截图中的个人信息。

想了解字谱、手册和试排页如何制作，可以看[制版与构建说明](tools/README.md)。这些工具以已发布的字体为输入，仓库暂未提供从原始字稿重建整套字体的流程。

## 来源与许可

舟汐体由 [boatylab](https://github.com/W-Boat) 设计，基于 [Noto Sans CJK SC 2.004](https://github.com/notofonts/noto-cjk) 的字稿调整汉字的笔端、部件与留白。拉丁字母、数字和帆船字形随舟汐体一同设计。感谢 Adobe 与 Google 开放这一系列中文字体。

字体采用 [SIL Open Font License 1.1](OFL.txt)。

- **使用**　个人和企业均可用于商业设计、出版、视频、网站和应用，无需另付授权费。用字体制作的文档、图像和印刷品可自行选择许可。
- **嵌入与分发**　可以嵌入软件或随软件一同分发。分发字体文件时请保留版权声明与许可全文。不得单独出售字体或其中任何组件。
- **修改与衍生**　可以修改字体。分发衍生字体时须继续采用 OFL 1.1。未经明确许可，不得借原作者或版权方的名义为衍生版本背书。

© 2014–2021 Adobe · Boaty Tide & Boaty Tide Latin, 2026
