[![舟汐体 Boaty Tide，海面上一叶帆迎着落日](assets/cover.png)](https://w-boat.github.io/BoatyTideFont/)

<p align="center">
  <a href="https://github.com/W-Boat/BoatyTideFont/releases/tag/v3.002"><img alt="当前版本 v3.002" src="https://raw.githubusercontent.com/W-Boat/BoatyTideFont/v3.002/tools/site/badges/version.svg"></a>
  <a href="OFL.txt"><img alt="字体许可 OFL 1.1" src="tools/site/badges/license.svg"></a>
  <a href="#收字范围"><img alt="收录 21,876 个汉字" src="https://raw.githubusercontent.com/W-Boat/BoatyTideFont/v3.002/tools/site/badges/han.svg"></a>
  <a href="https://w-boat.github.io/BoatyTideFont/"><img alt="官网可用状态" src="https://img.shields.io/website?url=https%3A%2F%2Fw-boat.github.io%2FBoatyTideFont%2F&amp;label=%E5%AE%98%E7%BD%91&amp;up_message=%E5%9C%A8%E7%BA%BF&amp;down_message=%E7%A6%BB%E7%BA%BF&amp;style=flat&amp;labelColor=0a1c41&amp;up_color=174dec&amp;down_color=53647d"></a>
</p>

<p align="center">
  <a href="#下载与安装"><picture><source media="(max-width: 460px)" srcset="tools/site/buttons/download-small.svg"><img alt="下载字体" src="tools/site/buttons/download.svg"></picture></a>
  <a href="https://w-boat.github.io/BoatyTideFont/#try"><picture><source media="(max-width: 460px)" srcset="tools/site/buttons/try-small.svg"><img alt="在线试排" src="tools/site/buttons/try.svg"></picture></a>
  <a href="https://w-boat.github.io/BoatyTideFont/glyphs/"><picture><source media="(max-width: 460px)" srcset="tools/site/buttons/glyphs-small.svg"><img alt="查字" src="tools/site/buttons/glyphs.svg"></picture></a>
  <a href="https://w-boat.github.io/BoatyTideFont/manual/"><picture><source media="(max-width: 460px)" srcset="tools/site/buttons/manual-small.svg"><img alt="设计手册" src="tools/site/buttons/manual.svg"></picture></a>
</p>

**舟汐体**（Boaty Tide）是一款笔端微圆的开源中文黑体，有五档字重和可变墨色版，可免费商用。

<p align="center">
  <picture>
    <source media="(max-width: 590px), (min-width: 768px) and (max-width: 854px)" srcset="specimens/Caisangzi-small.svg">
    <img src="specimens/Caisangzi.svg" alt="北宋欧阳修《采桑子·轻舟短棹西湖好》　轻舟短棹西湖好，绿水逶迤。芳草长堤，隐隐笙歌处处随。　无风水面琉璃滑，不觉船移。微动涟漪，惊起沙禽掠岸飞。">
  </picture>
</p>

这是一款为我个人的创作而设计的字体。<br>
我希望它拥有像潮汐一般的呼吸感，像涟漪一样的灵动感，以及像小舟一样的俏皮感。

「舟」中间的一横向两边伸出，笔端收成圆角。「汐」的三点水顺势向下，末笔轻轻往上一提。再看词里的「涟漪」，到了「漪」字，这一提便收得短些，给右边的「猗」留出空隙。

## 下载与安装

当前字体版本为 **3.002**。日常排版选桌面字体包即可。升级前请先停用旧版。

| 用途 | 文件 | 内容 |
| --- | --- | --- |
| 桌面排版 | [下载 TTF](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-TTF.zip) | 五款静态字体 |
| 网页嵌入 | [下载 WOFF2](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Web.zip) | 五种字重及 CSS 样式表 |
| 微调墨色 | [下载墨色版](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Grade.zip) | 常规字重的可变 TTF、WOFF2 及 CSS 样式表 |
| 离线试读 | [下载离线版](https://w-boat.github.io/BoatyTideFont/downloads/BoatyTide-Offline.zip) | 完整解压后打开 `index.html`，即可试排、查字和翻阅手册 |

解压桌面包后，在 Windows 上选中五个 TTF 文件，右键选择「安装」。在 macOS 上用「字体册」添加。使用 fontconfig 的 Linux 桌面可将字体放入 `~/.local/share/fonts/`，再运行 `fc-cache -f`。

重新打开排版软件，搜索 **舟汐体** 或 **Boaty Tide**。部分软件会单独列出细体、中等和半粗。可变墨色版和静态常规版共用家族名，桌面上建议择一安装。

[按字重单独下载](fonts/README.md#桌面) · [网页嵌入示例](fonts/README.md#网页) · [版本与校验值](https://github.com/W-Boat/BoatyTideFont/releases)

## 同一片海，两种写法

[![同一个「海」，简体中文用两点，日语用一竖](releases/v3.002/tide.png)](https://github.com/W-Boat/BoatyTideFont/releases/tag/v3.002)

在[试排页](https://w-boat.github.io/BoatyTideFont/#try)输入「海」，把语言切到日语。右下方的两点会连成一竖，复制出来仍是同一个「海」。排日文网页时给相应段落加上 `lang="ja"`，就可以在同一行里分别选用中文和日文字形。

这一版还给「常」的两点和「真」的撇捺留出了空隙，调整了 1,475 个汉字，重绘 73 个行内数学符号，新增 ∼ 和 ≒。查看[更新图示](releases/v3.002.md)或[十二页校样](releases/v3.002.pdf)。

## 字重与墨色

[![一叶舟，千里月。由上至下为 300 细体、400 常规、500 中等、600 半粗、700 粗体。](assets/weights.png)](https://w-boat.github.io/BoatyTideFont/#weights)

排一页书，可以用 400 常规排正文，500 中等标出段内的关键词，600 半粗排小标题。扉页上的一句引文，试试 300 细体。封面上只留几个大字时，可以用 700 粗体。

深底上的白字有时会显得稍粗。在[墨色试排](https://w-boat.github.io/BoatyTideFont/#grade)里把滑杆往左移一点，笔画就会变轻，字宽保持不变。墨色轴 `GRAD` 的范围为 −30 至 +30，0 对应 400 常规。

## 收字范围

舟汐体以简体中文为默认字形，支持日文横排与竖排。每档字重收录 **25,517 个 Unicode 码位**，其中有 **21,876 个汉字**，覆盖[《通用规范汉字表》](tools/catalog/standard.txt)全部 8,105 字和 GB 2312 的 6,763 个汉字。

这些汉字里，有 20,992 字来自统一汉字基本区，另有 884 字选自[扩展 A 至 G 区](https://w-boat.github.io/BoatyTideFont/manual/#extensions)。此外还收录了 421 个兼容汉字、214 个康熙部首、拉丁字母及扩展、希腊字母、西里尔字母、假名、注音符号和常用标点。

排人名、地名时，可以把整段文字粘进[试排页](https://w-boat.github.io/BoatyTideFont/#try)。点选缺字，就能回到它在原文中的位置。要细看一个字，可以在[查字页](https://w-boat.github.io/BoatyTideFont/glyphs/)输入文字或码位，比如 [U+6C50](https://w-boat.github.io/BoatyTideFont/glyphs/#U+6C50)。

[下载 500 页全字谱](https://w-boat.github.io/BoatyTideFont/specimens/Atlas.pdf) · [查看多语种字样](https://w-boat.github.io/BoatyTideFont/manual/#scripts) · [日语和异体字用法](fonts/README.md#日语与异体字)

## 排版细节

排一张渡轮时刻表，`07:35` 和 `11:00` 可以上下对齐。同一字重下，十个数字等宽，夹在数字之间的半角冒号会稍稍上移，落在数字的中部。

拉丁字母取形于 boatylab 的字标。小写 `a` 是单层结构，`b` 和 `o` 的弧线接近正圆。字标里还藏着[一叶帆](https://w-boat.github.io/BoatyTideFont/manual/#sail)。选中独立单词 `boatylab`，开启样式集 01（`ss01`），第一个 `a` 就会变成帆船，复制出来仍是原文。

[查看数字、标点与组合附标的排版示例](fonts/README.md#排版功能)

## 纸上字样

在 [24 页设计手册](https://w-boat.github.io/BoatyTideFont/manual/)里，可以沿着同一条竖线，量一量五种字重的「舟」各留下多少空白。翻到后半册，还有[海湾渡轮的船票](https://w-boat.github.io/BoatyTideFont/manual/#boarding)、[早班船上的见闻](https://w-boat.github.io/BoatyTideFont/manual/#reading)和[鱼市的价目单](https://w-boat.github.io/BoatyTideFont/manual/#market)。

[![手册内页，舟和汐的笔画、字面宽度和留白](manual/inside.webp)](https://w-boat.github.io/BoatyTideFont/manual/#skeleton)

[手册 PDF](https://w-boat.github.io/BoatyTideFont/manual/BoatyTide.pdf) · [《雨后的第一班船》A4 印样](specimens/Ferry.pdf) · [可编辑校样](https://w-boat.github.io/BoatyTideFont/specimens/Ferry.docx) · [小䴙䴘明信片](specimens/Postcard.pdf)

打印可选用嵌入字体的 PDF，按实际大小输出。编辑 Word 校样前建议先安装桌面字体，部分软件会忽略文档中的嵌入字体。

## 反馈与参与

欢迎在 [GitHub Issues](https://github.com/W-Boat/BoatyTideFont/issues) 提交字形建议、缺字用例和使用问题。可以先搜索同一个字，已有讨论时直接补充用例。

- **字形建议**　请附上原字、字重和截图，指出希望调整的笔画或部件。
- **缺字**　请贴出可复制的字或 Unicode 码位，并举一个实际用例。是否收录会结合用例和字形资料来判断。
- **显示或安装问题**　请注明字体版本、操作系统、软件名称，以及能复现问题的一小段文字。

提交前请隐去文稿和截图中的个人信息。

五档[字体源稿](source/)各自保存为可编辑的 UFO 文件，排版规则保存在配套的 OpenType 表中。修改字形、编译字体可查阅[字稿说明](source/README.md)，整套字谱、手册和下载包的制作方法见[制版与发布](tools/README.md)。

## 来源与许可

舟汐体由 [boatylab](https://github.com/W-Boat) 设计，基于 [Noto Sans CJK SC 和 JP 2.004](https://github.com/notofonts/noto-cjk/tree/Sans2.004) 调整汉字的笔端、部件与留白。部分音标和历史假名分别取自 [Noto Sans 2.015](https://github.com/notofonts/latin-greek-cyrillic) 和 [Noto Serif Hentaigana 1.000](https://github.com/notofonts/hentaigana)。[字源记录](source/data/sources.json)列出了版本依据和文件校验值。

字体、字稿和字体构建脚本采用 [SIL Open Font License 1.1](OFL.txt)。Unicode 字表数据适用 [Unicode 许可](Unicode-LICENSE.txt)。

- **使用**　个人和企业均可用于商业设计、出版、视频、网站和应用，无需另付授权费。用字体制作的文档、图像和印刷品可自行选择许可。
- **嵌入与分发**　可以嵌入软件或随软件一同分发。分发字体文件时请保留版权声明与许可全文。不得单独出售字体或其中任何组件。
- **修改与衍生**　可以修改字体。分发衍生字体时须继续采用 OFL 1.1。未经明确许可，不得借原作者或版权方的名义为衍生版本背书。

© 2014–2021 Adobe · © 2022–2023 The Noto Project Authors · Boaty Tide & Boaty Tide Latin, 2026
