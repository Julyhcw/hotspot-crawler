# 🔥 多平台热点新闻爬虫

一个支持多平台的热点新闻抓取工具，具有缓存、去重和灵活输出功能。

## ✨ 功能特性

- **多平台支持**: 微博、知乎、百度、B 站、抖音 (需 API)、今日头条 (需 API)
- **缓存机制**: 避免频繁请求，支持自定义 TTL
- **智能去重**: 基于 MD5 的内容去重
- **灵活输出**: 支持 Markdown 和 JSON 格式
- **模块化设计**: 每个平台独立爬虫模块，易于扩展
- **配置驱动**: 通过 JSON 配置文件管理所有参数

## 📦 安装

```bash
# 创建虚拟环境 (可选)
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 🚀 快速开始

```bash
# 使用默认配置运行
python hotspot_crawler.py

# 指定配置文件
python hotspot_crawler.py --config config.json

# 指定输出格式
python hotspot_crawler.py --format json

# 指定输出文件名
python hotspot_crawler.py --output my_hotspot.md

# 只抓取特定平台 (需要在配置中启用)
python hotspot_crawler.py --platform weibo
```

## 📋 平台支持状态

| 平台 | 状态 | 说明 |
|------|------|------|
| 微博热搜 | ✅ 可用 | 需要 Cookie 获取完整数据 |
| 知乎热榜 | ✅ 可用 | API 较稳定 |
| 百度热搜 | ✅ 可用 | 需要解析 HTML 中的 JSON |
| B 站热门 | ✅ 可用 | API 相对稳定 |
| 抖音热点 | ⚠️ 需 API | 需要 API Key 或登录 Cookie |
| 今日头条 | ⚠️ 需 API | 需要 API Key |

## 🔧 配置说明

编辑 `config.json` 文件：

```json
{
  "cache": {
    "enabled": true,          // 是否启用缓存
    "ttl_seconds": 300,       // 缓存过期时间 (秒)
    "cache_dir": "cache"      // 缓存目录
  },
  "output": {
    "format": "markdown",     // 输出格式：markdown 或 json
    "output_dir": "output"    // 输出目录
  },
  "platforms": {
    "weibo": {
      "enabled": true,        // 是否启用该平台
      "cookie": "YOUR_COOKIE" // 微博 Cookie (可选但推荐)
    },
    "zhihu": {
      "enabled": true
    },
    "baidu": {
      "enabled": true
    },
    "bilibili": {
      "enabled": true
    },
    "douyin": {
      "enabled": false,       // 默认禁用，需要 API
      "api_key": "YOUR_API_KEY"
    },
    "toutiao": {
      "enabled": false,       // 默认禁用，需要 API
      "api_key": "YOUR_API_KEY"
    }
  }
}
```

## 📁 项目结构

```
hotspot-crawler/
├── hotspot_crawler.py      # 主程序
├── config.json             # 配置文件
├── requirements.txt        # 依赖列表
├── README.md               # 说明文档
├── cache/                  # 缓存目录 (自动生成)
│   ├── cache.json
│   └── dedup_history.json
└── output/                 # 输出目录 (自动生成)
    └── hotspot_YYYYMMDD_HHMMSS.md
```

## 🛡️ 反爬策略说明

### 微博
- **策略**: Cookie 验证、频率限制
- **应对**: 配置 Cookie，设置请求间隔 (60 秒)
- **获取 Cookie**: 登录微博后从浏览器开发者工具复制

### 知乎
- **策略**: API 频率限制、登录验证
- **应对**: 请求间隔 300 秒，可配置 Cookie
- **注意**: 未登录状态下部分数据可能受限

### 百度
- **策略**: 动态渲染、反爬验证
- **应对**: 解析 HTML 中的 JSON 数据，设置 User-Agent
- **注意**: 百度热搜页面结构可能变化

### B 站
- **策略**: Cookie 验证、频率限制
- **应对**: 设置 Referer，请求间隔 300 秒
- **注意**: 部分视频需要登录才能查看

### 抖音
- **策略**: 严格反爬、API 认证
- **应对**: 需要官方 API Key 或登录 Cookie
- **建议**: 使用官方开放平台 API

### 今日头条
- **策略**: 严格反爬、API 认证
- **应对**: 需要官方 API Key
- **建议**: 使用头条开放平台 API

## 📝 输出示例

### Markdown 格式

```markdown
# 🔥 热点新闻排行榜

生成时间：2025-03-19 16:57:00
总计：150 条

---

## 微博热搜

| 排名 | 标题 | 热度 | 链接 |
|------|------|------|------|
| 1 | 话题一 | 500.0 万 | https://... |
| 2 | 话题二 | 300.0 万 | https://... |

## 知乎热榜

| 排名 | 标题 | 热度 | 链接 |
|------|------|------|------|
| 1 | 问题一 | 5000 万热度 | https://... |
```

### JSON 格式

```json
{
  "timestamp": "2025-03-19T16:57:00",
  "total": 150,
  "items": [
    {
      "title": "热点标题",
      "rank": 1,
      "hot_value": "500.0 万",
      "url": "https://...",
      "platform": "微博热搜",
      "timestamp": "2025-03-19 16:57:00",
      "hash": "abc123..."
    }
  ]
}
```

## 🔌 扩展开发

添加新平台爬虫：

```python
class NewPlatformCrawler(BaseCrawler):
    def __init__(self, config, cache, dedup):
        super().__init__(config, cache, dedup)
        self.platform_name = "新平台"
    
    def fetch(self) -> List[HotspotItem]:
        # 实现抓取逻辑
        items = []
        # ...
        return items
```

然后在 `HotspotCrawler._init_crawlers()` 中注册。

## ⚠️ 注意事项

1. **合法使用**: 请遵守各平台的 robots.txt 和使用条款
2. **频率控制**: 不要频繁请求，避免被封 IP
3. **Cookie 安全**: 不要将包含个人信息的 Cookie 上传到公共仓库
4. **数据用途**: 仅供个人学习和研究使用

## 📄 许可证

MIT License

## 👤 作者

小柒 (Xiao Qi) 🎋

---

有问题欢迎反馈！
