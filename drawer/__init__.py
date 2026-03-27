import datetime
import ipaddress
import threading
import time
import tkinter as tk
from enum import Enum
from tkinter.ttk import Entry, Button, Radiobutton, Label
import queue   # <-- Added for message queue

from communications.main import Client, Server

server_mode = False
status_text = ''

DEFAULT_PORT = 4040

class OpponentCapability(Enum):
    NO_ERROR = "All fine!"
    BAD_ADDR = "Typo in IP address"
    CON_ERROR = "Connection error, firewall issue or server just don't running"
    NO_NICK = "Please enter a nickname"
    START_SC = "Successfully started"

class PlaceholderEntry(tk.Entry):
    def __init__(self, master=None, placeholder="Hint", **kwargs):
        super().__init__(master, **kwargs)
        self.placeholder = placeholder
        self.insert(0, self.placeholder)
        self.config(fg='grey')
        self.bind('<FocusIn>', self._clear_placeholder)
        self.bind('<FocusOut>', self._add_placeholder)

    def _clear_placeholder(self, event):
        if self.get() == self.placeholder:
            self.delete(0, tk.END)
            self.config(fg='black')

    def _add_placeholder(self, event):
        if not self.get():
            self.insert(0, self.placeholder)
            self.config(fg='grey')

import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime

class MessengerApp:
    def __init__(self, root):
        self.callback = None
        self.root = root
        self.root.geometry("500x400")

        # 1. Message history (scrolled text widget)
        self.history = scrolledtext.ScrolledText(
            root, wrap=tk.WORD, width=60, height=15, state=tk.DISABLED
        )
        self.history.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        # Configure tags for formatting messages
        self.history.tag_config("author", foreground="blue", font=("Arial", 10, "bold"))
        self.history.tag_config("timestamp", foreground="gray", font=("Arial", 8))
        self.history.tag_config("message", font=("Arial", 10))

        # 2. Input area: entry + send button
        input_frame = tk.Frame(root)
        input_frame.pack(padx=10, pady=10, fill=tk.X)

        self.msg_entry = PlaceholderEntry(input_frame, width=40)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.msg_entry.bind("<Return>", lambda e: self.send_message())

        self.send_btn = tk.Button(input_frame, text="Send", command=self.send_message)
        self.send_btn.pack(side=tk.RIGHT)

        self.scroll_to_bottom()

    def add_message(self, author, timestamp, text):
        """Insert a formatted message into the history."""
        self.history.config(state=tk.NORMAL)
        # Insert author and timestamp on one line
        self.history.insert(tk.END, f"{author} ", "author")
        self.history.insert(tk.END, f"[{timestamp}]\n", "timestamp")
        # Insert the message text
        self.history.insert(tk.END, f"{text}\n\n", "message")
        self.history.config(state=tk.DISABLED)
        self.scroll_to_bottom()

    def with_send_callback(self, callback):
        self.callback = callback
        return self

    def scroll_to_bottom(self):
        self.history.see(tk.END)

    def send_message(self):
        """Handle sending a new message."""
        msg_text = self.msg_entry.get().strip()
        if not msg_text:
            return
        
        # Generate current timestamp
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        self.add_message("You", now, msg_text)

        # Clear the entry
        self.msg_entry.delete(0, tk.END)

        if self.callback:
            self.callback(msg_text)


class Message:
    def __init__(self, message: str, author: str, time: datetime.datetime) -> None:
        self.message = message
        self.author = author
        self.time = time

# New client handler that uses the GUI
def client_gui_handler(addr, sock, app, send_queue):
    """
    Handles the client connection, displaying received messages in the GUI
    and sending messages from the GUI's queue.
    """
    sock.settimeout(0.0)  # non‑blocking
    while True:
        # 1. Check for incoming data
        try:
            data = sock.recv(4096)
            if data.decode() == 'quit':
                break
            if not data:
                # Connection closed by server
                app.root.after(0, app.add_message,
                               "System", datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                               "Connection closed by server")
                break
            print(data)
            author, msg = data.decode().split(':')
            # Display received message in GUI thread
            app.root.after(0, app.add_message,
                           author, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                           msg)
        except BlockingIOError:
            pass  # no data right now
        except Exception as e:
            print(f"Receive error: {e}")
            break

        # 2. Check for outgoing messages
        try:
            msg = send_queue.get_nowait()
            if msg == 'quit':
                break
            sock.sendall(msg.encode())
        except queue.Empty:
            pass

        # Avoid busy loop
        time.sleep(0.01)

    # Clean up
    sock.close()

def server_gui_handler(addr, sock, app, send_queue):
    """
    Handles the client connection, displaying received messages in the GUI
    and sending messages from the GUI's queue.
    """
    sock.settimeout(0.0)  # non‑blocking
    while True:
        # 1. Check for incoming data
        try:
            data = sock.recv(4096)
            if data.decode() == 'quit':
                break
            if not data:
                # Connection closed by server
                app.root.after(0, app.add_message,
                               "System", datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                               "Connection closed by server")
                break
            print(data)
            author, msg = data.decode().split(':')
            # Display received message in GUI thread
            app.root.after(0, app.add_message,
                           author, datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                           msg)
        except BlockingIOError:
            pass  # no data right now
        except Exception as e:
            print(f"Receive error: {e}")
            break

        # 2. Check for outgoing messages
        try:
            msg = send_queue.get_nowait()
            if msg == 'quit':
                break
            sock.sendall(msg.encode())
        except queue.Empty:
            pass

        # Avoid busy loop
        time.sleep(0.01)

    # Clean up
    sock.close()

