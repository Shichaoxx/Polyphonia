# Polyphonia 开发约定 / Contributor & Agent Guide

项目定位、模块分工与安全不变量见 [DESIGN.md](DESIGN.md) 与 [README.md](README.md)。

- 源码在 `src/polyphonia/`，前端控制台静态资源在 `src/polyphonia/web/`，离线测试在 `tests/`，声明式外部工具适配器示例在 `adapters/`。
- 所有自写脚本、源码与配置注释使用**中英对照（中文优先）**。
- 零重依赖原则：核心控制面、MCP stdio 服务、A2A Agent Card 与本地 HTTP API 仅依赖 Python 3.11+ 标准库与 `PyYAML`（不要求额外安装重量级框架）。
- 离线测试入口：`python3 -m unittest discover -s tests -v`。
- 禁止在仓库中提交任何真实主机密钥、token、个人路径或私密配置；统一以 `polyphonia.example.yaml` 作为公开模板。
