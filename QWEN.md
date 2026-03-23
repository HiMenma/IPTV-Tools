# IPTV-Tools

A comprehensive toolset for searching, parsing, validating, and managing IPTV sources (m3u, m3u8).

## Project Overview

IPTV-Tools 是一个用于搜索、解析、验证和管理 IPTV 源（m3u/m3u8）的综合工具集。项目采用 Python 后端 + React 前端的架构，支持多源抓取、异步流验证、本地数据库缓存和 Web 界面管理。

### 核心功能

- **多源搜索**：从 GitHub、IPTV-org、网络搜索等多个来源抓取 IPTV 频道
- **M3U 解析**：基于正则键的 robust M3U/M3U8 文件解析器
- **流验证**：异步并发检查流媒体链接的可用性和延迟
- **本地缓存**：SQLite 数据库存储搜索结果，支持快速本地搜索
- **Web 界面**：React + Vite 前端，提供搜索、浏览、导出功能
- **API 服务**：FastAPI 后端，提供搜索、统计、导出接口

### 技术栈

**后端 (Python 3.12)**
- `typer` - CLI 框架
- `httpx` - 异步 HTTP 客户端
- `sqlalchemy` + `aiosqlite` - 异步数据库 ORM
- `fastapi` - Web API 框架
- `rich` - 终端美化输出
- `m3u8` - M3U8 解析
- `beautifulsoup4` - HTML 解析

**前端 (React 19 + TypeScript)**
- `vite` - 构建工具
- `react` 19 - UI 框架
- `tailwindcss` - 样式
- `axios` - HTTP 客户端
- `lucide-react` - 图标库

## 项目结构

```
IPTV-Tools/
├── src/
│   ├── main.py          # CLI 入口
│   ├── core/            # 核心模型和解析器
│   │   ├── models.py    # IPTVChannel, IPTVPlaylist 数据类
│   │   └── parser.py    # M3U 文件解析
│   ├── scraper/         # 抓取器模块
│   │   ├── base.py      # 抓取器基类
│   │   ├── github.py    # GitHub 源抓取
│   │   ├── iptv_org.py  # IPTV-org 抓取
│   │   └── web_search.py# 网络搜索抓取
│   ├── validator/       # 验证模块
│   │   └── checker.py   # 流媒体链接验证
│   ├── storage/         # 存储模块
│   │   └── database.py  # SQLite 数据库操作
│   └── api/             # Web API
│       ├── web.py       # FastAPI 应用
│       └── exporter.py  # 导出功能
├── web/                 # React 前端
├── tests/               # 测试目录
├── channels.csv         # IPTV 频道元数据 (38k+ 条)
├── iptv.db              # SQLite 数据库
└── results.m3u          # 导出的 M3U 文件
```

## 构建和运行

### 环境要求

- Python 3.12+
- Node.js 18+ (用于前端)
- [uv](https://github.com/astral-sh/uv) (推荐的 Python 包管理器)

### 安装依赖

```bash
# 后端依赖
uv pip install -r requirements.txt

# 前端依赖
cd web && npm install
```

### 运行命令

**CLI 使用**

```bash
# 搜索频道（多源）
PYTHONPATH=. uv run python src/main.py search "Sports" --check

# 搜索并导出到 M3U 文件
PYTHONPATH=. uv run python src/main.py search "News" -o results.m3u

# 仅搜索本地数据库
PYTHONPATH=. uv run python src/main.py search "F1" --local

# 解析本地 M3U 文件
PYTHONPATH=. uv run python src/main.py parse yourfile.m3u --check
```

**Web 服务**

```bash
# 启动后端 API (http://localhost:8000)
PYTHONPATH=. uv run python src/api/web.py

# 启动前端开发服务器 (http://localhost:5173)
cd web && npm run dev
```

### 测试

```bash
# 运行测试（待完善）
pytest tests/
```

## 开发规范

### 代码风格

- 后端：遵循 PEP 8，使用 type hints
- 前端：TypeScript 严格模式，ESLint 检查
- 使用 `rich` 库美化 CLI 输出

### 架构模式

- **模块化设计**：scraper/validator/storage 分离，便于扩展
- **异步优先**：所有 I/O 操作使用 async/await
- **数据模型**：使用 dataclass 定义核心数据结构
- **数据库**：SQLAlchemy ORM，异步会话管理

### 测试实践

- 测试目录：`tests/`
- 当前测试覆盖较少，建议添加单元测试

### 贡献指南

1. 保持模块间低耦合
2. 新增抓取器需继承 `scraper/base.py` 基类
3. 数据库变更需更新 `storage/database.py` 模型
4. API 端点统一在 `api/web.py` 注册

## 数据模型

### IPTVChannel

```python
@dataclass
class IPTVChannel:
    name: str              # 频道名称
    url: str               # 流媒体 URL
    group_title: str       # 分类（如 Sports, News）
    logo: str              # Logo URL
    extra_metadata: dict   # 额外元数据（延迟、内容类型等）
```

### IPTVPlaylist

```python
@dataclass
class IPTVPlaylist:
    channels: List[IPTVChannel]
```

## API 端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/stats` | GET | 获取统计信息（总频道数、有效频道数） |
| `/api/search?q=` | GET | 搜索频道 |
| `/api/export?q=` | GET | 导出 M3U 文件 |

## 许可证

MIT License © 2026 Menma
