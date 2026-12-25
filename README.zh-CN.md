# Luxsin MCP Server

[English](README.md) · **简体中文**

通过 MCP 读取和控制 Luxsin B9、BD9、BH9、X8、X9 的设备状态、音量和 PEQ。服务通过 stdio 接收 MCP 调用，通过 HTTP 访问设备。公开发行包内置机型定义和枚举。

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

从 0.2.0 起，直接从仓库根目录安装。旧配置请移除 `--with` 和两个 `#subdirectory` 参数，改用以下配置。PyPI 用户无需修改。

```json
{
  "mcpServers": {
    "luxsin": {
      "command": "uvx",
      "args": [
        "--python", "3.13",
        "--from", "git+https://github.com/allen2fuc/luxsin-mcp.git",
        "luxsin-mcp"
      ]
    }
  }
}
```

如需固定版本，在 `.git` 后追加 `@v0.2.0`。旧版双目录结构归档于 `legacy-dual-package` 标签。详见 [更新记录](CHANGELOG.md)。

## 从本地源码启动

进入包含 `pyproject.toml` 的项目根目录，使用 Python 3.13 或更高版本。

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

B9 和 BD9 的 `virtual_room_status` 表示生效、被旁路、禁用、未知或冲突。普通 FIR 需要开启普通音效；普通音效与虚拟空间互斥。旧固件未上报所需状态时，请检查固件，不要猜测开关值。
