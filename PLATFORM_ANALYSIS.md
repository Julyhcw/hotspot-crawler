# 平台反爬策略与 API 分析

## 📊 总览

| 平台 | 难度 | 需要 API | 稳定性 | 备注 |
|------|------|----------|--------|------|
| 微博 | ⭐⭐⭐ | Cookie | 中 | 需要登录 Cookie |
| 知乎 | ⭐⭐ | 否 | 高 | API 较稳定 |
| 百度 | ⭐⭐⭐ | 否 | 中 | 需解析 HTML |
| B 站 | ⭐⭐ | Cookie | 高 | API 稳定 |
| 抖音 | ⭐⭐⭐⭐⭐ | 是 | - | 严格反爬 |
| 头条 | ⭐⭐⭐⭐⭐ | 是 | - | 严格反爬 |

---

## 1️⃣ 微博热搜

### API 接口
```
GET https://weibo.com/ajax/side/hotSearch
```

### 请求头
```json
{
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
  "Referer": "https://weibo.com/",
  "Cookie": "YOUR_COOKIE_HERE"
}
```

### 响应示例
```json
{
  "ok": 1,
  "data": {
    "realtime": [
      {
        "note": "热点话题",
        "num": 5000000,
        "icon": "hot"
      }
    ]
  }
}
```

### 反爬策略
- ✅ Cookie 验证
- ✅ 频率限制 (约 60 秒/次)
- ✅ 登录状态检测
- ⚠️ 部分热搜需要登录才能查看

### 获取 Cookie 方法
1. 打开微博并登录
2. F12 打开开发者工具
3. Network 标签刷新页面
4. 复制任意请求的 Cookie

---

## 2️⃣ 知乎热榜

### API 接口
```
GET https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50&desktop=true
```

### 请求头
```json
{
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
  "Referer": "https://www.zhihu.com/hot"
}
```

### 响应示例
```json
{
  "data": [
    {
      "target": {
        "title": "问题标题",
        "url": "/question/123456"
      },
      "detail_text": "5000 万热度"
    }
  ]
}
```

### 反爬策略
- ✅ 频率限制 (约 300 秒/次)
- ✅ 登录后可获取更多数据
- ⚠️ 未登录状态下部分数据受限

### 注意事项
- API 相对稳定
- 建议设置合理的请求间隔

---

## 3️⃣ 百度热搜

### 接口
```
GET https://top.baidu.com/board?tab=realtime
```

### 请求头
```json
{
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
```

### 数据解析
百度热搜页面使用 SSR 渲染，JSON 数据嵌入在 HTML 的 `<script>` 标签中：

```html
<script>
  window.__SSR_DATA__ = {"cards": [{"content": [...]}]};
</script>
```

需要使用 BeautifulSoup 解析 HTML 并提取 JSON 数据。

### 响应数据结构
```json
{
  "cards": [
    {
      "content": [
        {
          "word": "热点词",
          "hot-score": 1234567,
          "rawUrl": "https://..."
        }
      ]
    }
  ]
}
```

### 反爬策略
- ✅ 动态渲染
- ✅ 频率限制
- ⚠️ 页面结构可能变化

---

## 4️⃣ B 站热门

### API 接口
```
GET https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all&ps=50
```

### 请求头
```json
{
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
  "Referer": "https://www.bilibili.com/"
}
```

### 响应示例
```json
{
  "code": 0,
  "data": {
    "list": [
      {
        "title": "视频标题",
        "bvid": "BV1xxx",
        "short_link_v2": "https://b23.tv/xxx",
        "stat": {
          "view": 1000000
        }
      }
    ]
  }
}
```

### 反爬策略
- ✅ Cookie 验证 (部分数据)
- ✅ 频率限制
- ⚠️ 需要 Referer

### 注意事项
- API 相对稳定
- 部分视频需要登录才能查看完整信息

---

## 5️⃣ 抖音热点 🔒

### 状态：需要 API Key

抖音有严格的反爬机制，不建议直接爬取。

### 官方 API
- 抖音开放平台：https://open.douyin.com/
- 需要申请开发者账号
- 需要 OAuth 2.0 认证

### 替代方案
1. 使用官方开放平台 API
2. 手动复制热点榜单
3. 使用第三方数据服务 (如飞瓜数据等)

### 不推荐的原因
- ❌ 严格的设备指纹检测
- ❌ 复杂的签名算法
- ❌ 频繁的验证码
- ❌ 法律风险

---

## 6️⃣ 今日头条 🔒

### 状态：需要 API Key

今日头条有非常严格的反爬机制。

### 官方 API
- 头条开放平台：https://open.oceanengine.com/
- 需要企业认证
- 需要 API Key 和签名

### 替代方案
1. 使用官方开放平台 API
2. 手动复制热点榜单
3. 使用第三方数据服务

### 不推荐的原因
- ❌ 严格的 IP 封禁
- ❌ 复杂的反爬验证
- ❌ 需要登录和 Cookie
- ❌ 法律风险

---

## 🛡️ 通用反爬应对策略

### 1. 请求头设置
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://example.com/",
    "Accept": "application/json",
    "Accept-Language": "zh-CN,zh;q=0.9"
}
```

### 2. 请求间隔
```python
import time
time.sleep(60)  # 至少 60 秒间隔
```

### 3. 使用缓存
```python
# 使用本地缓存避免重复请求
cache.set(key, data, ttl=300)
```

### 4. 代理 IP (可选)
```python
proxies = {
    "http": "http://proxy:port",
    "https": "http://proxy:port"
}
```

### 5. Cookie 管理
- 定期更新 Cookie
- 不要分享个人 Cookie
- 使用专用账号

---

## 📝 最佳实践

1. **遵守 robots.txt**: 检查各平台的 robots.txt 文件
2. **控制频率**: 不要频繁请求，建议 5-10 分钟一次
3. **使用缓存**: 避免重复请求相同数据
4. **合法使用**: 仅用于个人学习和研究
5. **标注来源**: 使用数据时标注来源
6. **注意隐私**: 不要收集和存储用户个人信息

---

## 🔗 相关资源

- 微博开放平台：https://open.weibo.com/
- 知乎开放平台：https://open.zhihu.com/
- 百度开放平台：https://open.baidu.com/
- B 站开放平台：https://open.bilibili.com/
- 抖音开放平台：https://open.douyin.com/
- 头条开放平台：https://open.oceanengine.com/

---

**最后更新**: 2025-03-19
**作者**: 小柒 (Xiao Qi) 🎋
