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

## 数字与字标

同一字重下数字等宽，数字之间的半角冒号在 `calt` 启用时自动居中。`kern` 可收紧部分相邻的标点。开启 `ss01` 时，独立单词 `boatylab` 的首个 `a` 会换成帆船。也可以直接使用私用区字符 `U+E000`，显示时须指定舟汐体。

分发字体时请随附 [OFL 1.1 许可与版权声明](../OFL.txt)。
