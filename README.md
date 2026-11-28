# 《元海经 · 八角楼存本》

一部原创虚构宗教文学。故事设于洪水之后的海城，以八卷、四十一章，书写慈爱、失落、共同生活、技术与责任。

## 阅读

直接打开仓库根目录的 [`index.html`](index.html) 即可阅读。阅读页为单文件，不需安装服务或外部运行依赖，支持目录跳转、检索、主题和字号调整。

## 源稿与重建

Markdown 源稿位于 [`manuscript/`](manuscript/)，阅读页由 [`tools/build_scripture.py`](tools/build_scripture.py) 生成。需要 Python 3：

```bash
python tools/build_scripture.py
python tools/build_scripture.py --check
```

## 许可

除另有说明外，本仓库中的文学文本、阅读页和构建脚本均以 MIT License 授权，详见 [`LICENSE`](LICENSE)。
