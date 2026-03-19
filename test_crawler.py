#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 快速验证爬虫功能
"""

import sys
sys.path.insert(0, '.')

from hotspot_crawler import (
    CacheManager, 
    DeduplicationManager, 
    ZhihuCrawler,
    BilibiliCrawler,
    HotspotItem
)

def test_cache():
    """测试缓存功能"""
    print("📦 测试缓存功能...")
    cache = CacheManager(cache_dir="test_cache", ttl_seconds=60)
    
    cache.set("test_key", {"data": "test_value"})
    result = cache.get("test_key")
    
    assert result == {"data": "test_value"}, "缓存读取失败"
    print("✅ 缓存功能正常")
    
    # 清理测试缓存
    import shutil
    from pathlib import Path
    shutil.rmtree(Path("test_cache"), ignore_errors=True)

def test_dedup():
    """测试去重功能"""
    print("🔄 测试去重功能...")
    dedup = DeduplicationManager(history_file="test_dedup.json", max_history=100)
    
    text1 = "测试文本 1"
    text2 = "测试文本 2"
    
    assert not dedup.is_duplicate(text1), "新文本不应被标记为重复"
    dedup.add(text1)
    assert dedup.is_duplicate(text1), "已添加的文本应被标记为重复"
    assert not dedup.is_duplicate(text2), "不同文本不应被标记为重复"
    
    print("✅ 去重功能正常")
    
    # 清理测试文件
    from pathlib import Path
    Path("test_dedup.json").unlink(missing_ok=True)

def test_zhihu():
    """测试知乎爬虫"""
    print("📚 测试知乎爬虫...")
    cache = CacheManager()
    dedup = DeduplicationManager()
    
    config = {
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
    }
    
    crawler = ZhihuCrawler(config, cache, dedup)
    items = crawler.fetch()
    
    if items:
        print(f"✅ 知乎爬虫成功，抓取到 {len(items)} 条热点")
        print(f"   示例：{items[0].title[:50]}...")
    else:
        print("⚠️  知乎爬虫未获取到数据 (可能是网络或 API 问题)")

def test_bilibili():
    """测试 B 站爬虫"""
    print("📺 测试 B 站爬虫...")
    cache = CacheManager()
    dedup = DeduplicationManager()
    
    config = {
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.bilibili.com/"
        }
    }
    
    crawler = BilibiliCrawler(config, cache, dedup)
    items = crawler.fetch()
    
    if items:
        print(f"✅ B 站爬虫成功，抓取到 {len(items)} 条热点")
        print(f"   示例：{items[0].title[:50]}...")
    else:
        print("⚠️  B 站爬虫未获取到数据 (可能是网络或 API 问题)")

def test_output():
    """测试输出功能"""
    print("📝 测试输出功能...")
    from hotspot_crawler import OutputManager
    from datetime import datetime
    
    # 创建测试数据
    test_items = [
        HotspotItem(
            title="测试热点 1",
            rank=1,
            hot_value="100 万",
            url="https://example.com/1",
            platform="测试平台",
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            hash="abc123"
        ),
        HotspotItem(
            title="测试热点 2",
            rank=2,
            hot_value="200 万",
            url="https://example.com/2",
            platform="测试平台",
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            hash="def456"
        )
    ]
    
    output = OutputManager(output_dir="test_output", format="markdown")
    filepath = output.save(test_items, "test_output.md")
    
    # 验证文件存在
    from pathlib import Path
    assert Path(filepath).exists(), "输出文件未创建"
    
    # 验证文件内容
    content = Path(filepath).read_text(encoding='utf-8')
    assert "测试热点 1" in content, "输出内容不完整"
    assert "测试热点 2" in content, "输出内容不完整"
    
    print(f"✅ 输出功能正常，文件：{filepath}")
    
    # 清理测试文件
    import shutil
    shutil.rmtree(Path("test_output"), ignore_errors=True)

def main():
    """运行所有测试"""
    print("=" * 50)
    print("🧪 热点新闻爬虫测试")
    print("=" * 50)
    print()
    
    tests = [
        test_cache,
        test_dedup,
        test_output,
        test_zhihu,
        test_bilibili
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            print()
            test()
            passed += 1
        except Exception as e:
            print(f"❌ 测试失败：{e}")
            failed += 1
    
    print()
    print("=" * 50)
    print(f"测试结果：{passed} 通过，{failed} 失败")
    print("=" * 50)

if __name__ == "__main__":
    main()
