
# UDP Chat Server- DeAnna Richardson :)
#Date of Submission : 11/21/2025
import socket
import select



SERVER_PORT = 20000

def main():
    # Create UDP server socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", SERVER_PORT))

    print("UDP Chat Server running on port 20000...")

    # Track online clients: username -> (ip, port)
    clients = {}

    while True:
        readable, _, _ = select.select([sock], [], [], 0.1)

        if sock in readable:
            data, addr = sock.recvfrom(4096)
            msg = data.decode().strip()

            parts = msg.split()
            cmd = parts[0]

            
            # JOIN
           
            if cmd == "JOIN":
                username = parts[1]
                clients[username] = addr
                print(f"{username} joined from {addr}")

            
            # LEAVE
           
            elif cmd == "LEAVE":
                username = parts[1]
                if username in clients:
                    del clients[username]
                print(f"{username} LEFT.")

            
            # USERS
            
            elif cmd == "USERS":
                requester = parts[1]
                list_str = " ".join(clients.keys())
                sock.sendto(list_str.encode(), clients[requester])

            
            # SEND MESSAGE
            
            elif cmd == "MSG":
                sender = parts[1]

                # Find "::" separator
                sep_index = msg.index("::")
                header = msg[:sep_index].split()
                text = msg[sep_index + 2:].strip()

                recipients = header[2:]  # one or more OR ["all"]

                if recipients == ["all"]:
                    for user, addr2 in clients.items():
                        if user != sender:
                            sock.sendto(f"FROM {sender}: {text}".encode(), addr2)

                else:
                    for r in recipients:
                        if r not in clients:
                            # Send error to sender
                            sock.sendto(f"ERROR: {r} is not online".encode(), clients[sender])
                        elif r != sender:
                            sock.sendto(f"FROM {sender}: {text}".encode(), clients[r])

        # loop repeats


if __name__ == "__main__":
    main()

