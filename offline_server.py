"""Run the dashboard with only loopback socket connections allowed in this process."""
import socket
import os
import argparse
from unittest.mock import patch
from acceptance import guarded_connect
import uvicorn
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8730)
    options=parser.parse_args()
    os.environ["SALES_OFFLINE_GUARD"]="1"
    with patch.object(socket.socket,"connect",guarded_connect(socket.socket.connect)):
        uvicorn.run("app:app",host="127.0.0.1",port=options.port)
