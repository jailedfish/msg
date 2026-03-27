from socket import socket, AF_INET, SOCK_STREAM, SOCK_DGRAM
import threading

class Connection:
    def __init__(self):
        self.sock = socket(AF_INET, SOCK_STREAM)
        self.handler = None

    def with_address(self, addr: str, port: int):
        raise NotImplementedError()

    def with_handler(self, handler):
        self.handler = handler
        return self

    def close_socket(self):
        self.sock.close()

    # noinspection PyUnreachableCode
    def mainloop(self):
        raise NotImplementedError()

class Client(Connection):
    def with_address(self, addr: str, port: int):
        self.sock.connect((addr, port))
        return self

    def close_socket(self):
        try: # Try gracefull shutdown
            self.sock.sendall(b'quit')
        except: pass
        self.sock.close()

    def mainloop(self):
        if self.handler is None:
            raise ModuleNotFoundError('No handler')

        print('starting as CLIENT...')
        self.sock.recv(1024)  # wit for first 'hi' packet
        try:
            self.handler(('client', 0), self.sock)
        except OSError:
            print('Got connection error, stopping...')
        else:
            print('Handler leaved, closing socket...')
        finally:
            self.sock.close()

class Server(Connection):
    def with_address(self, addr: str, port: int):
        self.sock.bind((addr, port))
        self.sock.listen()
        return self

    def mainloop(self):
        if self.handler is None:
            raise ModuleNotFoundError('No handler')

        print('starting as SERVER...')
        while True:
            try:
                s, addr = self.sock.accept()
                s.sendall(b'hi')
                threading.Thread(target=self.handler, args=(addr, s), daemon=True).start()
            except OSError:
                print('Got connection error, stopping...')
                self.sock.close()
