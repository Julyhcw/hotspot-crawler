# 开发指南

## 🚀 快速开始

### 1. 安装依赖

```bash
cd hotspot-crawler
pip install -r requirements.txt
```

### 2. 配置项目

编辑 `config.json`：

```json
{
  "platforms": {
    "weibo": {
      "enabled": true,
      "cookie": "你的微博 Cookie"  // 可选，但推荐
    }
  }
}
```

### 3. 运行爬虫

```bash
python hotspot_crawler.py
```

### 4. 查看输出

输出文件在 `output/` 目录：
- Markdown 格式：`hotspot_YYYYMMDD_HHMMSS.md`
- JSON 格式：`hotspot_YYYYMMDD_HHMMSS.json`

---

## 📦 模块说明

### 核心类

#### `HotspotCrawler` - 主爬虫类
```python
crawler = HotspotCrawler(config_file='config.json')
crawler.run()
```

#### `BaseCrawler` - 爬虫基类
所有平台爬虫的父类，提供通用功能。

#### 平台爬虫
- `WeiboCrawler` - 微博热搜
- `ZhihuCrawler` - 知乎热榜
- `BaiduCrawler` - 百度热搜
- `DouyinCrawler` - 抖音热点 (需 API)
- `BilibiliCrawler` - B 站热门
- `ToutiaoCrawler` - 今日头条 (需 API)

### 辅助类

#### `CacheManager` - 缓存管理
```python
cache = CacheManager(ttl_seconds=300)
cache.set('key', data)
data = cache.get('key')  # 过期自动返回 None
```

#### `DeduplicationManager` - 去重管理
```python
dedup = DeduplicationManager()
if not dedup.is_duplicate(text):
    dedup.add(text)
```

#### `OutputManager` - 输出管理
```python
output = OutputManager(format='markdown')
output.save(items, 'output.md')
```

---

## 🔧 添加新平台

### 步骤 1: 创建爬虫类

```python
class NewPlatformCrawler(BaseCrawler):
    def __init__(self, config, cache, dedup):
        super().__init__(config, cache, dedup)
        self.platform_name = "新平台"
    
    def fetch(self) -> List[HotspotItem]:
        cache_key = "new_platform_hotspot"
        
        # 检查缓存
        if self.cache.is_valid(cache_key):
            return self.cache.get(cache_key)
        
        items = []
        try:
            # 1. 发送请求
            url = "https://api.example.com/hot"
            headers = self._get_headers()
            response = self.session.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            # 2. 解析数据
            data = response.json()
            for idx, item in enumerate(data['hot_list'], 1):
                title = item['title']
                
                # 3. 去重检查
                if self.dedup.is_duplicate(title):
                    continue
                
                # 4. 创建热点项
                hotspot_item = self._create_item(
                    title=title,
                    rank=idx,
                    hot_value=item.get('hot_value', ''),
                    url=item.get('url', ''),
                    platform=self.platform_name
                )
                items.append(hotspot_item)
                
                # 5. 添加到去重历史
                self.dedup.add(title)
            
            # 6. 缓存结果
            self.cache.set(cache_key, items)
            
        except Exception as e:
            logging.error(f"抓取新平台失败：{e}")
        
        return items
```

### 步骤 2: 注册爬虫

在 `HotspotCrawler._init_crawlers()` 中添加：

```python
# 新平台
if platform_config.get('new_platform', {}).get('enabled', False):
    crawlers['new_platform'] = NewPlatformCrawler(
        platform_config.get('new_platform', {}),
        self.cache,
        self.dedup
    )
```

### 步骤 3: 添加配置

在 `config.json` 中添加：

```json
{
  "platforms": {
    "new_platform": {
      "enabled": true,
      "name": "新平台",
      "url": "https://api.example.com/hot",
      "headers": {
        "User-Agent": "Mozilla/5.0..."
      },
      "request_interval": 300
    }
  }
}
```

---

## 🧪 运行测试

