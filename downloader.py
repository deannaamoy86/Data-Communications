#HTTP download accelerator DeAnna Richardson
#CS 348 Project 2 Submission Date : 12/06/2025
import sys
import socket
import threading


# Helper function to parse URL
def parse_url(url):
    if not url.startswith("http://"):
        raise ValueError("Only http:// URLs are supported.")

    no_http = url[len("http://"):]
    parts = no_http.split("/", 1)

    host = parts[0]
    path = "/" + parts[1] if len(parts) > 1 else "/"

    return host, path


# Function to send HEAD request
def send_head_request(host, path):
   
    # Create TCP socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, 80))

    # Construct HEAD request
    head_req = f"HEAD {path} HTTP/1.0\r\n"
    head_req += "Connection: close\r\n"
    head_req += "\r\n"

    s.sendall(head_req.encode())

    # Receive response
    response = b""
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        response += chunk

    s.close()

    # Convert to string for parsing
    text = response.decode(errors="ignore")

    header_text = text.split("\r\n\r\n")[0]
    lines = header_text.split("\r\n")

    headers = {}
    for line in lines[1:]:  # skip the "HTTP/1.1 200 OK" line
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip()] = v.strip()

    return headers


# Worker thread: download byte range and write file
def download_range(host, path, start, end, filename):

    # Connect
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, 80))

    # Construct GET request with Range header
    get_req = f"GET {path} HTTP/1.0\r\n"
    get_req += f"Range: bytes={start}-{end}\r\n"
    get_req += "Connection: close\r\n"
    get_req += "\r\n"

    s.sendall(get_req.encode())

    # Receive response
    response = b""
    while True:
        chunk = s.recv(4096)
        if not chunk:
            break
        response += chunk

    s.close()

    # Split off headers
    header_end = response.find(b"\r\n\r\n")
    body = response[header_end + 4:]

    # Write bytes into the correct part of the output file
    with open(filename, "r+b") as f:
        f.seek(start)
        f.write(body)


# Main program
def main():
    if len(sys.argv) != 4:
        print("Usage: python downloader.py NumberOfThreads URL localFilename")
        return

    # Parse arguments
    try:
        num_threads = int(sys.argv[1])
    except ValueError:
        print("NumberOfThreads must be an integer.")
        return

    if not (1 <= num_threads <= 16):
        print("NumberOfThreads must be between 1 and 16 inclusive.")
        return

    url = sys.argv[2]
    outfile = sys.argv[3]

    # Parse the URL
    try:
        host, path = parse_url(url)
    except ValueError as e:
        print("Error:", e)
        return

    # Send HEAD to learn file size
    headers = send_head_request(host, path)

    if "Content-Length" not in headers:
        print("Error: server did not send Content-Length header.")
        return

    total_size = int(headers["Content-Length"])
    print(f"File size: {total_size} bytes")

    # Pre-allocate local file
    with open(outfile, "wb") as f:
        f.write(b"\x00" * total_size)

    # Compute ranges
    threads = []
    chunk_size = total_size // num_threads

    for i in range(num_threads):
        start = i * chunk_size
        if i == num_threads - 1:
            end = total_size - 1
        else:
            end = start + chunk_size - 1

        t = threading.Thread(target=download_range,
                             args=(host, path, start, end, outfile))
        threads.append(t)
        t.start()

    # Wait for threads to finish
    for t in threads:
        t.join()

    print("Download complete:", outfile)


if __name__ == "__main__":
    main()

