# Luxsin MCP Server

[English](README.md) · **简体中文**

通过 MCP 读取和控制 Luxsin B9、X8、X9 的设备状态、音量和 PEQ。服务通过 stdio 接收 MCP 调用，通过 HTTP 访问设备。机型和枚举来自 `luxsin-common/static/schemas`。

```text
MCP 客户端 <-- stdio --> Luxsin MCP Server <-- HTTP --> Luxsin 设备
```

例如可以问「当前音量是多少 dB？」、「把音量设成 -45.5 dB」或「列出设备的 PEQ 预设」。

## 从 PyPI 安装

运行 `uvx luxsin-mcp`，或将下方配置添加到 MCP 客户端。uvx 会从 PyPI 安装服务及其依赖。Luxsin MCP 需要 Python 3.13 或更高版本。

```json
{
  "mcpServers": {
    "luxsin": {
      "command": "uvx",
      "args": ["luxsin-mcp"]
    }
  }
}
```

## 从 GitHub 安装

浏览器地址包含 `/tree/main/luxsin-mcp`。下方 uvx 配置使用 Git 仓库地址，再通过 `#subdirectory=` 指定各软件包所在的子目录。 [在 GitHub 查看 MCP 服务源码](https://github.com/allen2fuc/luxsin-mcp/tree/main/luxsin-mcp)

从 GitHub 仓库 `allen2fuc/luxsin-mcp` 安装。`--with` 从仓库的 `luxsin-common/` 子目录安装依赖，`--from` 从同一仓库的 `luxsin-mcp/` 子目录安装 MCP 服务。

```json
{
  "mcpServers": {
    "luxsin": {
      "command": "uvx",
      "args": [
        "--python", "3.13",
        "--with", "git+https://github.com/allen2fuc/luxsin-mcp.git#subdirectory=luxsin-common",
        "--from", "git+https://github.com/allen2fuc/luxsin-mcp.git#subdirectory=luxsin-mcp",
        "luxsin-mcp"
      ]
    }
  }
}
```

有发布标签后，可以在两处 `.git` 和 `#subdirectory` 之间加同一个标签，例如 `.git@v0.1.0#subdirectory=luxsin-mcp`，以固定安装版本。

## 从本地源码启动

在包含 `luxsin-common` 的 monorepo 中进入 `luxsin-mcp` 目录，使用 Python 3.13 或更高版本。

```sh
uv sync
uv run luxsin-mcp
```

启动后，可以在 MCP 客户端输入「连接 Luxsin 设备 192.168.9.130」。客户端调用 `luxsin_api_connect`，传入 `{"ip":"192.168.9.130"}`。HTTP 默认使用 80 端口，也可以传入 `port`。连接检查通过后，后续工具使用该地址，直到再次切换或重启 MCP 进程。可选的 `LUXSIN_DEVICE_URL` 环境变量用于设置默认设备。

stdio MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "luxsin": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/luxsin-mcp", "run", "luxsin-mcp"]
    }
  }
}
```

## 工具

| 工具 | 用途 |
| --- | --- |
| `luxsin_api_connect` | 使用 /msgCount 检查连接，可传入 IP 和端口切换设备 |
| `luxsin_api_identity` | 读取设备标识和 MAC |
| `luxsin_api_schema` | 按机型查询设备字段、PEQ schema 和选项 |
| `luxsin_api_status` | 读取设备状态，含音量的 dB 换算 |
| `luxsin_api_msg_count` / `luxsin_api_refresh` | 读取消息计数或发送更新通知 |
| `luxsin_api_set_volume` | 以 0.5 dB 为步长设定音量 |
| `luxsin_api_settings` | 批量更新当前机型支持的设置，例如输入、输出或 DSP 开关 |
| `luxsin_api_peq_list` | 查询 PEQ 快照和全部预设，设备以 JSON 字符串返回的滤波器列表会展开 |
| `luxsin_api_peq_select` | 使用从 0 开始的索引选择预设 |
| `luxsin_api_peq_save` / `luxsin_api_peq_remove` | 按名称保存、更新或删除预设 |
