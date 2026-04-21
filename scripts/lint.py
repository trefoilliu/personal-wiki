#!/usr/bin/env python3
"""
Karpathy Wiki 知识库 Lint 工具
执行 9 项检查并生成报告
"""

import os
import re
import hashlib
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
from difflib import SequenceMatcher


def jaccard_similarity(str1, str2):
    """计算两个字符串的 Jaccard 相似度"""
    set1 = set(str1.lower().split('-'))
    set2 = set(str2.lower().split('-'))
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0


def calculate_sha256(filepath):
    """计算文件的 SHA-256 哈希"""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def parse_frontmatter(content):
    """解析 YAML frontmatter"""
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            try:
                return yaml.safe_load(parts[1]), parts[2]
            except yaml.YAMLError:
                return None, content
    return None, content


def get_wikilinks(content):
    """提取所有 wikilinks [[xxx]]"""
    pattern = r'\[\[([^\]]+)\]\]'
    return re.findall(pattern, content)


def check_yaml_frontmatter(wiki_dir):
    """检查 1: YAML frontmatter 合法性"""
    issues = []
    for md_file in Path(wiki_dir).rglob('*.md'):
        content = md_file.read_text(encoding='utf-8')
        frontmatter, _ = parse_frontmatter(content)
        
        if frontmatter is None:
            issues.append(f"❌ {md_file}: 缺少或无效的 YAML frontmatter")
        else:
            if 'type' not in frontmatter:
                issues.append(f"❌ {md_file}: 缺少 type 字段")
            if 'date' not in frontmatter:
                issues.append(f"❌ {md_file}: 缺少 date 字段")
    return issues


def check_broken_wikilinks(wiki_dir):
    """检查 2: Broken Wikilinks（排除 archive 链接）"""
    issues = []
    all_files = set()
    wikilinks_by_file = {}
    
    # 收集所有文件（收集纯文件名和带相对路径的文件名）
    for md_file in Path(wiki_dir).rglob('*.md'):
        rel_path = md_file.relative_to(wiki_dir)
        all_files.add(rel_path.stem)  # 如 'GBT 38225-2019'
        # 使用正斜杠，与 wikilink 格式保持一致（跨平台兼容）
        all_files.add(rel_path.with_suffix('').as_posix())  # 如 'outputs/2026-04-18-xxx'
    
    # 检查非 archive、非 outputs、非 templates 文件中的 wikilinks
    for md_file in Path(wiki_dir).rglob('*.md'):
        rel_path = md_file.relative_to(wiki_dir)
        
        # 排除 archive 文件夹
        if 'archive' in str(rel_path).lower():
            continue
        
        # 排除 templates 文件夹（模板中的链接是占位符）
        if 'templates' in str(rel_path).lower():
            continue
        
        # 排除 lint 报告文件（避免自我检查）
        if 'lint-' in md_file.name.lower():
            continue
        
        slug = str(rel_path.with_suffix(''))
        content = md_file.read_text(encoding='utf-8')
        wikilinks = get_wikilinks(content)
        
        for link in wikilinks:
            # 处理别名 [[slug|alias]]
            link_slug = link.split('|')[0].strip()
            
            # 跳过 archive 链接（不检查）
            if 'archive' in link_slug.lower():
                continue
            
            if link_slug not in all_files:
                issues.append(f"❌ {md_file.name}: 引用了不存在的页面 `[{link_slug}]`")
    
    return issues


def check_index_consistency(wiki_dir):
    """检查 3: Index 一致性"""
    issues = []
    index_file = Path(wiki_dir) / 'index.md'
    if not index_file.exists():
        return ["❌ index.md 不存在"]
    
    content = index_file.read_text(encoding='utf-8')
    # 简单检查：查找 markdown 链接中的文件引用
    file_refs = re.findall(r'\[([^\]]+)\]\(([^)]+)\)', content)
    
    for text, ref in file_refs:
        if ref.endswith('.md'):
            ref_path = Path(wiki_dir) / ref
            if not ref_path.exists():
                issues.append(f"❌ index.md 引用了不存在的文件: {ref}")
    
    return issues


def check_stub_pages(wiki_dir):
    """检查 4: Stub 页面（正文少于 100 字，排除 archive）"""
    issues = []
    for md_file in Path(wiki_dir).rglob('*.md'):
        # 排除 archive 文件夹
        if 'archive' in str(md_file.relative_to(wiki_dir)).lower():
            continue
        
        content = md_file.read_text(encoding='utf-8')
        _, body = parse_frontmatter(content)
        
        # 去除 markdown 语法后计算字数
        clean_text = re.sub(r'[#\[\]\(\)\|\*`>-]', '', body)
        char_count = len(clean_text.strip())
        
        if char_count < 100:
            issues.append(f"⚠️ {md_file}: 正文仅 {char_count} 字，可能是 stub 页面")
    
    return issues


