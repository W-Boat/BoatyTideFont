# 从字稿构建舟汐体

在仓库根目录使用 64 位 Python 3.13。以下命令适用于已激活的虚拟环境，默认构建目标为 Ubuntu 24.04 x86-64 和 Windows x64。

```sh
python -m pip install -r source/requirements.txt
python -B source/build.py --jobs 2 --out build
```

装好依赖后可离线编译。构建输入只有本目录的脚本和[五档母稿](masters/)、根目录的 [VERSION](../VERSION) 和 [OFL.txt](../OFL.txt)，以及与查字页共用的[规范字清单](../tools/catalog/standard.txt)。从干净检出即可生成字体，无需安装舟汐体、下载旧版或读取仓库中供网页使用的成品。

| 输出目录 | 内容 |
| --- | --- |
| `build/TTF/` | Light 300、Regular 400、Medium 500、SemiBold 600、Bold 700 五个静态字重 |
| `build/Web/` | 各静态字重的 WOFF2 |
| `build/Variable/` | `BoatyTide-Grade.ttf` 和 `BoatyTide-Grade.woff2` |
| `build/校验/` | `grade.json` 中的可变字形统计、墨量变化与文件摘要，另可生成下文的检查报告 |

构建会把许可复制到输出目录。`--jobs` 限制同时运行的进程数，内存紧张时用 `--jobs 1`。常规档 TTF 完成后，程序就可以并行计算 GRAD 和编译其他字重。脚本不会清空输出目录，测试单个字重时建议使用另一目录。

```sh
python -B source/build.py --weights 400 --ttf-only --out build/test
```

`--weights` 后可列多个字重，此时只构建选定的静态字体。`--ttf-only` 跳过 WOFF2。保留 Python 的断言，运行时不要使用 `-O`。

只修改常规档并需要检查墨色时，可运行 `python -B source/build.py --regular-with-grade --jobs 4 --out build/regular`。常规 TTF 编好后，一个进程负责压缩网页字体，其余进程分批计算 GRAD，按码位顺序合并结果。该模式与 `--weights` 互斥。

## 修改一个字

以常规档的「舟」为例，先导出标准 GLIF 2 文本。最后一项是待创建的文件，已有同名文件时导出会停止。

```sh
python -B source/glyph.py export 400 U+821F build/zhou.glif
```

编辑轮廓或前进宽度后，用下列命令写回这一档的母稿并单独编译。也可把 `U+821F` 换成单个汉字。`replace` 会验证字形名和码位，重新打包、回读后才替换原 UFOZ。它会修改受版本控制的文件，建议先保存其他未提交的修改。

```sh
python -B source/glyph.py replace 400 U+821F build/zhou.glif
python -B source/build.py --weights 400 --out build/test
```

也可用支持 UFO 3 的编辑器打开 UFOZ，或用 ZIP 工具解出其中的 `.ufo` 目录。重新打包时保留单个 `.ufo` 根目录和默认图层。每方 1,000 单位，基线为纵坐标零点，向上为正。当前编译器接受整数坐标、闭合轮廓、直线和二次曲线。导入前将组件分解、三次曲线转为二次曲线，保留曲线起点与点序。汉字前进宽度为 1,000。

## 母稿和排版表

每个字重都有一份完整的 `.ufoz` 和一份同名 `.ttx`。当前每档有 23,360 个码位和 23,368 个字形，其中 8 个未编码字形包括缺字框与替代字形。U+4E00 至 U+9FFF 共 20,992 个基本汉字全部入稿，包括末段 U+9FF0 至 U+9FFF。另有 273 个扩展区汉字。

- UFOZ 中的 `glyphs/contents.plist` 把字形名映射到各自的 GLIF。`<unicode>` 决定码位，`<advance>` 决定字宽，`<outline>` 保存轮廓。编译时根据轮廓的最小横坐标生成左边距，空白字形的左边距为零。
- `lib.plist` 中的 `public.glyphOrder` 决定字形索引。扩充字库时须同步五档的字形名、码位与顺序，保持 `.notdef` 在首位。每个编码字符各占一个字形，未编码替代字形不写 `<unicode>`。
- TTX 保存各字重的 GDEF、GPOS、GSUB、名称和度量等表。修改字偶距、附标定位或上下文替换时编辑对应的 TTX。构建时从 GLIF 重建 `glyf`、`loca`、`hmtx` 和 `cmap`，用 HarfBuzz 统一排版表的二进制布局。字体时间戳取自 TTX。
- [grade.py](grade.py) 从本轮生成的 Regular 计算双向轮廓位移。GRAD 的范围为 −30 至 +30，默认值为 0，全部前进宽度保持不变。遇到过密的间隙或轮廓相交时，程序缩小位移或保留原形。静态五档各自独立，不要求轮廓相互兼容。

版本号只改根目录的 [VERSION](../VERSION)，使用整数部分和三位小数。UFOZ 省略可选版本号。TTX 中的 `fontRevision` 零值在编译时覆盖，程序同时生成静态和可变字体的 `name` ID 3、5、说明及许可。`head.fontRevision` 为 16.16 定点数，回读值可能有约十万分之一的舍入差。

## 完整复核

先生成全部 12 份字体，再安装[检查依赖](requirements-checks.txt)。以下检查只读取母稿和生成的字体，耗时较长，可按需分别执行。

```sh
python -m pip install -r source/requirements-checks.txt
python -B source/audit.py build --jobs 2
python -B source/audit_layout.py --target build/TTF --report build/校验/layout.json
python -B source/gradecheck.py build
python -B source/sweep.py build
```

1. [静态字体检查](audit.py) 用 OpenType Sanitizer 回读双格式，逐字比较 GLIF、TTF 和 WOFF2 的轮廓、宽度及码位，检查原尺寸和 64 倍坐标下的轮廓相交，并用 FreeType 在 11 个字号栅格化。五档一起运行时还会核对墨量顺序。单独复核一档可用 `python -B source/audit.py build/test --jobs 1 --weights 400`。
2. [排版检查](audit_layout.py) 和 [probe.py](probe.py) 用 HarfBuzz 实排字母、标点和附标组合，检查字距、局部字形及 `ss01` 的帆船替换。
3. [墨色检查](gradecheck.py) 核对常规档和 GRAD 默认轮廓，对七个轴值逐字检查字宽和栅格墨量。[中间值检查](sweep.py) 另在六个轴值抽查插值轮廓相交。

## 来源与许可

五档 UFO 母稿保留舟汐体定稿的二次曲线点序、字宽和映射，新增十六字已直接绘入各档。舟汐体的基础字形源自 [Noto Sans CJK SC 2.004](https://github.com/notofonts/noto-cjk)，包含舟汐体的轮廓修改、补绘及 Boaty Tide Latin。版权声明和 SIL Open Font License 1.1 全文见 [OFL.txt](../OFL.txt)。重新分发时请保留声明与许可。

收字核对依据[《通用规范汉字表》转录本](https://zh.wikisource.org/wiki/通用规范汉字表)的 0001 至 8105 号。仓库中的共用清单按码位排列，仅用于核对字符是否收齐。字表覆盖不代表官方认证。
