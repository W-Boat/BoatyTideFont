# 舟汐体的安装与排版

## 桌面

将 [TTF 安装包](../downloads/BoatyTide-TTF.zip) 解压后安装。Windows 可选中五个文件后右键安装，macOS 可在「字体册」中添加。安装完成后，重新打开排版软件，搜索「舟汐体」或 Boaty Tide。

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
  <p class="boaty-sail" lang="en">boatylab</p>
</article>
```

也可以把 `font-family` 设为 `"Boaty Tide", sans-serif`，按需指定 `font-weight`。手机上的长文可先试 18 px 正文、400 字重和 1.75 倍行距。与附标较高的字母混排时，可适当放宽行距。

## 墨色

[可变 TTF](grade/BoatyTide-Grade.ttf) 和 [可变 WOFF2](grade/BoatyTide-Grade.woff2) 提供 `GRAD` 轴，范围为 −30 至 +30。它以 400 常规为基准，调节时字宽保持不变。21,495 个字形随轴变化，其余 1,857 个字形保留原轮廓。这一轴只调节墨色。需要五档标题与正文字重时，请选用上表中的静态字体。

```html
<link rel="stylesheet" href="grade/grade.css">
<p class="boaty-grade" style="--boaty-grade: -12">潮水漫上石阶。</p>
```

网页样式表使用独立的 `Boaty Tide Grade` 名称。桌面上建议将可变墨色版和静态常规版分开使用，以免排版软件混淆同名字体。

## 排版功能

| 功能 | 试排文字 | 观察位置 |
| --- | --- | --- |
| `calt` 上下文替换 | `07:35`、`A:B` | 两个半角数字之间的冒号移到数字中部，字宽保持不变 |
| `kern` 字偶距 | `「潮汐」《听海》` | 后引号和前书名号之间的空白收紧 |
| `locl` 局部字形 | `“ ” ‘ ’ · …` | 在汉字与西文环境中分别用全宽和比例宽度，随软件的文字分段而变化 |
| `ccmp`、`mark`、`mkmk` 组合与定位 | `ǖ ǘ ǚ ǜ`、`q̈́` | 可用预组字形，也能把组合附标定位到基字或前一个附标上 |
| `ss01` 样式集 01 | `boatylab`、`boatylabs` | 第一个独立单词中的首个 `a` 变成帆船，第二个单词保持原样 |

常用排版功能由软件自动调用。帆船替换需手动开启样式集 01。网页上可搭配 `boaty-text` 和 `boaty-sail`，也可直接输入私用区字符 `U+E000`，显示时须指定舟汐体。

**数字等宽适合排时刻表。** 同一字重下，每个数字占宽相同。`i` 与 `W` 的宽度不同，英文字母无法按代码列对齐。目前没有独立的等宽版、Nerd Fonts 图标集或编程连字。中文竖排所需的竖向度量和自动标点替换也尚未提供。

**核对缺字时，请查看原文。** 浏览器可能自动借用其他字体显示尚未收录的字。将原文粘进[试排页](https://w-boat.github.io/BoatyTideFont/#try)，可按舟汐体自身的码位表定位缺字。要查单字进宽或五档字形，可在[查字页](https://w-boat.github.io/BoatyTideFont/glyphs/)输入 `U+6C50`、`U+0041–005A` 或 `name:comma`。

分发字体时请随附 [OFL 1.1 许可与版权声明](../OFL.txt)。
