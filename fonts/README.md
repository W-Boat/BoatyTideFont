# 舟汐体的安装与排版

## 桌面

升级前请关闭排版软件并停用旧版舟汐体。解压 [TTF 安装包](../downloads/BoatyTide-TTF.zip)，在 Windows 上选中五个文件后右键安装，在 macOS 上用「字体册」添加。重新打开排版软件，搜索「舟汐体」或 Boaty Tide。只显示常规和粗体的软件可能把 Light、Medium、SemiBold 各列为独立家族。

新旧版同名。此前在装有 3.001 的中文 Windows 上测试，GDI 按英文名选字、LibreOffice 导出内嵌字体的 Word 校样，都取到了旧版字形。升级后请先检查字体属性中的版本号是否为 3.003，再打开文档。需要核对印样时，可直接查看[内嵌字体的 PDF](../specimens/Ferry.pdf)。

| 字重 | 名称 | 桌面 | 网页 |
| --- | --- | --- | --- |
| 300 | 细体 Light | [TTF](ttf/BoatyTide-Light.ttf) | [WOFF2](web/BoatyTide-Light.woff2) |
| 400 | 常规 Regular | [TTF](ttf/BoatyTide-Regular.ttf) | [WOFF2](web/BoatyTide-Regular.woff2) |
| 500 | 中等 Medium | [TTF](ttf/BoatyTide-Medium.ttf) | [WOFF2](web/BoatyTide-Medium.woff2) |
| 600 | 半粗 SemiBold | [TTF](ttf/BoatyTide-SemiBold.ttf) | [WOFF2](web/BoatyTide-SemiBold.woff2) |
| 700 | 粗体 Bold | [TTF](ttf/BoatyTide-Bold.ttf) | [WOFF2](web/BoatyTide-Bold.woff2) |

## 网页

把网页字体包中的 `web` 目录放到页面旁边，保留 [text.css](web/text.css) 与五款字体的相对位置。浏览器按页面实际使用的字重请求文件。

```html
<link rel="stylesheet" href="web/text.css">
<article class="boaty-text" lang="zh-CN">
  <h1 class="boaty-title">雨后的第一班船</h1>
  <p>早晨七点，码头的石阶还湿着。</p>
  <p>海边的咖啡店　<span lang="ja">海辺の喫茶店</span></p>
  <p lang="ja" style="writing-mode: vertical-rl">「コーヒーを、もう一杯。」</p>
  <p class="boaty-sail" lang="en">boatylab</p>
</article>
```

也可以把 `font-family` 设为 `"Boaty Tide", sans-serif`，按需指定 `font-weight`。手机上的长文可先试 18 px 正文、400 字重和 1.75 倍行距。与附标较高的字母混排时，可适当放宽行距。

## 日语与异体字

选中「骨直漢令葛海辻刃」，将文字语言从简体中文改成日语。在支持 OpenType `locl` 的软件中，可以观察到「海」右下方的点画和「辻」的走之旁发生变化。网页上用 `lang="ja"` 标明日文。输入法和软件界面语言都不能保证改变段落语言。

本版为 8,762 个码位提供日语替换，收录 14,787 个变体序列。同一字的部分序列共用轮廓，也有部分字在两种语言下都用日文字形，如「㐂」「﨑」「𰻞」。姓名用字请保留原始字符和紧随其后的选择符。软件自动规范化文本时，可能把「神」改成「神」。

在 [查字页](https://w-boat.github.io/BoatyTideFont/glyphs/) 分别输入 `U+845B U+E0100` 和 `U+845B U+E0101`，可以看到「葛」的两种写法。Windows 上用 Qt 6.10.2 的 `QTextLayout` 实测，两组序列都显示为默认的「葛」。在这类应用里排姓名时，请对照查字页检查最终输出。

竖排请用软件的竖排功能，并优先用全角假名。半角假名保留横排字形。「！？：；」各自带 `U+FE00` 或 `U+FE01` 时，横排位置有别，竖排合用同一形。交付姓名、门牌或日文印件前，请核对导出 PDF 中的实际写法。

## 墨色

[可变 TTF](grade/BoatyTide-Grade.ttf) 和 [可变 WOFF2](grade/BoatyTide-Grade.woff2) 提供 `GRAD` 轴，范围为 −30 至 +30。它以 400 常规为基准，调节时字宽保持不变。33,740 个字形随轴变化，其余 2,027 个字形保留原轮廓。《通用规范汉字表》全部 8,105 字均可调节墨色。需要五档标题与正文字重时，请选用上表中的静态字体。

```html
<link rel="stylesheet" href="grade/grade.css">
<p class="boaty-grade" style="--boaty-grade: -12">潮水漫上石阶。</p>
```

网页样式表使用独立的 `Boaty Tide Grade` 名称。请将两款字体放在样式表旁边。Chromium 和 Firefox 优先读取 12.28 MB 的 WOFF2。为兼容不同版本的 WebKit，样式表为它直接提供 46.72 MB 的同版 TTF。离线试排也使用可变 TTF。桌面上建议将可变墨色版和静态常规版分开使用，以免排版软件混淆同名字体。

## 排版功能

| 功能 | 试排文字 | 观察位置 |
| --- | --- | --- |
| `calt` 上下文替换 | `07:35`、`A:B` | 两个半角数字之间的冒号移到数字中部，字宽保持不变 |
| `kern` 字偶距 | `「潮汐」《听海》` | 后引号和前书名号之间的空白收紧 |
| `locl` 局部字形 | `“ ” ‘ ’ · …` | 在汉字与西文环境中分别用全宽和比例宽度，随软件的文字分段而变化 |
| `ccmp`、`mark`、`mkmk` 组合与定位 | `ǖ ǘ ǚ ǜ`、`q̈́` | 可用预组字形，也能把组合附标定位到基字或前一个附标上 |
| `ss01` 样式集 01 | `boatylab`、`boatylabs` | 第一个独立单词中的首个 `a` 变成帆船，第二个单词保持原样 |

同一字重下，十个数字等宽，适合排时刻表和价目单。舟汐体为 39 种附标提供了定位锚点。实际效果取决于软件的 OpenType 设置。行内可用 ∼、≒、∑、∫ 等数学符号。需要按公式高度伸展的括号、根号时，请在公式编辑器中选择带有 OpenType MATH 表的数学字体。

帆船替换需手动开启样式集 01。网页上可搭配 `boaty-text` 和 `boaty-sail`。字标和相邻字母被软件切成不同的排版段时，词界判断可能受影响。单独使用帆船时，可输入私用区字符 [U+E000](https://w-boat.github.io/BoatyTideFont/glyphs/#U+E000) 并指定舟汐体。

本版只收录部分国际音标。遇到连续叠放的上标或下标，尤其是带下伸笔画的字母，请预留行距，并检查固定行高下的显示和打印效果。

## 查字

浏览器可能借用其他字体显示缺字。将原文粘进[试排页](https://w-boat.github.io/BoatyTideFont/#try)，可按舟汐体的码位表定位缺字。在[查字页](https://w-boat.github.io/BoatyTideFont/glyphs/)输入 `U+6C50`、`U+0041–005A` 或 `name:comma`，可以查看单字进宽和五档字形。

分发字体时请随附 [OFL 1.1 许可与版权声明](../OFL.txt)和 [Unicode 许可](../Unicode-LICENSE.txt)。
