#!/bin/bash
# starts the server; log in run/server.log (written anew at each start)
exec python3 serve.py --cards 0,1,2,3 --port 8000 > run/server.log 2>&1