```bash
# 运行所有测试
python test_crawler.py

# 运行单个测试
python -m pytest test_crawler.py::test_cache -v
```

---

## 📊 数据格式

### HotspotItem 数据类

```python
@dataclass
class HotspotItem:
    title: str          # 标题
    rank: int           # 排名
    hot_value: str      # 热度值
    url: str            # 链接
    platform: str       # 平台名称
    timestamp: str      # 时间戳
    hash: str           # MD5 哈希 (用于去重)
```

### JSON 输出格式

```json
{
  "timestamp": "2025-03-19T17:00:00",
  "total": 150,
  "items": [
    {
      "title": "热点标题",
      "rank": 1,
      "hot_value": "500.0 万",
      "url": "https://...",
      "platform": "微博热搜",
      "timestamp": "2025-03-19 17:00:00",
      "hash": "abc123..."
    }
  ]
}
```

---

## 🔍 调试技巧

### 1. 启用详细日志

在 `config.json` 中设置：

```json
{
  "logging": {
    "level": "DEBUG"
  }
}
```

### 2. 禁用缓存测试

```python
crawler.cache.ttl = 0  # 设置缓存立即过期
```

### 3. 单平台测试

```bash
python hotspot_crawler.py --platform weibo --format json
```

### 4. 查看缓存文件

```bash
cat cache/cache.json | jq
```

---

## ⚠️ 常见问题

### Q: 抓取失败，返回空数据
**A**: 检查以下几点：
1. 网络连接是否正常
2. Cookie 是否过期 (微博、B 站)
3. 请求频率是否过高
4. API 接口是否变化

### Q: 如何获取微博 Cookie？
**A**: 
1. 登录微博 (https://weibo.com/)
2. F12 打开开发者工具
3. Network 标签刷新页面
4. 复制任意请求的 Cookie 值
5. 粘贴到 `config.json` 的 `weibo.cookie` 字段

### Q: 缓存如何清除？
**A**: 
```bash
rm -rf cache/
```

### Q: 如何更改缓存时间？
**A**: 编辑 `config.json`：
```json
{
  "cache": {
    "ttl_seconds": 600  // 改为 10 分钟
  }
}
```

### Q: 输出格式如何切换？
**A**: 
```bash
# 命令行参数
python hotspot_crawler.py --format json

# 或修改 config.json
{
  "output": {
    "format": "json"
  }
}
```

---

## 🎯 性能优化

### 1. 并发抓取 (高级)

```python
import asyncio
import aiohttp

async def fetch_all(crawlers):
    async with aiohttp.ClientSession() as session:
        tasks = [crawler.fetch_async(session) for crawler in crawlers]
        results = await asyncio.gather(*tasks)
    return results
```

### 2. 增量更新

只抓取新出现的热点，减少数据处理量。

### 3. 数据库存储

使用 SQLite 或 MongoDB 存储历史数据：

```python
import sqlite3

conn = sqlite3.connect('hotspot.db')
cursor = conn.cursor()
cursor.execute('''
    CREATE TABLE IF NOT EXISTS hotspots (
        id INTEGER PRIMARY KEY,
        title TEXT,
        platform TEXT,
        timestamp DATETIME
    )
''')
```

---

## 📝 最佳实践

1. **遵守 robots.txt**: 检查各平台的 robots.txt
2. **控制频率**: 请求间隔至少 60 秒
3. **使用缓存**: 避免重复请求
4. **错误处理**: 捕获异常，记录日志
5. **数据安全**: 不要提交包含 Cookie 的配置文件
6. **合法使用**: 仅用于学习和研究

---

## 🔄 更新日志

### v1.0 (2025-03-19)
- ✅ 初始版本
- ✅ 支持 6 个平台
- ✅ 缓存和去重功能
- ✅ Markdown/JSON 输出
- ✅ 模块化设计

---

**作者**: 小柒 (Xiao Qi) 🎋
**许可证**: MIT
