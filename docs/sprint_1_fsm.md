# Game State Machine

```mermaid

stateDiagram-v2
    [*] --> INIT
    INIT --> WAITING_FOR_PLAYERS: server starts listening
    
    WAITING_FOR_PLAYERS --> WAITING_FOR_PLAYERS: Player 1 connects assign X, send LOBBY_WAIT
    WAITING_FOR_PLAYERS --> WAITING_FOR_PLAYERS: Player disconnects clear slot
    WAITING_FOR_PLAYERS --> GAME_START: Player 2 connects assign O, send GAME_START
    
    GAME_START --> PLAYER_TURN: initialize board send GAME_START to both X moves first
    
    PLAYER_TURN --> EVALUATE_MOVE: active player sends MOVE
    PLAYER_TURN --> PLAYER_TURN: out-of-turn or malformed send ERROR
    
    EVALUATE_MOVE --> PLAYER_TURN: invalid coordinates or occupied cell send ERROR
    EVALUATE_MOVE --> PLAYER_TURN: valid move, no win/draw update board, switch turns send STATE_UPDATE
    EVALUATE_MOVE --> GAME_OVER: victory or draw send result to both
    
    PLAYER_TURN --> GAME_OVER: player intentionally disconnects declare opponent winner by forfeit
    PLAYER_TURN --> TEMPORARILY_DISCONNECTED: player unexpectedly disconnects preserve game state, start 60-second timer send PLAYER_DISCONNECTED
    
    TEMPORARILY_DISCONNECTED --> TEMPORARILY_DISCONNECTED: waiting for both players to reconnect
    TEMPORARILY_DISCONNECTED --> PLAYER_TURN: player reconnects using same alias within 60 seconds cancel timer, both players connected send STATE_RESUME
    TEMPORARILY_DISCONNECTED --> GAME_OVER: 60 seconds expire without reconnection declare remaining player winner by forfeit
    TEMPORARILY_DISCONNECTED --> CLEANUP: timer expires with neither player connected
    
    GAME_OVER --> GAME_START: both players accept rematch preserve cumulative scores
    GAME_OVER --> CLEANUP: either player declines rematch or disconnects close game connections
    GAME_OVER --> CLEANUP: game ends by forfeit
    
    CLEANUP --> WAITING_FOR_PLAYERS: reset board and scores clear player assignments

```
## States

### INIT

The server opens its TCP listening socket and starts with no players connected.

### WAITING_FOR_PLAYERS

The server waits for two players to join. The first player is assigned Player_1 and X, and receives LOBBY_WAIT. The second player is assigned Player_2 and O. If another client tries to join while both slots are taken, the server sends ERROR with ROOM_FULL and closes that client's connection.

### GAME_START

The server creates an empty board and sends GAME_START to both players. Player_1 goes first. If both players accept a rematch, the server resets the board and turn but keeps the player assignments and scores.

### PLAYER_TURN

The server waits for a MOVE from the player whose turn it is. If the other player sends a move, the server sends ERROR and keeps the same turn. If a message has incorrect or missing fields, the server sends ERROR without changing the board or turn.

### EVALUATE_MOVE

The server checks that the row and column are integers from 0–2 and that the cell is empty. If the move is invalid, the server sends ERROR and returns to PLAYER_TURN with the same player. If the move is valid, the server places the player's symbol and checks for a win or draw. Three matching symbols in a row, column, or diagonal wins. If there is no winner and every cell is filled, the game is a draw. If the game is still going, the server switches turns and sends STATE_UPDATE to both players.

### TEMPORARILY_DISCONNECTED

The server saves the board, current turn, player assignments, and scores. The server sends PLAYER_DISCONNECTED to the remaining player and waits 60 seconds for the other player to reconnect. If the player reconnects using the same alias, the server cancels the timer and sends STATE_RESUME to the connected players. Once both players are connected, the server returns to PLAYER_TURN.

### GAME_OVER

The server sends GAME_OVER with the final board, result, winner, and scores. No more moves are accepted. The winner gets one point added to their score. If the game is a draw, the scores stay the same. If both players accept a rematch, the server returns to GAME_START. If either player declines the rematch or disconnects, or if the game ends by forfeit, the server goes to CLEANUP.

### CLEANUP

The server closes the game connections, resets the board and scores, and clears the player assignments and aliases. It then returns to WAITING_FOR_PLAYERS for another game.

## Disconnect Handling

If a player sends DISCONNECT during the game, the other player wins by forfeit. The server sends GAME_OVER to the remaining player if their connection still works, then goes to CLEANUP.

If a player's connection returns `b""` or a socket error occurs during the game, the server goes to TEMPORARILY_DISCONNECTED. The server waits 60 seconds for the player to reconnect using the same alias. If both players are connected again, the game continues where it left off. If the player does not reconnect within the 60 seconds, the other player wins by forfeit. If neither player is connected when the timer expires, the server goes to CLEANUP.

If Player_1 leaves before Player_2 joins, the server clears their slot and stays in WAITING_FOR_PLAYERS. If a player disconnects while waiting for a rematch, the server goes to CLEANUP.