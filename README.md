# 一简 Resumake

AI 驱动的一页简历生成器。通过对话收集信息，智能优化内容，生成严格一页的 PDF 简历。

## 快速开始

### 1. 构建 Docker 镜像

```bash
docker compose build
```

### 2. 准备简历数据

将 `resume.json` 放入 `input/` 目录（数据结构参考 `openspec/specs/data-model.md`）。

### 3. 生成 PDF

```bash
# 生成 PDF（含一页适配）
docker compose run --rm resumake -i /app/input/resume.json -o /app/output

# 仅生成 HTML 预览
docker compose run --rm resumake -i /app/input/resume.json -o /app/output --html-only
```

输出文件在 `output/` 目录下：
- `resume.json` — 最终数据（可能自动调整了排版档位）
- `resume.html` — HTML 预览
- `resume.pdf` — 最终 PDF

## 技术栈

- **Python 3.11** + Pydantic 数据校验
- **Jinja2** HTML 模板渲染
- **WeasyPrint** HTML → PDF
- **Docker** 封装系统依赖（Cairo, Pango, Noto Sans CJK）

## 一页保障

三层混合策略：

1. **AI 层** — 内容数量约束（最多 3 段工作经历，每段最多 3 条 bullet）
2. **CSS 弹性** — 三档排版密度自动切换（comfortable → standard → compact）
3. **渲染验证** — WeasyPrint 渲染后检查页数，超出自动压缩重试

## 项目结构

```
src/
├── models/resume.py        # Pydantic 数据模型
├── generator/
│   ├── renderer.py          # Jinja2 → HTML
│   ├── pdf_generator.py     # WeasyPrint → PDF
│   └── page_fitter.py       # 一页适配循环
├── templates/classic/       # 经典模板
│   ├── template.html
│   └── style.css
└── generate.py              # CLI 入口
```

## 设计文档

- [架构设计](openspec/specs/architecture.md)
- [数据模型](openspec/specs/data-model.md)```