import socket
import sys

SOCKET_PATH = "/tmp/eyes.sock"

def send_command(cmd):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.connect(SOCKET_PATH)
            client.sendall(cmd.encode('utf-8'))
    except Exception as e:
        print(f"Error: {e}")

def main():
    print("Eye Controller")
    print("Commands:")
    print("  m X Y      : Move eyes (X: -30 to 30, Y: -30 to 30)")
    print("  c          : Close eyes")
    print("  o [P] [S]  : Open eyes [P: percentage 0-100] [S: speed override]")
    print("  exit       : Quit client")
    
    while True:
        try:
            line = input("> ").strip().lower()
            if not line:
                continue
            if line == 'exit':
                break
            
            parts = line.split()
            cmd = parts[0]
            
            if cmd == 'm' and len(parts) == 3:
                send_command(line)
            elif cmd == 'c':
                send_command(cmd)
            elif cmd == 'o':
                send_command(line) # Send all o [p] [s] params
            else:
                print("Invalid command. Use 'm X Y', 'c', or 'o [percentage] [speed]'")
        except (KeyboardInterrupt, EOFError):
            break

if __name__ == "__main__":
    main()
