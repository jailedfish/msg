from concurrent.futures import ThreadPoolExecutor, Future

from communications.main import Server

import sys
import select
import threading

def input(stop_event):
    """
    Не показывайте это ученикам, по сути это тот же input(), но его можно остановить через Event
    """
    line_buffer = []
    while not stop_event.is_set():
        # Check if stdin has data ready
        rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
        if rlist:
            ch = sys.stdin.read(1)
            if not ch:      # EOF on stdin
                stop_event.set()
                return None
            if ch == '\n':
                return ''.join(line_buffer)
            line_buffer.append(ch)
    return None

def fetch_results(s):
    while True:
        try:
            return s.recv(4096) 
        except BlockingIOError:
            continue



def handler(addr, s):
    print(f'Connection from {addr}')
    s.settimeout(.0)
    con_end_event = threading.Event()
    with ThreadPoolExecutor(5) as executor:
        remote: Future = executor.submit(fetch_results, s)
        local: Future = executor.submit(input, con_end_event)
        while True:
            if remote.done():
                if not remote.cancelled():
                    if not remote.result():
                        print('Client disconnected')
                        s.close()
                        local.cancel()
                        con_end_event.set()
                        return
                    
                    if 'quit' in remote.result().decode():
                        local.cancel()
                        s.close()
                        con_end_event.set()
                        print('got quit, exiting...')
                        return
                    
                    print(f'\n>> {remote.result().decode()}')
                    local.cancel()
                    local = executor.submit(input, s)
                remote = executor.submit(fetch_results, s)


            if local.done():
                if not local.cancelled():
                    print(f'sending {local.result()}...')
                    s.sendall(local.result().encode())
                local = executor.submit(input, s)

server = Server()
try:
    server = server.with_address('localhost', 4040).with_handler(handler)
    server.mainloop()
except KeyboardInterrupt:
    print('Exiting')
    server.close_socket()