#!/usr/bin/env python3
"""A bad line for tests: forwards TCP to a server and misbehaves on request.
   python3 flaky.py 7812 7811 /tmp/line      listens on 7812, forwards to 7811
What the file says decides: "hold" swallows everything without closing (a dead line nobody has noticed yet),
"cut" closes all connections and takes no new ones, anything else forwards."""
import pathlib, select, socket, sys, time

listen, to, ctl = int(sys.argv[1]), int(sys.argv[2]), pathlib.Path(sys.argv[3])
ctl.write_text("")
srv = socket.create_server(("127.0.0.1", listen))
pairs = {}

def drop(s):
    for x in (s, pairs.get(s)):
        if x:
            pairs.pop(x, None)
            x.close()

while True:
    mode = ctl.read_text().strip()
    if mode == "cut":
        for s in list(pairs):
            drop(s)
    for s in select.select([srv, *pairs], [], [], 0.05)[0]:
        if s is srv:
            a = srv.accept()[0]
            if mode == "cut":
                a.close()
                continue
            b = socket.create_connection(("127.0.0.1", to))
            pairs[a], pairs[b] = b, a
        elif s in pairs:
            try:
                data = s.recv(65536)
                if not data:
                    drop(s)
                elif mode != "hold":
                    pairs[s].sendall(data)
            except OSError:
                drop(s)
