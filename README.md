# ROE Query Application

这是一个用于查询股票ROE（净资产收益率）数据的Web应用。

## 功能特点

- 查询股票的ROE历史数据
- 计算ROE TTM（滚动12个月）值
- 可视化显示ROE TTM趋势图
- 保存查询历史记录
- 支持通过股票代码或名称查询

## 技术栈

- **后端框架**: Flask
- **数据处理**: Pandas
- **数据来源**: AKShare（从网络获取股票财务数据）
- **数据库**: SQLite（Python标准库，无需单独安装）
- **前端**: HTML, CSS, JavaScript（使用ECharts进行图表显示）

## 安装和运行

### 1. 克隆仓库

```bash
git clone https://github.com/bbfitman/roe_query.git
cd roe_query
```

### 2. 安装依赖

使用pip安装项目依赖：

```bash
pip install -r requirements.txt
```

### 3. 运行应用

```bash
python app.py
```

应用将在 `http://localhost:5000` 启动。

## 数据库说明

- 应用使用SQLite数据库，数据库文件名为 `stock_data.db`
- 数据库会在应用首次启动时自动创建
- 表结构包括：
  - `stock_info`: 存储股票基本信息
  - `financial_data`: 存储财务数据（ROE）
  - `query_history`: 存储查询历史

### 数据获取机制

- 当用户首次查询某只股票时，应用会从网络获取该股票的ROE数据
- 获取的数据会自动存入数据库中
- 后续查询会优先从数据库获取数据，减少网络请求
- 数据会定期更新（默认7天更新一次）
- 用户可以通过勾选"强制更新"选项手动获取最新数据

## 使用说明

1. 在首页的搜索框中输入股票代码或名称
2. 点击"查询"按钮获取ROE数据
3. 可以选择勾选"强制更新"获取最新数据
4. 查看ROE历史数据表格和ROE TTM趋势图
5. 查看最近的查询历史记录

## 注意事项

- 应用需要联网获取股票数据
- 首次查询可能需要较长时间，因为需要从网络获取数据
- SQLite数据库文件不会被上传到GitHub，每个用户在运行应用时会自动创建自己的数据库

## 项目结构

```
roe_query/
├── app.py              # 主应用程序
├── test_db.py          # 数据库测试脚本
├── requirements.txt    # 项目依赖
├── README.md           # 项目说明文档
├── .gitignore          # Git忽略文件配置
├── stock_data.db       # SQLite数据库文件（自动创建，不会上传到GitHub）
└── templates/          # HTML模板文件
    ├── index.html      # 首页模板
    └── result.html     # 查询结果模板
```

## 更新日志

- v1.0: 初始版本，实现基本的ROE查询和可视化功能

## 许可证

MIT License