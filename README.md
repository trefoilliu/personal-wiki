# 法规标准知识库

一个基于 Markdown 和 Wikilink 的知识管理系统。

## 项目简介

本项目用于整理和管理个人知识库，本人主要用于安全生产、环境保护、机械安全等领域的法规标准：

- **Layer 1 - Raw**: 原始资料
- **Layer 2 - Wiki**: 结构化知识
- **Layer 3 - Outputs**: 查询输出和知识合成

## 目录结构

```
.
├── raw/                    # 原始资料层
│   └── laws/              # 法律法规文本
├── scripts/               # 辅助工具脚本
│   └── lint.py           # 知识库质量检查工具
├── wiki/                  # 核心知识层
│   ├── articles/         # 法律解读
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
| 概念（中文） | `{中文名}.md` | `安全帽.md` |
| 概念（英文） | `{slug}.md` | `hazardous-waste.md` |
| 解读 | `{中文名}.md` | `安全帽.md` |

## 许可证

[MIT License](LICENSE)

## 免责声明

本项目仅供学习研究使用。收录的法律法规文本来源于公开的政府文件，版权归原作者所有。
