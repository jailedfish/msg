from concurrent.futures import ThreadPoolExecutor, Future

import socket

from communications.main import Connection, Client


def fetch_results(s):
    return s.recv(4096).decode()

def fetch_input(s):
    return input('> ')

def handler(addr, s: socket.socket):
    with ThreadPoolExecutor(5) as executor:
        remote: Future = executor.submit(fetch_results, s)
        local: Future = executor.submit(fetch_input, s)
        while True:
            if remote.done():
                if not remote.cancelled():
                    print(f'\n>> {remote.result()}')
                    local.cancel()
                    local = executor.submit(fetch_input, s)
                remote = executor.submit(fetch_results, s)

            if local.done():
                if not local.cancelled():
                    print(f'sending {local.result()}...')
                    s.sendall(local.result().encode())
                local = executor.submit(fetch_input, s)

client = Client()
try:
    client = client.with_address('localhost', 4040).with_handler(handler)
    client.mainloop()
except KeyboardInterrupt:
    print('Exiting')

    client.close_socket()