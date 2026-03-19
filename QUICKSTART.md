# ⚡ 快速开始指南

## 5 分钟上手

### 1️⃣ 安装依赖 (1 分钟)

```bash
cd hotspot-crawler
pip install -r requirements.txt
```

### 2️⃣ 配置 (可选，1 分钟)

编辑 `config.json`，添加微博 Cookie（可选）：

```json
{
  "platforms": {
    "weibo": {
      "cookie": "你的 Cookie"
    }
  }
}
```

**获取微博 Cookie**:
1. 访问 https://weibo.com/ 并登录
2. 按 F12 打开开发者工具
3. 刷新页面，复制任意请求的 Cookie

### 3️⃣ 运行 (1 分钟)

```bash
python hotspot_crawler.py
```

### 4️⃣ 查看结果 (1 分钟)

```bash
ls output/
cat output/hotspot_*.md
```

---

## 🎯 常用命令

```bash
# 使用 JSON 格式输出
python hotspot_crawler.py --format json

# 指定输出文件
python hotspot_crawler.py --output today.md

# 只抓取知乎
python hotspot_crawler.py --platform zhihu

# 查看详细日志
python hotspot_crawler.py 2>&1 | grep INFO
```

---

## 📁 输出说明

运行后会在 `output/` 目录生成文件：

```
output/
└── hotspot_20250319_170000.md  # 或 .json
```

文件格式由 `config.json` 中的 `output.format` 决定。

---

## ⚠️ 常见问题

### Q: 提示缺少依赖？
```bash
pip install requests beautifulsoup4 lxml
```

### Q: 没有抓取到数据？
- 检查网络连接
- 检查 Cookie 是否过期
- 查看 `crawler.log` 日志文件

### Q: 如何清除缓存？
```bash
rm -rf cache/
```

---

## 📚 更多文档

- `README.md` - 完整使用说明
- `DEVELOPMENT.md` - 开发指南
- `PLATFORM_ANALYSIS.md` - 平台分析
- `SUMMARY.md` - 项目总结

---

**就这么简单！开始抓取热点新闻吧！** 🚀
