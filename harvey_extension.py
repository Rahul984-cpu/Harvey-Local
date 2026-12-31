"""Register the local workflow as a Harvey/Sellbird CLI extension."""
from pathlib import Path
import uvicorn

def configure(parser):
    parser.add_argument("--port",type=int,default=8730)
    def start(args):
        from app import app
        uvicorn.run(app,host="127.0.0.1",port=args.port)
    return start

def install(registry):
    registry.add_cli_command("local-desk",configure,help="Open the on-device multi-product sales desk")
