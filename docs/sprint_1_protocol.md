# Application Protocol Blueprint

TCP will be used to connect two clients to a server. The messages between them will be JSON objects, using UTF-8 and newline-delimited (`\n`) JSON payloads.

The `\n` marks the end of each message. The receiver saves incoming bytes until it has a complete message. One `recv()` may contain several messages or only part of one. Incomplete messages are saved until more bytes arrive.

An example of this is:

```text
{"msg_type":"MOVE","player_id":"Player_1","payload":{"row":0,"col":2},"timestamp":1727000000}\n{"msg_type":"MOVE","player_id":"Player_2","payload":{"row":1,"col":1},"timestamp":1727000005}\n
```

Every message will contain the following:

- `msg_type`: The type is a string, and it contains what message type the action is.
- `player_id`: The type is a string or null. It is null in CONNECT, otherwise it is Player_1, Player_2, or SERVER.
- `payload`: The type is an object containing the fields specified for the message type.
- `timestamp`: The type is an integer and is used for logging actions.

The server gives the person who connected first Player_1 and X. Player_2 is assigned to the next person, who is assigned O. The server checks each player's ID against their connection. Rows and columns use numbers 0–2. The board stores nine cells, ordered left to right and top to bottom. Each cell contains "X", "O", or "" for an empty space.

## Message Types

### CONNECT

This is sent from the client to the server to join the game. The player_id is null because the server has not assigned the player an ID yet.

The payload contains:
- `alias`: A string containing the player's display name.

```text
{"msg_type":"CONNECT","player_id":null,"payload":{"alias":"Liam"},"timestamp":1727000000}\n
```

### LOBBY_WAIT

This is sent from the server to Player_1 to let them know it is waiting for Player_2.

The payload contains:
- `assigned_id`: A string containing "Player_1".
- `symbol`: A string containing "X".
- `message`: A string explaining that the server is waiting.

```text
{"msg_type":"LOBBY_WAIT","player_id":"SERVER","payload":{"assigned_id":"Player_1","symbol":"X","message":"Waiting for Player_2"},"timestamp":1727000001}\n
```

### GAME_START

This is sent from the server to both clients when both players have joined or accepted a rematch. Each client receives their assigned ID and symbol. Player_1 goes first.

The payload contains:
- `assigned_id`: A string containing "Player_1" or "Player_2".
- `symbol`: A string containing "X" or "O".
- `board`: An array containing nine empty strings.
- `current_turn`: A string containing "Player_1".
- `scores`: An object containing the current scores for both players.
- `paused`: A boolean indicating whether the game is paused.

```text
{"msg_type":"GAME_START","player_id":"SERVER","payload":{"assigned_id":"Player_2","symbol":"O","board":["","","","","","","","",""],"current_turn":"Player_1","scores":{"Player_1":0,"Player_2":0},"paused":false},"timestamp":1727000002}\n
```

### MOVE

This is sent from the client to the server when the player chooses a cell. The server checks that it is their turn and that the cell is empty before placing their symbol.

The payload contains:
- `row`: An integer from 0–2.
- `col`: An integer from 0–2.

```text
{"msg_type":"MOVE","player_id":"Player_1","payload":{"row":0,"col":2},"timestamp":1727000005}\n
```

### STATE_UPDATE

This is sent from the server to both clients after a valid move if the game is still going. It shows the updated board, scores, and whose turn is next.

The payload contains:
- `assigned_id`: A string containing the player's assigned ID.
- `symbol`: A string containing the player's assigned symbol.
- `board`: An array containing nine strings, using "X", "O", or "".
- `current_turn`: A string containing "Player_1" or "Player_2".
- `scores`: An object containing the current scores for both players.
- `paused`: A boolean indicating whether the game is paused.

```text
{"msg_type":"STATE_UPDATE","player_id":"SERVER","payload":{"assigned_id":"Player_1","symbol":"X","board":["","","X","","","","","",""],"current_turn":"Player_2","scores":{"Player_1":0,"Player_2":0},"paused":false},"timestamp":1727000006}\n
```

### ERROR

This is sent from the server to the client that sent an invalid message or move. The board and the current turn stay the same.

The payload contains:
- `code`: A string containing the error type.
- `message`: A string explaining the error.

The error codes are:
- `MALFORMED_MESSAGE`: The message is not valid JSON or has missing or incorrect fields.
- `INVALID_COORDINATES`: The row or column is not an integer from 0–2.
- `CELL_OCCUPIED`: The cell already contains X or O.
- `NOT_YOUR_TURN`: The player moved when it was the other player's turn.
- `INVALID_STATE`: The message is not allowed at this point in the game.
- `PLAYER_ID_MISMATCH`: The ID does not match the player's connection.
- `ROOM_FULL`: Two players have already joined.
- `ALIAS_IN_USE`: The alias belongs to a player that is already connected

```text
{"msg_type":"ERROR","player_id":"SERVER","payload":{"code":"CELL_OCCUPIED","message":"That cell is already taken"},"timestamp":1727000007}\n
```

### DISCONNECT

This is sent from the client to the server when the player chooses to leave. If the game is going, the other player wins by forfeit.

