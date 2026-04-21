# 法规标准知识库

一个基于 Markdown 和 Wikilink 的法律法规知识管理系统。

## 项目简介

本项目用于整理和管理安全生产、环境保护、机械安全等领域的法规标准，采用分层架构组织知识：

- **Layer 1 - Raw**: 原始资料（法律法规原文）
- **Layer 2 - Wiki**: 结构化知识（条款解读、概念卡片）
- **Layer 3 - Outputs**: 查询输出和知识合成

## 目录结构

```
.
├── raw/                    # 原始资料层
│   └── laws/              # 法律法规文本
├── scripts/               # 辅助工具脚本
│   └── lint.py           # 知识库质量检查工具
├── wiki/                  # 核心知识层
│   ├── articles/         # 条款页面
│   ├── concepts/         # 概念卡片
│   ├── sources/          # 已处理来源
│   ├── archive/          # 归档版本
│   └── templates/        # 页面模板
├── .gitignore
├── LICENSE
├── PROJECT_GUIDE.md      # 项目结构指南
└── README.md
```

## 核心特性

### 术语-条款双层架构
针对标准中的术语定义，建立双层引用关系：

- **术语页面** (`wiki/concepts/术语_*.md`): 整合多标准定义
- **条款页面** (`wiki/articles/标准名_编号.md`): 保留原文上下文

### 版本管理
- **当前版本**: 最新编译的内容，可编辑更新
- **归档版本**: `wiki/archive/vYYYY-MM-DD/`，历史快照只读

## 使用方法

### 依赖
```bash
pip install pyyaml
```

### 运行检查
```bash
python scripts/lint.py
```

## 文件命名规范

| 类型 | 命名格式 | 示例 |
|------|---------|------|
| 概念（中文） | `术语_{中文名}.md` | `术语_安全帽.md` |
| 概念（英文） | `{slug}.md` | `hazardous-waste.md` |
| 条款 | `{标准名}_{编号}.md` | `GB 2811-2019 头部防护 安全帽_3.1.md` |

## 许可证

[MIT License](LICENSE)

## 免责声明

本项目仅供学习研究使用。收录的法律法规文本来源于公开的政府文件，版权归原作者所有。
