#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多平台热点新闻爬虫
Hotspot Crawler for Multiple Platforms

支持平台:
- 微博热搜 (Weibo)
- 知乎热榜 (Zhihu)
- 百度热搜 (Baidu)
- 抖音热点 (Douyin) - 需要 API Key/Cookie
- B 站热门 (Bilibili)
- 今日头条 (Toutiao) - 需要 API Key

作者：小柒 (Xiao Qi)
"""

import json
import hashlib
import time
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import logging

# 第三方库
try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("请安装依赖：pip install requests beautifulsoup4")
    exit(1)


# ==================== 配置 ====================

@dataclass
class HotspotItem:
    """热点新闻数据项"""
    title: str
    rank: int
    hot_value: str = ""
    url: str = ""
    platform: str = ""
    timestamp: str = ""
    hash: str = ""  # 用于去重


class CacheManager:
    """缓存管理器"""
    
    def __init__(self, cache_dir: str = "cache", ttl_seconds: int = 300):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl_seconds
        self.cache: Dict[str, Any] = {}
        self.timestamps: Dict[str, float] = {}
        self._load_cache()
    
    def _load_cache(self):
        """加载缓存文件"""
        cache_file = self.cache_dir / "cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 转换字典回 HotspotItem
                    raw_cache = data.get('data', {})
                    self.cache = {}
                    for key, value in raw_cache.items():
                        if isinstance(value, list):
                            self.cache[key] = [
                                HotspotItem(**item) if isinstance(item, dict) else item
                                for item in value
                            ]
                        else:
                            self.cache[key] = value
                    self.timestamps = data.get('timestamps', {})
            except Exception as e:
                logging.warning(f"加载缓存失败：{e}")
    
    def _save_cache(self):
        """保存缓存文件"""
        cache_file = self.cache_dir / "cache.json"
        try:
            # 转换 HotspotItem 为字典
            serializable_cache = {}
            for key, value in self.cache.items():
                if isinstance(value, list):
                    serializable_cache[key] = [
                        asdict(item) if hasattr(item, '__dataclass_fields__') else item
                        for item in value
                    ]
                else:
                    serializable_cache[key] = value
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'data': serializable_cache,
                    'timestamps': self.timestamps
                }, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.warning(f"保存缓存失败：{e}")
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if key not in self.cache:
            return None
        
        # 检查是否过期
        if key in self.timestamps:
            age = time.time() - self.timestamps[key]
            if age > self.ttl:
                del self.cache[key]
                del self.timestamps[key]
                return None
        
        return self.cache.get(key)
    
    def set(self, key: str, value: Any):
        """设置缓存"""
        self.cache[key] = value
        self.timestamps[key] = time.time()
        self._save_cache()
    
    def is_valid(self, key: str) -> bool:
        """检查缓存是否有效"""
        return self.get(key) is not None


class DeduplicationManager:
    """去重管理器"""
    
    def __init__(self, history_file: str = "cache/dedup_history.json", max_history: int = 1000):
        self.history_file = Path(history_file)
        self.max_history = max_history
        self.history: set = set()
        self._load_history()
    
    def _load_history(self):
        """加载去重历史"""
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    self.history = set(json.load(f))
            except Exception as e:
                logging.warning(f"加载去重历史失败：{e}")
    
    def _save_history(self):
        """保存去重历史"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(list(self.history), f, ensure_ascii=False, indent=2)
        except Exception as e:
            logging.warning(f"保存去重历史失败：{e}")
    
    def is_duplicate(self, text: str) -> bool:
        """检查是否重复"""
        hash_val = hashlib.md5(text.encode('utf-8')).hexdigest()
        return hash_val in self.history
    
    def add(self, text: str):
        """添加到历史"""
        hash_val = hashlib.md5(text.encode('utf-8')).hexdigest()
        self.history.add(hash_val)
        
        # 限制历史记录大小
        if len(self.history) > self.max_history:
            # 删除一半的旧记录
            items = list(self.history)
            self.history = set(items[len(items)//2:])
        
        self._save_history()
    
    def get_hash(self, text: str) -> str:
        """获取文本的 hash"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()


# ==================== 平台爬虫模块 ====================

class BaseCrawler:
    """爬虫基类"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        self.config = config
        self.cache = cache
        self.dedup = dedup
        self.session = requests.Session()
        self.platform_name = "unknown"
    
    def _get_headers(self) -> Dict:
        """获取请求头"""
        return self.config.get('headers', {})
    
    def fetch(self) -> List[HotspotItem]:
        """抓取热点（子类实现）"""
        raise NotImplementedError
    
    def _create_item(self, title: str, rank: int, hot_value: str = "", 
                     url: str = "", platform: str = "") -> HotspotItem:
        """创建热点项"""
        item = HotspotItem(
            title=title,
            rank=rank,
            hot_value=hot_value,
            url=url,
            platform=platform,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            hash=self.dedup.get_hash(title)
        )
        return item


class WeiboCrawler(BaseCrawler):
    """微博热搜爬虫"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "微博热搜"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取微博热搜"""
        cache_key = "weibo_hotspot"
        
        # 检查缓存
        if self.cache.is_valid(cache_key):
            logging.info("使用微博热搜缓存")
            return self.cache.get(cache_key)
        
        items = []
        try:
            url = "https://weibo.com/ajax/side/hotSearch"
            headers = self._get_headers()
            
            # 尝试从配置加载 Cookie
            cookie = self.config.get('cookie', '')
            if cookie:
                headers['Cookie'] = cookie
            
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data.get('ok') != 1:
                logging.warning("微博 API 返回异常")
                return items
            
            hot_searches = data.get('data', {}).get('realtime', [])
            
            for idx, item in enumerate(hot_searches[:50], 1):
                title = item.get('note', '')
                if not title:
                    continue
                
                hot_value = item.get('num', '')
                if hot_value:
                    hot_value = f"{int(hot_value)/10000:.1f}万"
                
                # 去重检查
                if self.dedup.is_duplicate(title):
                    continue
                
                hotspot_item = self._create_item(
                    title=title,
                    rank=idx,
                    hot_value=hot_value,
                    url=f"https://s.weibo.com/weibo?q={title}",
                    platform=self.platform_name
                )
                items.append(hotspot_item)
                self.dedup.add(title)
            
            # 缓存结果
            self.cache.set(cache_key, items)
            logging.info(f"抓取微博热搜成功，共 {len(items)} 条")
            
        except Exception as e:
            logging.error(f"抓取微博热搜失败：{e}")
        
        return items


class ZhihuCrawler(BaseCrawler):
    """知乎热榜爬虫"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "知乎热榜"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取知乎热榜"""
        cache_key = "zhihu_hotspot"
        
        # 检查缓存
        if self.cache.is_valid(cache_key):
            logging.info("使用知乎热榜缓存")
            return self.cache.get(cache_key)
        
        items = []
        try:
            url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50&desktop=true"
            headers = self._get_headers()
            
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            hot_list = data.get('data', [])
            
            for idx, item in enumerate(hot_list[:50], 1):
                target = item.get('target', {})
                title = target.get('title', '')
                if not title:
                    continue
                
                hot_value = item.get('detail_text', '')
                url = target.get('url', '')
                if url and not url.startswith('http'):
                    url = f"https://www.zhihu.com{url}"
                
                # 去重检查
                if self.dedup.is_duplicate(title):
                    continue
                
                hotspot_item = self._create_item(
                    title=title,
                    rank=idx,
                    hot_value=hot_value,
                    url=url,
                    platform=self.platform_name
                )
                items.append(hotspot_item)
                self.dedup.add(title)
            
            # 缓存结果
            self.cache.set(cache_key, items)
            logging.info(f"抓取知乎热榜成功，共 {len(items)} 条")
            
        except Exception as e:
            logging.error(f"抓取知乎热榜失败：{e}")
        
        return items


class BaiduCrawler(BaseCrawler):
    """百度热搜爬虫"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "百度热搜"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取百度热搜"""
        cache_key = "baidu_hotspot"
        
        # 检查缓存
        if self.cache.is_valid(cache_key):
            logging.info("使用百度热搜缓存")
            return self.cache.get(cache_key)
        
        items = []
        try:
            url = "https://top.baidu.com/board?tab=realtime"
            headers = self._get_headers()
            
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # 解析 HTML 中的 JSON 数据
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 查找包含热点数据的 script 标签
            script_tags = soup.find_all('script')
            json_data = None
            
            for script in script_tags:
                if script.string and 'cards' in script.string:
                    try:
                        # 提取 JSON 数据
                        start_idx = script.string.find('{"cards"')
                        if start_idx != -1:
                            end_idx = script.string.rfind('}') + 1
                            json_str = script.string[start_idx:end_idx]
                            json_data = json.loads(json_str)
                            break
                    except:
                        continue
            
            if not json_data:
                logging.warning("无法解析百度热搜数据")
                return items
            
            hot_list = json_data.get('cards', [{}])[0].get('content', [])
            
            for idx, item in enumerate(hot_list[:50], 1):
                title = item.get('word', '')
                if not title:
                    continue
                
                hot_value = item.get('hot-score', '')
                if hot_value:
                    hot_value = f"{hot_value}"
                
                url = item.get('rawUrl', f"https://www.baidu.com/s?wd={title}")
                
                # 去重检查
                if self.dedup.is_duplicate(title):
                    continue
                
                hotspot_item = self._create_item(
                    title=title,
                    rank=idx,
                    hot_value=hot_value,
                    url=url,
                    platform=self.platform_name
                )
                items.append(hotspot_item)
                self.dedup.add(title)
            
            # 缓存结果
            self.cache.set(cache_key, items)
            logging.info(f"抓取百度热搜成功，共 {len(items)} 条")
            
        except Exception as e:
            logging.error(f"抓取百度热搜失败：{e}")
        
        return items


class DouyinCrawler(BaseCrawler):
    """抖音热点爬虫 - 需要 API Key 或 Cookie"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "抖音热点"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取抖音热点"""
        logging.warning("抖音热点需要 API Key 或登录 Cookie，请在配置文件中添加")
        return []
        
        # 以下是示例代码，需要实际 API Key 才能使用
        # cache_key = "douyin_hotspot"
        # if self.cache.is_valid(cache_key):
        #     return self.cache.get(cache_key)
        #
        # items = []
        # try:
        #     # 需要实际的 API 端点和认证
        #     api_key = self.config.get('api_key', '')
        #     if not api_key:
        #         logging.error("缺少抖音 API Key")
        #         return items
        #
        #     # TODO: 实现实际的 API 调用
        #     logging.info("抓取抖音热点成功")
        # except Exception as e:
        #     logging.error(f"抓取抖音热点失败：{e}")
        #
        # return items


class BilibiliCrawler(BaseCrawler):
    """B 站热门爬虫"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "B 站热门"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取 B 站热门"""
        cache_key = "bilibili_hotspot"
        
        # 检查缓存
        if self.cache.is_valid(cache_key):
            logging.info("使用 B 站热门缓存")
            return self.cache.get(cache_key)
        
        items = []
        try:
            url = "https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all&ps=50"
            headers = self._get_headers()
            
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') != 0:
                logging.warning("B 站 API 返回异常")
                return items
            
            hot_list = data.get('data', {}).get('list', [])
            
            for idx, item in enumerate(hot_list[:50], 1):
                title = item.get('title', '')
                if not title:
                    continue
                
                hot_value = item.get('stat', {}).get('view', 0)
                if hot_value:
                    hot_value = f"{int(hot_value)/10000:.1f}万播放"
                
                url = item.get('short_link_v2', '') or f"https://www.bilibili.com/video/{item.get('bvid', '')}"
                
                # 去重检查
                if self.dedup.is_duplicate(title):
                    continue
                
                hotspot_item = self._create_item(
                    title=title,
                    rank=idx,
                    hot_value=hot_value,
                    url=url,
                    platform=self.platform_name
                )
                items.append(hotspot_item)
                self.dedup.add(title)
            
            # 缓存结果
            self.cache.set(cache_key, items)
            logging.info(f"抓取 B 站热门成功，共 {len(items)} 条")
            
        except Exception as e:
            logging.error(f"抓取 B 站热门失败：{e}")
        
        return items


class ToutiaoCrawler(BaseCrawler):
    """今日头条爬虫 - 需要 API Key"""
    
    def __init__(self, config: Dict, cache: CacheManager, dedup: DeduplicationManager):
        super().__init__(config, cache, dedup)
        self.platform_name = "今日头条"
    
    def fetch(self) -> List[HotspotItem]:
        """抓取今日头条热点"""
        logging.warning("今日头条需要 API Key，请在配置文件中添加")
        return []
        
        # 以下是示例代码，需要实际 API Key 才能使用
        # TODO: 实现实际的 API 调用


# ==================== 输出管理 ====================

class OutputManager:
    """输出管理器"""
    
    def __init__(self, output_dir: str = "output", format: str = "markdown"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.format = format
    
    def save(self, items: List[HotspotItem], filename: Optional[str] = None) -> str:
        """保存输出"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"hotspot_{timestamp}.{self.format}"
        
        filepath = self.output_dir / filename
        
        if self.format == "markdown":
            content = self._to_markdown(items)
        elif self.format == "json":
            content = self._to_json(items)
        else:
            content = self._to_markdown(items)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logging.info(f"输出已保存到：{filepath}")
        return str(filepath)
    
    def _to_markdown(self, items: List[HotspotItem]) -> str:
        """转换为 Markdown 格式"""
        lines = []
        lines.append("# 🔥 热点新闻排行榜\n")
        lines.append(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        lines.append(f"总计：{len(items)} 条\n")
        lines.append("\n---\n")
        
        # 按平台分组
        platforms: Dict[str, List[HotspotItem]] = {}
        for item in items:
            if item.platform not in platforms:
                platforms[item.platform] = []
            platforms[item.platform].append(item)
        
        for platform, platform_items in platforms.items():
            lines.append(f"\n## {platform}\n")
            lines.append("| 排名 | 标题 | 热度 | 链接 |")
            lines.append("|------|------|------|------|")
            
            for item in platform_items[:20]:  # 每个平台最多显示 20 条
                title_link = f"[{item.title}]({item.url})" if item.url else item.title
                lines.append(f"| {item.rank} | {title_link} | {item.hot_value} | {item.url} |")
            
            lines.append("")
        
        return "\n".join(lines)
    
    def _to_json(self, items: List[HotspotItem]) -> str:
        """转换为 JSON 格式"""
        data = {
            "timestamp": datetime.now().isoformat(),
            "total": len(items),
            "items": [asdict(item) for item in items]
        }
        return json.dumps(data, ensure_ascii=False, indent=2)


# ==================== 主程序 ====================

class HotspotCrawler:
    """热点新闻爬虫主类"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = Path(config_file)
        self.config = self._load_config()
        
        # 初始化组件
        cache_config = self.config.get('cache', {})
        self.cache = CacheManager(
            cache_dir=cache_config.get('cache_dir', 'cache'),
            ttl_seconds=cache_config.get('ttl_seconds', 300)
        )
        
        dedup_config = self.config.get('deduplication', {})
        self.dedup = DeduplicationManager(
            history_file=dedup_config.get('history_file', 'cache/dedup_history.json'),
            max_history=dedup_config.get('max_history', 1000)
        )
        
        # 初始化输出管理器
        output_config = self.config.get('output', {})
        self.output = OutputManager(
            output_dir=output_config.get('output_dir', 'output'),
            format=output_config.get('format', 'markdown')
        )
        
        # 初始化爬虫
        self.crawlers = self._init_crawlers()
        
        # 设置日志
        self._setup_logging()
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        if not self.config_file.exists():
            logging.warning(f"配置文件不存在：{self.config_file}，使用默认配置")
            return {}
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"加载配置文件失败：{e}")
            return {}
    
    def _setup_logging(self):
        """设置日志"""
        log_config = self.config.get('logging', {})
        log_level = getattr(logging, log_config.get('level', 'INFO'))
        log_file = log_config.get('file', 'crawler.log')
        
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def _init_crawlers(self) -> Dict[str, BaseCrawler]:
        """初始化爬虫"""
        crawlers = {}
        platform_config = self.config.get('platforms', {})
        
        # 微博
        if platform_config.get('weibo', {}).get('enabled', True):
            crawlers['weibo'] = WeiboCrawler(
                platform_config.get('weibo', {}),
                self.cache,
                self.dedup
            )
        
        # 知乎
        if platform_config.get('zhihu', {}).get('enabled', True):
            crawlers['zhihu'] = ZhihuCrawler(
                platform_config.get('zhihu', {}),
                self.cache,
                self.dedup
            )
        
        # 百度
        if platform_config.get('baidu', {}).get('enabled', True):
            crawlers['baidu'] = BaiduCrawler(
                platform_config.get('baidu', {}),
                self.cache,
                self.dedup
            )
        
        # 抖音
        if platform_config.get('douyin', {}).get('enabled', False):
            crawlers['douyin'] = DouyinCrawler(
                platform_config.get('douyin', {}),
                self.cache,
                self.dedup
            )
        
        # B 站
        if platform_config.get('bilibili', {}).get('enabled', True):
            crawlers['bilibili'] = BilibiliCrawler(
                platform_config.get('bilibili', {}),
                self.cache,
                self.dedup
            )
        
        # 今日头条
        if platform_config.get('toutiao', {}).get('enabled', False):
            crawlers['toutiao'] = ToutiaoCrawler(
                platform_config.get('toutiao', {}),
                self.cache,
                self.dedup
            )
        
        return crawlers
    
    def crawl_all(self) -> List[HotspotItem]:
        """抓取所有平台"""
        all_items = []
        
        logging.info("开始抓取热点新闻...")
        start_time = time.time()
        
        for name, crawler in self.crawlers.items():
            logging.info(f"正在抓取：{crawler.platform_name}")
            try:
                items = crawler.fetch()
                all_items.extend(items)
                logging.info(f"{crawler.platform_name}: {len(items)} 条")
                
                # 请求间隔
                interval = self.config.get('platforms', {}).get(name, {}).get('request_interval', 60)
                if interval > 0:
                    time.sleep(interval)
                
            except Exception as e:
                logging.error(f"抓取 {crawler.platform_name} 失败：{e}")
        
        elapsed = time.time() - start_time
        logging.info(f"抓取完成，共 {len(all_items)} 条，耗时 {elapsed:.2f}秒")
        
        return all_items
    
    def run(self, output_file: Optional[str] = None):
        """运行爬虫"""
        items = self.crawl_all()
        
        if items:
            filepath = self.output.save(items, output_file)
            print(f"\n✅ 热点新闻已保存到：{filepath}")
        else:
            print("\n⚠️  未抓取到任何热点新闻")
        
        return items


# ==================== 命令行入口 ====================

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='多平台热点新闻爬虫')
    parser.add_argument('--config', '-c', default='config.json', help='配置文件路径')
    parser.add_argument('--output', '-o', help='输出文件名')
    parser.add_argument('--format', '-f', choices=['markdown', 'json'], help='输出格式')
    parser.add_argument('--platform', '-p', help='只抓取指定平台')
    
    args = parser.parse_args()
    
    # 创建爬虫实例
    crawler = HotspotCrawler(config_file=args.config)
    
    # 如果指定了格式，覆盖配置
    if args.format:
        crawler.output.format = args.format
    
    # 运行
    crawler.run(output_file=args.output)


if __name__ == "__main__":
    main()