def check_duplicate_concepts(wiki_dir):
    """检查 5: 近重复概念名称（Jaccard 相似度 > 0.7）"""
    issues = []
    concepts_dir = Path(wiki_dir) / 'concepts'
    if not concepts_dir.exists():
        return []
    
    concept_slugs = [f.stem for f in concepts_dir.glob('*.md')]
    
    for i, slug1 in enumerate(concept_slugs):
        for slug2 in concept_slugs[i+1:]:
            similarity = jaccard_similarity(slug1, slug2)
            if similarity > 0.7:
                issues.append(f"⚠️ 近重复概念: `[{slug1}]` 和 `[{slug2}]` (相似度: {similarity:.2f})")
    
    return issues


def check_sha256_integrity(wiki_dir, raw_dir):
    """检查 6: SHA-256 完整性"""
    issues = []
    sources_dir = Path(wiki_dir) / 'sources'
    if not sources_dir.exists():
        return []
    
    for md_file in sources_dir.glob('*.md'):
        content = md_file.read_text(encoding='utf-8')
        frontmatter, _ = parse_frontmatter(content)
        
        if frontmatter and 'raw_file' in frontmatter and 'raw_sha256' in frontmatter:
            raw_file_path = frontmatter['raw_file']
            # 跳过空的 raw_file
            if not raw_file_path:
                continue
            raw_file = Path(raw_dir) / raw_file_path
            expected_hash = frontmatter['raw_sha256']
            
            if raw_file.exists():
                actual_hash = calculate_sha256(raw_file)
                if actual_hash != expected_hash:
                    issues.append(f"⚠️ SOURCE MODIFIED: {md_file.name} - raw 文件哈希已变更")
            else:
                issues.append(f"❌ {md_file.name}: 引用的 raw 文件不存在: {frontmatter['raw_file']}")
    
    return issues


def check_stale_pages(wiki_dir):
    """检查 7: Stale 页面"""
    issues = []
    today = datetime.now().date()
    
    volatility_days = {
        'high': 90,
        'medium': 180,
        'low': 365
    }
    
    for md_file in Path(wiki_dir).rglob('*.md'):
        content = md_file.read_text(encoding='utf-8')
        frontmatter, _ = parse_frontmatter(content)
        
        if frontmatter and 'last_reviewed' in frontmatter and 'domain_volatility' in frontmatter:
            try:
                last_reviewed = datetime.strptime(str(frontmatter['last_reviewed']), '%Y-%m-%d').date()
                volatility = frontmatter.get('domain_volatility', 'medium')
                threshold = volatility_days.get(volatility, 180)
                
                days_since = (today - last_reviewed).days
                if days_since > threshold:
                    issues.append(f"⚠️ STALE: {md_file.name} - 已 {days_since} 天未更新 (阈值: {threshold}天)")
            except (ValueError, TypeError):
                pass
    
    return issues


def check_cross_language_duplicates(wiki_dir):
    """检查 8: 跨语言重复"""
    issues = []
    
    # 收集所有 source URL
    source_urls = {}
    sources_dir = Path(wiki_dir) / 'sources'
    if sources_dir.exists():
        for md_file in sources_dir.glob('*.md'):
            content = md_file.read_text(encoding='utf-8')
            frontmatter, _ = parse_frontmatter(content)
            
            if frontmatter and 'source_url' in frontmatter:
                url = frontmatter['source_url']
                normalized_url = url.rstrip('/').replace('https://', '').replace('http://', '')
                if normalized_url in source_urls:
                    issues.append(f"⚠️ URL 重复: {md_file.name} 和 {source_urls[normalized_url]}")
                else:
                    source_urls[normalized_url] = md_file.name
    
    # 检查 concept aliases 重叠
    aliases_map = defaultdict(list)
    concepts_dir = Path(wiki_dir) / 'concepts'
    if concepts_dir.exists():
        for md_file in concepts_dir.glob('*.md'):
            content = md_file.read_text(encoding='utf-8')
            frontmatter, _ = parse_frontmatter(content)
            
            if frontmatter and 'aliases' in frontmatter:
                aliases = frontmatter['aliases'] or []
                for alias in aliases:
                    aliases_map[alias.lower()].append(md_file.name)
    
    for alias, files in aliases_map.items():
        if len(files) > 1:
            issues.append(f"⚠️ Aliases 重叠: '{alias}' 出现在 {', '.join(files)}")
    
    return issues


