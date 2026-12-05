import json
import argparse
from contextlib import suppress
import select
import socket
import sys
import threading
import time

FIELDS = {"msg_type", "player_id", "payload", "timestamp"}


def parse_port(value):
    try:
        port = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("port must be an integer") from None
    if not 1024 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1024 and 65535")
    return port


def send_message(sock, msg_type, player_id, **payload):
    message = {
        "msg_type": msg_type,
        "player_id": player_id,
        "payload": payload,
        "timestamp": int(time.time())
    }
    sock.sendall(json.dumps(message).encode("utf-8") + b"\n")


def read_frames(sock):
    with sock.makefile("rb") as stream:
        for frame in stream:
            if frame.endswith(b"\n"):
                yield frame[:-1]


def decode_message(frame):
    try:
        message = json.loads(frame.decode("utf-8"))
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON message") from None
    if (not isinstance(message, dict)
            or message.keys() != FIELDS
            or not isinstance(message["msg_type"], str)
            or message["player_id"] not in (None, "Player_1", "Player_2", "SERVER")
            or not isinstance(message["payload"], dict)
            or type(message["timestamp"]) is not int):
        raise ValueError("Message fields are invalid or missing")
    return message


def show_board(board):
    print("    0   1   2")
    for row in range(3):
        cells = " | ".join(cell or " " for cell in board[row * 3:row * 3 + 3])
        print(f"{row}   {cells}")
        if row < 2:
            print("   ---+---+---")


class Client:
    def __init__(self, sock, alias):
        self.sock = sock
        self.player = None
        self.turn = None
        self.send_lock = threading.Lock()
        self.alias = alias
        self.paused = False
        self.prompting = False
        self.prompt_lock = threading.Lock()
        self.rematch_pending = threading.Event()
        self.closed = threading.Event()

    def send(self, kind, **payload):
        with self.send_lock:
            send_message(self.sock, kind, self.player, **payload)

    def quit(self):
        with suppress(OSError):
            if self.player:
                self.send("DISCONNECT", reason="quit")
            self.sock.shutdown(socket.SHUT_WR)

    def prompt_move(self):
        print("Enter your move (row col), or q to quit: ", end="", flush=True)
        while not self.closed.is_set():
            ready, _, _ = select.select([sys.stdin], [], [], 0.2)
            if not ready or self.closed.is_set():
                continue
            try:
                move = input()
            except EOFError:
                with suppress(OSError):
                    self.sock.shutdown(socket.SHUT_RDWR)
                return
            if move.strip().lower() == "q":
                self.quit()
                return
            try:
                row, col = map(int, move.split())
            except ValueError:
                print(
                    "Invalid input. Please enter row and column numbers "
                    "separated by a space."
                )
                print(
                    "Enter your move (row col), or q to quit: ",
                    end="", flush=True
                )
                continue
            with self.prompt_lock:
                self.prompting = False
                if self.paused or self.turn != self.player:
                    print("Move ignored while waiting for the game to resume.")
                    return
                with suppress(OSError):
                    self.send("MOVE", row=row, col=col)
            return

    def prompt_if_turn(self):
        with self.prompt_lock:
            if self.paused:
                print("Waiting for disconnected player to reconnect...")
            elif self.turn == self.player and self.player is not None:
                if not self.prompting:
                    self.prompting = True
                    print("It's your turn.")
                    threading.Thread(target=self.prompt_move, daemon=True).start()
            elif self.turn:
                print("Waiting for opponent to make a move...")

    def prompt_rematch(self):
        print("Would you like a rematch? (y/n): ", end="", flush=True)
        while self.rematch_pending.is_set():
            # Poll terminal input so a declined rematch can close the client.
            ready, _, _ = select.select([sys.stdin], [], [], 0.2)
            if not ready or not self.rematch_pending.is_set():
                continue
            try:
                choice = input()
            except EOFError:
                choice = "n"
            choice = choice.strip().lower()
            if choice in {"y", "n"}:
                self.rematch_pending.clear()
                if choice == "y":
                    print("Waiting for opponent's response...")
                with suppress(OSError):
                    self.send("REMATCH", accept=choice == "y")
                return
            print("Please enter y or n: ", end="", flush=True)

    def play(self):
        self.send("CONNECT", alias=self.alias)
        for frame in read_frames(self.sock):
            message = decode_message(frame)
            kind = message["msg_type"]
            payload = message["payload"]
            if kind in {"LOBBY_WAIT", "GAME_START", "STATE_RESUME"}:
                self.player = payload["assigned_id"]
                print(f"You are {self.player} ({payload['symbol']}).")
            if kind == "LOBBY_WAIT":
                print(payload["message"])
            elif kind in {
                "GAME_START", "STATE_UPDATE", "STATE_RESUME",
                "PLAYER_DISCONNECTED"
            }:
                with self.prompt_lock:
                    self.turn = payload["current_turn"]
                    self.paused = (
                        kind == "PLAYER_DISCONNECTED"
                        or payload.get("paused", False)
                    )
                if kind == "STATE_RESUME":
                    print("STATE_RESUME: Game state restored.")
                elif kind == "PLAYER_DISCONNECTED":
                    print(
                        f"{payload['disconnected_id']} disconnected. "
                        f"Waiting up to {payload['grace_seconds']} seconds."
                    )
                show_board(payload["board"])
                scores = payload["scores"]
                print(
                    f"Scores: Player_1: {scores['Player_1']}, "
                    f"Player_2: {scores['Player_2']}"
                )
                print(f"Current turn: {self.turn}")
                self.prompt_if_turn()
            elif kind == "ERROR":
                print(f"[ERROR] {payload['message']}", file=sys.stderr)
                if self.player is None:
                    return 1
                self.prompt_if_turn()
            elif kind == "GAME_OVER":
                with self.prompt_lock:
                    self.turn = None
                    self.paused = True
                show_board(payload["board"])
                winner = payload["winner_id"]
                if winner is None:
                    print("The game ended in a draw.")
                elif winner == self.player:
                    print("Congratulations! You won!")
                else:
                    print("You lost. Better luck next time!")
                if payload["result"] == "forfeit":
                    print("The game ended due to a forfeit.")
                scores = payload["scores"]
                print(
                    f"Final scores: Player_1: {scores['Player_1']}, "
                    f"Player_2: {scores['Player_2']}"
                )
                if payload["result"] == "forfeit":
                    return 0
                self.rematch_pending.set()
                threading.Thread(target=self.prompt_rematch, daemon=True).start()
            elif kind == "REMATCH_DECLINED":
                self.rematch_pending.clear()
                print(payload["message"])
                return 0
        print("Connection closed.")
        return 0


