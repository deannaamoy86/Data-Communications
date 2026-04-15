
import socket
import sys
import select
import time
import msvcrt 


###############################################################################
#                            SERVER IMPLEMENTATION                            #
###############################################################################

def run_server():
    """
    Runs the UDP chat server.
    Keeps track of online users and routes messages between clients.
    """

    print("[SERVER] Starting chat server on UDP port 20000...")

    # --- Create UDP socket ---
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind(("127.0.0.1", 20000))

    print("[SERVER] Listening for client messages...")

    # Dictionary: username -> (ip, port)
    online_users = {}

    while True:
        # Server is simple: blocking receive is fine.
        data, client_addr = server_socket.recvfrom(4096)
        msg = data.decode().strip()

        # Expected message formats we designed:
        #   JOIN <username>
        #   USERS
        #   TO <sender> <recipient1,recipient2,...> <message text>
        #   LEAVE <username>
        parts = msg.split(" ", 2)

        if msg.startswith("JOIN"):
            username = parts[1]
            online_users[username] = client_addr
            print(f"[SERVER] {username} joined from {client_addr}")

            # Acknowledge join
            server_socket.sendto(f"SERVER: Welcome, {username}!".encode(), client_addr)

        elif msg == "USERS":
            # Build user list string  
            user_list = ",".join(online_users.keys())
            server_socket.sendto(f"USERS {user_list}".encode(), client_addr)

        elif msg.startswith("TO"):
            # Format: TO sender recipients message
            # parts[1] = sender
            # parts[2] = recipients + " " + message
            sender = parts[1]
            rest = parts[2]

            recips_raw, message = rest.split(" ", 1)

            # recips_raw could be:
            #   all
            #   bob
            #   bob,joe
            if recips_raw == "all":
                recipients = list(online_users.keys())
            else:
                recipients = recips_raw.split(",")

            # Don't send message back to the sender
            if sender in recipients:
                recipients.remove(sender)

            # Deliver to each recipient
            for r in recipients:
                if r not in online_users:
                    # Send error to sender
                    error_msg = f"SERVER: Error – user '{r}' is not online."
                    server_socket.sendto(error_msg.encode(), online_users[sender])
                else:
                    # Forward message
                    out = f"{sender}: {message}"
                    server_socket.sendto(out.encode(), online_users[r])

        elif msg.startswith("LEAVE"):
            username = parts[1]
            if username in online_users:
                print(f"[SERVER] {username} left the chat.")
                del online_users[username]

        else:
            print("[SERVER] Unknown message:", msg)


###############################################################################
#                            CLIENT IMPLEMENTATION                            #
###############################################################################

def poll_keyboard_line():
    """
    Reads a FULL line from keyboard WITHOUT blocking.
    Uses Windows msvcrt.peek and getch.
    Returns the line if Enter is pressed, otherwise None.
    """

    buffer = []

    # Poll as long as there are characters waiting
    while msvcrt.kbhit():
        ch = msvcrt.getwch()

        # Enter key sends the buffered line
        if ch == "\r":
            print()  # new line on screen
            return "".join(buffer)

        # Backspace handling
        elif ch == "\b":
            if buffer:
                buffer.pop()
                print("\b \b", end="", flush=True)

        else:
            buffer.append(ch)
            print(ch, end="", flush=True)

    return None


def run_client():
    """
    Runs the chat client.
    Uses UDP socket + select + keyboard polling.
    """

    print("Enter your username:", end=" ", flush=True)
    username = input().strip()

    # --- Setup UDP client socket ---
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.setblocking(False)

    server_addr = ("127.0.0.1", 20000)

    # --- Tell server we joined ---
    join_msg = f"JOIN {username}"
    client_socket.sendto(join_msg.encode(), server_addr)

    print(f"[CLIENT] Joined chat as '{username}'")
    print("[CLIENT] Type commands: users | to ... | leave")

    # Keyboard buffer for building lines
    input_buffer = ""

    while True:
        # --- SOCKET READING USING SELECT ---
        ready, _, _ = select.select([client_socket], [], [], 0.05)

        if client_socket in ready:
            data, _ = client_socket.recvfrom(4096)
            print("\n" + data.decode())

            print("> ", end="", flush=True)

        # --- KEYBOARD POLLING ---
        if msvcrt.kbhit():
            ch = msvcrt.getwch()

            if ch == "\r":
                print()
                line = input_buffer.strip()
                input_buffer = ""

                if line == "":
                    print("> ", end="", flush=True)
                    continue

                # Process commands
                if line == "users":
                    client_socket.sendto("USERS".encode(), server_addr)

                elif line.startswith("to "):
                    # Parse: to <targets> msg <message text>
                    # Example:
                    #   to bob msg hi bob!
                    #   to bob,joe msg hello guys!
                    #   to all msg hey everyone!

                    try:
                        _, target_part, msg_part = line.split(" ", 2)
                        if not msg_part.startswith("msg "):
                            raise ValueError

                        msg_text = msg_part[4:]   # remove "msg "

                        # Send formatted protocol message to server
                        sendmsg = f"TO {username} {target_part} {msg_text}"
                        client_socket.sendto(sendmsg.encode(), server_addr)

                    except ValueError:
                        print("Invalid TO command format.")

                elif line == "leave":
                    # Tell server and exit
                    client_socket.sendto(f"LEAVE {username}".encode(), server_addr)
                    print("[CLIENT] Leaving chat...")
                    time.sleep(0.2)
                    break

                else:
                    print("Unknown command.")

                print("> ", end="", flush=True)

            elif ch == "\b":
                if input_buffer:
                    input_buffer = input_buffer[:-1]
                    print("\b \b", end="", flush=True)

            else:
                input_buffer += ch
                print(ch, end="", flush=True)


###############################################################################
#                                MAIN WRAPPER                                 #
###############################################################################

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("   python chat.py server")
        print("   python chat.py client")
        sys.exit(1)

    mode = sys.argv[1]

    if mode == "server":
        run_server()
    elif mode == "client":
        run_client()
    else:
        print("Unknown mode:", mode)