The payload contains:
- `reason`: A string containing "quit".

```text
{"msg_type":"DISCONNECT","player_id":"Player_1","payload":{"reason":"quit"},"timestamp":1727000008}\n
```

### PLAYER_DISCONNECTED

This is sent from the server to the remaining client when the other player unexpectedly disconnects during a game. The game is paused for up to 60 seconds while the server waits for the playter to reconnect.

The payload contains:
- `disconnected_id`: A string containing the disconnected players ID
- `grace_seconds`: An int containing the number of seconds allowed for reconnection
- `board`: An array containing the current nine cells
- `current_turn`: A string containing the current players turn
- `scores`: An object containing the current scores for the players

```text
{"msg_type":"PLAYER_DISCONNECTED","player_id":"SERVER","payload":{"disconnected_id":"Player_1","grace_seconds":60,"board":["","","X","","","","","",""],"current_turn":"Player_2","scores":{"Player_1":0,"Player_2":0}},"timestamp":1727000009}\n
```

### STATE_RESUME

This is sent from the server to the connected clients when a disconnected player reconnects using their original alias. The server assigns the returning player their previous ID and symbol and restores the game without losing the board, scores, or turn.

The payload contains:
- `assigned_id`: A string containing the player's assigned ID.
- `symbol`: A string containing the player's assigned symbol.
- `board`: An array containing the preserved nine cells.
- `current_turn`: A string containing the preserved player's turn.
- `scores`: An object containing the preserved scores for both players.
- `paused`: A boolean indicating whether a player is still disconnected.

```text
{"msg_type":"STATE_RESUME","player_id":"SERVER","payload":{"assigned_id":"Player_1","symbol":"X","paused":false,"board":["","","X","","","","","",""],"current_turn":"Player_2","scores":{"Player_1":0,"Player_2":0}},"timestamp":1727000015}\n
```

### REMATCH

This is sent from the client to the server after a win or draw when the player chooses whether they want to play another round. If both players accept, the server clears the board, sets the current turn to Player_1, and sends GAME_START to both clients. The player assignments and scores remain the same.

The payload contains:
- `accept`: A boolean containing true if the player accepts the rematch or false if the player declines.

```text
{"msg_type":"REMATCH","player_id":"Player_1","payload":{"accept":true},"timestamp":1727000025}\n
```

### REMATCH_DECLINED

This is sent from the server to the connected clients when a player declines a rematch or disconnects after a round has ended. The server then closes the game session.

The payload contains:
- `message`: A string explaining why the session ended.

```text
{"msg_type":"REMATCH_DECLINED","player_id":"SERVER","payload":{"message":"Rematch declined. Session ended."},"timestamp":1727000030}\n
```

### GAME_OVER

This is sent from the server to the connected clients when someone wins, the game is a draw, a player leaves, or the reconnection grace period expires.

The payload contains:
- `result`: A string containing "win", "draw", or "forfeit".
- `winner_id`: A string containing the winning player's ID, or null for a draw.
- `reason`: A string containing "three_in_a_row", "board_full", "player_quit", or "reconnect_timeout".
- `board`: An array containing the nine final cells.
- `scores`: An object containing cumulative integer scores for Player_1 and Player_2. The winner gains one point, and neither player's score changes for a draw.

```text
{"msg_type":"GAME_OVER","player_id":"SERVER","payload":{"result":"win","winner_id":"Player_1","reason":"three_in_a_row","board":["X","X","X","O","O","","","",""],"scores":{"Player_1":1,"Player_2":0}},"timestamp":1727000010}\n
```

## Connection Termination

## Connection Termination

When a player chooses to leave by entering q, the client sends DISCONNECT and closes its socket. Closing the socket starts the TCP FIN process.

If `recv()` returns `b""`, it means the connection has closed. The server stops reading from that socket and handles the player leaving.

The server catches `OSError`, which includes `ConnectionResetError`, `BrokenPipeError`, and `ConnectionAbortedError`. A TCP reset can cause ConnectionResetError, and sending to a closed connection can cause BrokenPipeError.

If a player intentionally leaves during the game, the remaining player wins by forfeit. The server sends GAME_OVER to the remaining player if their connection is still working.

If a player unexpectedly disconnects during the game, the server enters the TEMPORARILY_DISCONNECTED state and sends PLAYER_DISCONNECTED to the remaining player. The server saves the board, scores, player assignments, and current turn while waiting 60 seconds for the player to reconnect.

If the player reconnects using the same alias within the 60 seconds, the server assigns them their previous player ID and sends STATE_RESUME to both players once they are connected, allowing them to continue where they left off. If the player does not reconnect within the 60 seconds, the remaining player wins by forfeit. If neither player is connected when the timer expires, the server clears the game state.

If Player_1 leaves while waiting, the server clears their slot and waits for another player.

After a win or draw, the server keeps both connections open and waits for the players to respond to the rematch. If both players accept, the server resets the board and turn while keeping the player assignments and scores. If either player declines or disconnects, the server closes the connections and clears the game state.

Rematches are not offered after a forfeit.