# 舟汐体 Boaty Tide 3.003 字体源码

`source/masters/` 内的五份 UFOZ 是本版可编辑母稿，包含逐档修改的汉字、假名及横竖排组合。构建读取母稿、同档 TTX 模板和 `source/data/` 下的排版数据。安装依赖后可离线编译，无需旧版工程、外部字源或中间字稿。`VERSION` 按三位小数写入所有桌面和网页字体。发版前需同步更新五份 UFO 的 `versionMajor` 与 `versionMinor`。

## 构建

推荐 Python 3.13 的 64 位环境。本版在 Windows、Python 3.13.5、fontTools 4.61.1、uharfbuzz 0.57.0 下编译。以下命令在仓库根目录执行，保留 Python 断言，不使用 `-O`。

```powershell
python -m pip install -r source/requirements-checks.txt
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B -X utf8 source/build.py --out build --jobs 2
```

`build/TTF` 和 `build/Web` 各得 300、400、500、600、700 五档。`build/Variable` 含由常规档生成的 GRAD 字体。`build/校验/grade.json` 记录墨色构建结果。字体可按 SIL OFL 1.1 再分发，请保留 `OFL.txt`。字表取自 Unicode 的部分保留 `Unicode-LICENSE.txt`。

如果只编译字体，可用 `source/requirements.txt`。检查轮廓、独立重绘数学字形及测试排版需要完整的检查依赖。`--jobs 1` 可以降低并发内存占用。仅试编一档时使用独立输出目录。

```powershell
python -B -X utf8 source/build.py --weights 400 --ttf-only --out regular-test
python -B -X utf8 source/build.py --regular-with-grade --jobs 2 --out grade-test
```

## 取出一个字

```powershell
python -B -X utf8 source/glyph.py export 400 骨 edits/bone-zh.glif
python -B -X utf8 source/glyph.py export 400 '@ja/骨' edits/bone-ja.glif
python -B -X utf8 source/glyph.py export 400 '@ka31F7_309A' edits/small-pu.glif
python -B -X utf8 source/glyph.py export 700 U+2211 edits/sum.glif
```

`export` 不覆盖已有的导出文件。`@ja/字` 根据 `locl` 定位日语字形。组合、竖排和异体也可用 `@glyphNNNNN` 或 `@别名` 访问。少数字形本来就有自己的兼容字符编码，替换时应保留该编码。没有独立日语切换的字直接使用默认字形。

编辑前保留母稿副本。在 1,000 UPM 网格上修改闭合二次曲线，保持原名、原编码及笔画方向，使用整数坐标，先把组件展开。确定修改后执行以下命令回写。回写只影响指定字重。

```powershell
python -B -X utf8 source/glyph.py replace 400 '@ja/骨' edits/bone-ja.glif
```

### 工程结构

- `masters.py` 和 `glyph.py` 读取 UFO 3 压缩包及默认图层的 GLIF。五档必须共享 `public.glyphOrder` 和编码映射。现有 GID 用作非编码字名的一部分，在末尾扩充字序可避免破坏别名和排版引用。
- `build.py` 从 GLIF 重建坐标、字形数、水平度量和编码。TTX 中的部分值是模板占位，实际版本、许可、总数和相应范围在编译时更新。`fontdata.py` 管理版本、元数据及 WOFF2 压缩。
- `locale302.py` 根据各档 GPOS 的特性索引添加锚点，按 `ccmp`、JAN `locl` 及 `vert`、`vrt2` 处理组合和竖排，写入 `cmap` 格式 14 与纵向度量。全角字的纵向原点为 880，步长为 1,000，零宽附标步长为 0。
- `data/layout.json` 中 `alias` 将可读别名映射为实际字名，`uncoded` 为无编码字清单。`ccmp` 的键由两个以空格分开的字名组成。`uvs` 的键是选择符的十进制码位，值为基字码位和目标字名组成的二元组，`null` 表示默认映射。`grade` 标记参与墨色变化的无编码字形及其参考码位。
- `data/anchors-*.json` 保存每档附标与六类基字锚点。`data/jp-index.json` 保存日文汉字和异体对应的日文字源编号。`data/sources.json` 记录上游来源、历史基线和校验值。3.003 从 [3.002 定稿](../releases/v3.002.sha256)继续修订。字源编号与成品的 GID 分开使用。
- `math302.py` 以轮廓构造方式给出 75 个符号。`glyph(400, '∫', 1000)` 返回单个简单二次字形。数学符号的母稿与生成器同步保存，直接修改 GLIF 后如要继续通过逐点比对，应同步更新绘制参数。
- `grade.py` 在常规档上生成 GRAD 双向控制点偏移，保留水平进宽。对原有偏移会产生交叉的汉字，先保留邻近笔画的间隙，再测试其余点能否移动。半角假名保持 500 单位进宽。`geometry.py` 和 `outline.py` 用于检查方向、交叉和重复点。

## 完整回归

在完整构建之后运行。`audit.py` 会生成五个逐字 CSV。所有脚本都应以退出码 0 结束。

```powershell
python -B -X utf8 source/audit.py build --jobs 2
python -B -X utf8 source/audit_layout.py --target build/TTF --report build/校验/layout.json
python -B -X utf8 source/check_japanese.py build
python -B -X utf8 source/check_math.py build
python -B -X utf8 source/gradecheck.py build
python -B -X utf8 source/sweep.py build
```

| 报告 | 核对内容 |
| --- | --- |
| `checks.json`、各字重 CSV | 五套母稿与两种字体格式的字形和进宽，统一汉字字面范围，8,105 字默认及简体中文横竖排，OpenType Sanitizer、两种精度的交叉检测、11 档字号的灰度墨量及五档增重顺序 |
| `layout.json` | 字距、标点、附标、字形组合、语言特性与原有 `ss01` 的触发边界 |
| `japanese.json` | 逐文件核实 JIS、CP932、日文常用字、人名用字、假名、组合、默认文种、JAN、竖排及全部变体序列。网页字体先由 OTS 解码 |
| `math.json` | 用绘制程序重建五档 375 份符号轮廓并与成品逐点比对 |
| `gradecheck.json` | 默认稿、静态与可变字宽、七个 GRAD 位置的 24 px 实排与栅格化 |
| `grade-intermediate.json` | 逐个变化字形检查 GRAD 为 ±7.5、±15、±22.5、±30 时的轮廓，并利用对称线性位移校验全轴矢量墨量递增 |

### 字表来源和范围

`data/standards.json` 保存按字符或序列去重后的用例。JIS X 0201 含空格、日元符号、上划线与半角片假名。X 0208 和 X 0212 通过 `euc_jp` 严格解码。X 0213:2004 通过 `euc_jis_2004` 严格解码，第二面取第 1、3、4、5、8、12、13、14、15、78 至 94 区。CP932 去除控制字符及用户造字区。Unihan 17.0 的 `kJoyoKanji`、`kJinmeiyoKanji` 取带年份的正向记录。`data/kana17.json` 来自 Unicode 17.0 `Scripts.txt` 中 Hiragana 与 Katakana 两个脚本属性。

日文以这些标准字集、补充区段及 14,787 个指定变体序列为限。其他字库的私用造字、所有姓名写法和全部 Unicode 表意文字不在承诺范围内。试排时显式设置语言和书写方向。半角假名保留横排字形。
