# Changelog

## 0.2.0

- Install one self-contained Luxsin package with `uvx luxsin-mcp`. No separate `luxsin-common` installation is required.
- GitHub users: replace the old two-subdirectory `--with` / `--from` configuration with `uvx --from git+https://github.com/allen2fuc/luxsin-mcp.git luxsin-mcp`. The former layout is archived at `legacy-dual-package`.
- Add BD9 FIR and virtual room support. B9 and BD9 report active, bypassed, disabled, unknown or conflicting room states. Missing firmware state no longer looks like a disabled room.
- Validate settings against device dependencies. PEQ bypass (type 10) is read-only.

PyPI 用户无需修改命令。GitHub 用户请移除旧的双目录安装配置，按中文 README 从仓库根目录安装。BD9 新增 FIR 和虚拟空间支持；状态缺失时不会自动假定虚拟空间已关闭。
