# UDP Chat Server- DeAnna Richardson :)
#Date of Submission : 11/21/2025
import socket
import select
import msvcrt
import time



SERVER_ADDR = ("127.0.0.1", 20000)


def poll_keyboard(buffer):
    """
    Return (line or None, updated_buffer)
    """
    while msvcrt.kbhit():
        ch = msvcrt.getwch()

        if ch == "\r":   # ENTER
            print()
            line = buffer
            buffer = ""
            return line, buffer

        elif ch == "\b":  # BACKSPACE
            if len(buffer) > 0:
                buffer = buffer[:-1]
                print("\b \b", end="", flush=True)

        else:
            buffer += ch
            print(ch, end="", flush=True)

    return None, buffer



# Command Encoding

def encode_users(username):
    return f"USERS {username}".encode()

def encode_join(username):
    return f"JOIN {username}".encode()

def encode_leave(username):
    return f"LEAVE {username}".encode()

def encode_msg(sender, recipients, text):
    """
    Format:
    MSG sender r1 r2 r3 :: message here
    """
    recips = " ".join(recipients)
    return f"MSG {sender} {recips} :: {text}".encode()



# Main Client 

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)

    print("Enter username: ", end="", flush=True)
    username = input().strip()

    # Send JOIN
    sock.sendto(encode_join(username), SERVER_ADDR)
    print(f"[You have joined as {username}]")

    buffer = ""

    while True:
        
        # Check for socket messages
        
        readable, _, _ = select.select([sock], [], [], 0.05)
        if sock in readable:
            data, _ = sock.recvfrom(4096)
            print(f"\n{data.decode()}")
            print("> ", end="", flush=True)

        
        # Poll keyboard
       
        line, buffer = poll_keyboard(buffer)

        if line is not None:
            line = line.strip()
            print("> ", end="", flush=True)

            # Empty? ignore
            if line == "":
                continue

            # leave
            if line.lower() == "leave":
                sock.sendto(encode_leave(username), SERVER_ADDR)
                print("You left the chat.")
                break

            # users
            if line.lower() == "users":
                sock.sendto(encode_users(username), SERVER_ADDR)
                continue

            # to ... msg ...
            if line.lower().startswith("to "):
                try:
                    parts = line.split()
                    if "msg" not in parts:
                        print("Invalid command (missing msg)")
                        continue

                    msg_index = parts.index("msg")

                    recipients = parts[1:msg_index]
                    message = " ".join(parts[msg_index + 1:])

                    # special "all"
                    if recipients == ["all"]:
                        recipients = ["all"]

                    sock.sendto(encode_msg(username, recipients, message), SERVER_ADDR)

                except Exception as e:
                    print("Invalid 'to' command.")
                continue

            print("Unknown command.")

        time.sleep(0.01)

    sock.close()


if __name__ == "__main__":
    main()

