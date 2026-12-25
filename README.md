# Luxsin MCP Server

**English** · [简体中文](README.zh-CN.md)

Read and control Luxsin B9, BD9, BH9, X8, and X9 devices through MCP. The server receives MCP calls over stdio and communicates with devices over HTTP. The distribution includes the model definitions and options.

```text
MCP client <-- stdio --> Luxsin MCP Server <-- HTTP --> Luxsin device
```

Ask your MCP client “What is the current volume in dB?”, “Set the volume to -45.5 dB,” or “List the PEQ presets.”

## Install from PyPI

Run `uvx luxsin-mcp` or add the configuration below to your MCP client. uvx installs the server and its dependencies from PyPI. Luxsin MCP requires Python 3.13 or later.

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

## Install from GitHub

Starting with 0.2.0, install from the repository root. Replace the old `--with` and both `#subdirectory` arguments with the configuration below. PyPI users need no changes.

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

To pin a release, append `@v0.2.0` to `.git`. The `legacy-dual-package` tag preserves the old layout. See the [changelog](CHANGELOG.md).

## Run from local source

In the project root containing `pyproject.toml`, use Python 3.13 or later.

```sh
uv sync
uv run luxsin-mcp
```

In your MCP client, try “Connect to the Luxsin device at 192.168.9.130.” The client calls `luxsin_api_connect` with `{"ip":"192.168.9.130"}`. HTTP defaults to port 80, which you can override with `port`. Once the connection check succeeds, subsequent calls use that address until you switch devices or restart the MCP process. The optional `LUXSIN_DEVICE_URL` environment variable sets a default device.

Example stdio MCP client configuration follows.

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

## Tools

| Tool | Purpose |
| --- | --- |
| `luxsin_api_connect` | Check connectivity via `/msgCount` and switch devices by IP address and optional port |
| `luxsin_api_identity` | Read device identity and MAC address |
| `luxsin_api_schema` | Look up device fields, PEQ schemas, and options by model |
| `luxsin_api_status` | Read device status, including volume in dB |
| `luxsin_api_msg_count` / `luxsin_api_refresh` | Read the message count or send a refresh notification |
| `luxsin_api_set_volume` | Set volume in 0.5 dB increments |
| `luxsin_api_settings` | Update supported settings in one call, such as input, output, or DSP toggles |
| `luxsin_api_peq_list` | Get a PEQ snapshot and all presets, decoding filter lists returned as JSON strings |
| `luxsin_api_peq_select` | Select a preset by zero-based index |
| `luxsin_api_peq_save` / `luxsin_api_peq_remove` | Save, update, or delete presets by name |

On B9 and BD9, `virtual_room_status` reports `active`, `bypassed`, `disabled`, `unknown` or `conflict`. FIR requires ordinary audio processing, which cannot run alongside virtual room processing. If required state is missing, check the firmware rather than guessing switch values.