def draw_client(addr, port, nick):
    global status_text
    print(nick)
    if not nick:
        status_text = OpponentCapability.NO_NICK
        return
    win = tk.Tk()
    win.title(f'[Client] connected to {addr}')
    
    status_text.set(OpponentCapability.START_SC.value)

    # Queue for outgoing messages from GUI to network thread
    send_queue = queue.Queue()

    # Create the GUI app
    app = MessengerApp(win)

    # Define the handler that will be called by Client.mainloop
    def handler(addr, sock):
        # This runs in the client thread
        client_gui_handler(addr, sock, app, send_queue)

    # Set the GUI's send callback to put messages into the queue
    app.with_send_callback(lambda msg: send_queue.put(f'{nick}:{msg}'))

    # Create and start the client in a separate thread
    client = Client().with_address(addr, port).with_handler(handler)

    def client_thread_func():
        try:
            client.mainloop()
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            # Signal the GUI to close when the connection ends
            send_queue.put('quit')
            win.after(0, win.quit)

    client_thread = threading.Thread(target=client_thread_func, daemon=True)
    client_thread.start()

    # Graceful shutdown when window is closed
    def on_closing():
        send_queue.put('quit')
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_closing)
    win.mainloop()

def draw_server(addr, port, nick):
    global status_text
    print(nick)
    if not nick:
        status_text = OpponentCapability.NO_NICK
        return
    win = tk.Tk()
    win.title(f'[SERVER] on {addr}')
    status_text.set(OpponentCapability.START_SC.value)
    # Queue for outgoing messages from GUI to network thread
    send_queue = queue.Queue()

    # Create the GUI app
    app = MessengerApp(win)

    # Define the handler that will be called by Client.mainloop
    def handler(addr, sock):
        # This runs in the client thread
        server_gui_handler(addr, sock, app, send_queue)

    # Set the GUI's send callback to put messages into the queue
    app.with_send_callback(lambda msg: send_queue.put(f'{nick}:{msg}'))

    # Create and start the client in a separate thread
    client = Server().with_address(addr, port).with_handler(handler)

    def client_thread_func():
        try:
            client.mainloop()
        except Exception as e:
            print(f"Client error: {e}")
        finally:
            # Signal the GUI to close when the connection ends
            send_queue.put('quit')
            win.after(0, win.quit)

    client_thread = threading.Thread(target=client_thread_func, daemon=True)
    client_thread.start()

    # Graceful shutdown when window is closed
    def on_closing():
        send_queue.put('quit')
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_closing)
    win.mainloop()

def draw_menu():
    global status_text

    def is_valid_ip(ip_string):
        try:
            ipaddress.ip_address(ip_string)
            return True
        except ValueError as e:
            return False

    def split_addr(addr: str):
        return addr if addr.find(':') == -1 else addr[:addr.find(':')], (DEFAULT_PORT if addr.find(':') == -1 else int(addr[addr.find(':')+1:]))

    def check_server(ip: str) -> OpponentCapability:
        addr, port = split_addr(ip)

        if not is_valid_ip(addr) or 1 > int(port) < 65536:
            return OpponentCapability.BAD_ADDR

        con = Client().with_handler(lambda a, b: None)
        try:
            print('Before')
            con.with_address(addr, int(port)).mainloop()
        except ConnectionRefusedError as e:
            return OpponentCapability.CON_ERROR
        except:
            con.close_socket()
            return OpponentCapability.CON_ERROR
        
        con.close_socket()
        return OpponentCapability.NO_ERROR

    def draw_chat():
        if not nick_entry.get():
            status_text.set(OpponentCapability.NO_NICK.value)
            return
        if (not server_mode.get()) and ((resp:=check_server(ip_entry.get())) != OpponentCapability.NO_ERROR):
            status_text.set(resp.value)
            return
        if server_mode.get():
            draw_server(*split_addr(ip_entry.get()), nick_entry.get()) 
        else:
            draw_client(*split_addr(ip_entry.get()), nick_entry.get())
    menu = tk.Tk()
    menu.title("Connection menu")

    # IP:   IP________________ connect check
    # NICK: nick               status
    #       client server

    server_mode = tk.BooleanVar(menu, False)
    status_text = tk.StringVar(menu, 'Waiting for address')

    ip_lbl = Label(menu, text="IP: ")
    nick_lbl = Label(menu, text="Nick: ")
    ip_entry = Entry(menu, width=50)
    nick_entry = Entry(menu, width=50)
    status_lbl = Label(menu, textvariable=status_text)
    connect_btn = Button(menu, text="connect", 
                         command=draw_chat)
    check_btn = Button(menu, text="check", command=lambda: status_text.set(check_server(ip_entry.get()).value))


    client_opt = Radiobutton(menu, variable=server_mode, text="Client", value=False)
    server_opt = Radiobutton(menu, variable=server_mode, text="Server", value=True)

    ip_lbl.grid(column=0, row=0) 
    ip_entry.grid(column=1, row=0) # Дизайн не очень, при необходимости подкрутить anchor и padding в pack()
    connect_btn.grid(column=2, row=0)
    check_btn.grid(column=3, row=0)

    nick_entry.grid(column=1, row=1)
    nick_lbl.grid(column=0, row=1)

    client_opt.grid(column=2, row=2, sticky=tk.W)
    server_opt.grid(column=3, row=2)
    status_lbl.grid(column=1, row=2)

    menu.mainloop()

draw_menu()