def main():
    parser = argparse.ArgumentParser(description="Tic-Tac-Toe Client")
    parser.add_argument(
        "-i", required=True, dest="hostname",
        help="Server hostname or IP address"
    )
    parser.add_argument(
        "-p", required=True, type=parse_port, dest="port",
        help="Server port number (1024-65535)"
    )
    parser.add_argument(
        "-a", "--alias", help="Unique player alias"
    )
    args = parser.parse_args()

    try:
        alias = args.alias
        if alias is None:
            alias = input("Enter your player alias: ")
        alias = alias.strip()
    except (EOFError, KeyboardInterrupt):
        return 1
    if not alias:
        parser.error("Player alias must not be empty")

    try:
        server_ip = socket.gethostbyname(args.hostname)
    except socket.gaierror:
        print(
            f"[ERROR] Unable to resolve DNS hostname '{args.hostname}'.",
            file=sys.stderr
        )
        print(
            "Please check your Cisco router DNS configuration "
            "('ip dns server' / 'ip host') or verify domain spelling.",
            file=sys.stderr
        )
        return 1

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.connect((server_ip, args.port))
            print(f"Connected to server at {server_ip}:{args.port}")
            client = Client(sock, alias)
            try:
                return client.play()
            except KeyboardInterrupt:
                with suppress(OSError):
                    sock.shutdown(socket.SHUT_RDWR)
                print(
                    "\nDisconnected. Reconnect with the same alias "
                    "within 60 seconds."
                )
                return 0
            finally:
                client.closed.set()
                client.rematch_pending.clear()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"[ERROR] Connection or protocol error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())