def check_wikilink_format(wiki_dir):
    """检查 9: Wikilink 格式规范（排除 archive）"""
    issues = []
    
    for md_file in Path(wiki_dir).rglob('*.md'):
        # 排除 archive 和 lint 报告
        rel_path = str(md_file.relative_to(wiki_dir)).lower()
        if 'archive' in rel_path or 'lint-' in md_file.name.lower():
            continue
        
        content = md_file.read_text(encoding='utf-8')
        wikilinks = get_wikilinks(content)
        
        for link in wikilinks:
            # 检查别名格式
            if '|' in link:
                parts = link.split('|')
                if len(parts) != 2:
                    issues.append(f"❌ {md_file.name}: 别名格式错误 `[{link}]`")
            
            # 可选：检查驼峰或下划线（非强制）
            # if re.search(r'[A-Z]', link.split('|')[0]) and not re.search(r'[\u4e00-\u9fff]', link):
            #     issues.append(f"⚠️ {md_file.name}: 建议使用小写 `[{link}]`")
    
    return issues


def generate_report(wiki_dir, all_issues):
    """生成 lint 报告"""
    today = datetime.now().strftime('%Y-%m-%d')
    report_path = Path(wiki_dir) / 'outputs' / f'lint-{today}.md'
    
    report_content = f"""---
type: lint-report
graph-excluded: true
date: {today}
---

# Lint 报告 ({today})

## 检查结果汇总

| 检查项 | 状态 | 问题数 |
|--------|------|--------|
| 1. YAML frontmatter 合法性 | {'✅' if not all_issues[0] else '❌'} | {len(all_issues[0])} |
| 2. Broken Wikilinks | {'✅' if not all_issues[1] else '❌'} | {len(all_issues[1])} |
| 3. Index 一致性 | {'✅' if not all_issues[2] else '❌'} | {len(all_issues[2])} |
| 4. Stub 页面 | {'✅' if not all_issues[3] else '⚠️'} | {len(all_issues[3])} |
| 5. 近重复概念名称 | {'✅' if not all_issues[4] else '⚠️'} | {len(all_issues[4])} |
| 6. SHA-256 完整性 | {'✅' if not all_issues[5] else '⚠️'} | {len(all_issues[5])} |
| 7. Stale 页面 | {'✅' if not all_issues[6] else '⚠️'} | {len(all_issues[6])} |
| 8. 跨语言重复 | {'✅' if not all_issues[7] else '⚠️'} | {len(all_issues[7])} |
| 9. Wikilink 格式规范 | {'✅' if not all_issues[8] else '⚠️'} | {len(all_issues[8])} |

---

## 详细问题列表

### 1. YAML frontmatter 合法性
{chr(10).join(all_issues[0]) if all_issues[0] else '✅ 所有文件都有合法的 YAML frontmatter'}

### 2. Broken Wikilinks
{chr(10).join(all_issues[1]) if all_issues[1] else '✅ 所有 wikilinks 都有效'}

### 3. Index 一致性
{chr(10).join(all_issues[2]) if all_issues[2] else '✅ index.md 一致性检查通过'}

### 4. Stub 页面
{chr(10).join(all_issues[3]) if all_issues[3] else '✅ 未发现 stub 页面'}

### 5. 近重复概念名称
{chr(10).join(all_issues[4]) if all_issues[4] else '✅ 未发现近重复概念'}

### 6. SHA-256 完整性
{chr(10).join(all_issues[5]) if all_issues[5] else '✅ 所有 raw 文件哈希一致'}

### 7. Stale 页面
{chr(10).join(all_issues[6]) if all_issues[6] else '✅ 未发现 stale 页面'}

### 8. 跨语言重复
{chr(10).join(all_issues[7]) if all_issues[7] else '✅ 未发现跨语言重复'}

### 9. Wikilink 格式规范
{chr(10).join(all_issues[8]) if all_issues[8] else '✅ 所有 wikilinks 格式规范'}

---

*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
    
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_content, encoding='utf-8')
    return report_path


def main():
    """主函数"""
    # 确定目录路径
    base_dir = Path(__file__).parent.parent
    wiki_dir = base_dir / 'wiki'
    raw_dir = base_dir / 'raw'
    
    print("[开始] 执行 Karpathy Wiki Lint 检查...")
    
    # 执行所有检查
    all_issues = [
        check_yaml_frontmatter(wiki_dir),
        check_broken_wikilinks(wiki_dir),
        check_index_consistency(wiki_dir),
        check_stub_pages(wiki_dir),
        check_duplicate_concepts(wiki_dir),
        check_sha256_integrity(wiki_dir, raw_dir),
        check_stale_pages(wiki_dir),
        check_cross_language_duplicates(wiki_dir),
        check_wikilink_format(wiki_dir),
    ]
    
    # 生成报告
    report_path = generate_report(wiki_dir, all_issues)
    
    total_issues = sum(len(issues) for issues in all_issues)
    print(f"[完成] Lint 检查完成！发现 {total_issues} 个问题")
    print(f"[报告] 报告已保存至: {report_path}")


if __name__ == '__main__':
    main()
