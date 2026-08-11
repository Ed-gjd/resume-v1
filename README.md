# 简历生成器 #27

HTML → PDF 服务端渲染管线（weasyprint），预览导出同一模板。

## 功能

- 简历信息维护
- 双格式导出
- 多模板
- 版本留档

## 核心设计

- weasyprint 纯 Python HTML/CSS→PDF；预览与导出共用同一模板→所见即所得
- 双格式导出：PDF（投递）+ Markdown（投 ATS 系统）
- 主从表：resume 主表 + experiences/educations/projects 三从表 + skills JSON 列
- 复制版本=深拷贝主表+级联三从表；2 套模板切 CSS

## 技术栈

- 后端：Python FastAPI + SQLite
- 前端：React 19 + Vite + Tailwind v4
- 部署：Docker Compose（web + nginx 双容器）

## 演示

- 线上（VM）：http://192.168.169.133:8092/

## 本地运行

```bash
.venv/bin/python -m uvicorn main:app --app-dir projects/resume-v1 --port 8092
cd projects/resume-v1/frontend && npm install && npm run dev   # http://localhost:5185
```

## 验收

- 本地 20/20 ALL GREEN → 线上 14/14 ALL GREEN（PDF 中文提取成功）
