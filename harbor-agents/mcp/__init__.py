"""This folder shares its name with the MCP Python SDK (`pip install mcp`).

So that both work - the SDK's `from mcp import ClientSession` and the course commands
`python -m mcp.server`, `mcp.check`, `mcp.register_toolbox`, `mcp.ask` - this file loads the real SDK under
the name `mcp`, and runs our server.py or check.py when you ask for them with -m.
Nothing to change here.
"""
import runpy, sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SDK = next(Path(p, "mcp") for p in sys.path
            if Path(p, "mcp", "__init__.py").is_file() and Path(p, "mcp").resolve() != _HERE)
__path__ = [str(_SDK)]                     # mcp.server, mcp.client ... come from the SDK
exec(compile((_SDK / "__init__.py").read_text(encoding="utf-8"), str(_SDK / "__init__.py"), "exec"))

_argv = getattr(sys, "orig_argv", [])
if "-m" in _argv and _argv[_argv.index("-m") + 1:][:1] in (["mcp.server"], ["mcp.check"], ["mcp.register_toolbox"], ["mcp.ask"]):
    _file = _HERE / (_argv[_argv.index("-m") + 1].split(".")[1] + ".py")
    sys.argv[0] = str(_file)
    runpy.run_path(str(_file), run_name="__main__")
    sys.exit(0)
