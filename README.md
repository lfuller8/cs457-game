# cs457-game

## Project Description

This project is a multiplayer Tic-Tac-Toe game that allows two clients to connect to a server using TCP. The server handles the game's board, validates moves, keeps track of the players' turns and scores, and allows players to reconnect within 60 seconds if they unexpectedly disconnect.

## Requirements

- Python 3
- Git (to clone the repository)

All Python libraries used are part of Python's standard library.

## Setup

Clone the repository and enter the project's directory.

```bash
git clone https://github.com/lfuller8/cs457-game.git
cd cs457-game
```

## Running the Game

### Server

```bash
python3 server.py -p 8080
```

### Client 1

```bash
python3 client.py -i server.fuller.edu -p 8080 -a Player1
```

### Client 2

```bash
python3 client.py -i server.fuller.edu -p 8080 -a Player2
```

If running outside of the CML network, replace server.fuller.edu with the server's IP address or localhost if running on the same machine.

## Command-Line Arguments

| Argument | Description |
|---|---|
| `-i` | The server's IP address or hostname. |
| `-p` | The port being used by the server and clients. |
| `-a` | The player's alias. |

## Gameplay

Players enter their moves using a row and column from 0–2. After a win or draw, both players can accept a rematch while keeping their scores.

If a player unexpectedly disconnects, they can reconnect within 60 seconds using the same alias. Entering q will intentionally disconnect the player.

## Repository Layout

- `server.py` - Handles client connections and the game's information.
- `client.py` - Handles player input and communication with the server.
- `docs/` - Contains the project's documentation and Sprint 5 report.
- `network/` - Contains the CML topology, Wireshark captures, and screenshots.
- `sprint_5_video_walkthrough.mp4` - Network explanation and gameplay demonstration.

## Sprint 5 Video Walkthrough

[Download Video Walkthrough](https://colostate-my.sharepoint.com/:v:/r/personal/lfuller8_colostate_edu/Documents/sprint_5_video_walkthrough.mp4?d=wc5a8fdad626f43ff9d1a9ebdf08d369e&csf=1&web=1&e=6zEXQ4&nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJTdHJlYW1XZWJBcHAiLCJyZWZlcnJhbFZpZXciOiJTaGFyZURpYWxvZy1MaW5rIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXcifX0%3D)