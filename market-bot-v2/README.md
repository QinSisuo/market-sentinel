# Market Bot V2 - 重构版本

这是基于原始 `bot_1m_binance.py` 重构的模块化版本，保持了原有的所有功能和逻辑。

## 项目结构

```
market-bot-v2/
├── config/           # 配置管理
│   └── settings.py   # 环境变量配置
├── data/             # 数据层
│   ├── database.py   # 数据库操作
│   └── fetchers.py   # 数据获取
├── detection/        # 检测层
│   └── patterns.py   # 技术形态检测
├── commands/         # 命令层
│   ├── parser.py     # 命令解析
│   └── discord_bot.py # Discord命令
├── monitoring/       # 监控层
│   └── loop.py       # 监控循环
├── main.py           # 主程序入口
├── .env.example      # 环境变量模板
├── requirements.txt  # 依赖包
└── README.md         # 说明文档
```

## 快速开始

1. **安装依赖**:
   ```bash
   pip install -r requirements.txt
   ```

2. **配置环境变量**:
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，填入你的Discord Bot Token
   ```

3. **运行机器人**:
   ```bash
   python main.py
   ```

## 功能特性

- ✅ 完全保持原始版本的所有功能
- ✅ 支持加密货币（Binance）和股票（Yahoo Finance）
- ✅ 1分钟K线监控和预警
- ✅ 支持急涨、急跌、锤子线检测
- ✅ 多时区支持（中国、美国、加密货币）
- ✅ 用户级别的冷却时间管理
- ✅ Discord命令交互

## 命令说明

- `!watch BTC-USD AAPL` - 添加监控品种
- `!unwatch BTC-USD` - 移除监控品种
- `!list` - 查看监控列表
- `!clear` - 清空监控列表
- `!patterns` - 查看当前检测规则

## 配置说明

所有配置通过环境变量进行，详见 `.env.example` 文件。

## 与原版本的区别

- **模块化设计**: 代码按功能分离到不同模块
- **更好的可维护性**: 每个模块职责清晰
- **保持原有逻辑**: 完全保持原始版本的功能和逻辑
- **易于扩展**: 可以轻松添加新的检测规则或数据源
