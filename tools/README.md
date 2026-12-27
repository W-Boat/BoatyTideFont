# 字样与站点制作

这是一套静态页面。可直接打开仓库根目录的 `index.html`。部署到 GitHub Pages 时，选择 `main` 分支和根目录 `/` 即可，仓库中的 `.nojekyll` 用于保留静态文件。站点采用相对路径，适配 `/BoatyTideFont/` 项目路径。项目不设置独立的 `CNAME`。

以下工具用仓库已有的正式字体制作页面、字形索引、印刷手册与下载包。网页访问和离线翻阅都无需安装 Python。若需重新制版，可在仓库根目录用 Python 3.13 运行以下命令。

```sh
python -m pip install -r tools/requirements.txt
python -m playwright install chromium
python tools/catalog/build.py
python tools/book/build.py
python tools/book/check.py
python tools/site/lettering.py
python tools/site/covers.py
python tools/site/package.py
```

- `catalog` 从五份 TTF 读取 Unicode 映射、进宽和未编码字形。`standard.txt` 是供检索用的《通用规范汉字表》字符清单。
- `book` 包含 24 页手册的排印源稿和阅读器模板。印刷版和在线版使用相同的轮廓与测量数据。阅读器交互、窄屏排版和纸页样式分别维护在 `manual` 内的 JS 与 CSS 中。
- `site` 生成标题轮廓、界面字体子集、缺字索引、蓝帆图标和仓库字样。打包程序会重读每个压缩包并核对其中的文件。

`assets` 和 `manual` 里的字体子集只供本站界面及手册使用。项目嵌入请取用 [fonts](../fonts/) 中的完整字体，随附 [许可全文](../OFL.txt)。
