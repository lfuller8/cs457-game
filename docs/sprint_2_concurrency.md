# Multi-Threading

## What is Multi-Threading?

Multi-threading is when we use multiple threads at the same time in order to host multiple clients at the same time. For Tic-Tac-Toe, the server will be using Python's threading. Each client will have its own thread, which will allow the server to receive messages from either player without blocking any other players messages. The main server thread will listen for new connections while the client threads will handle the game's communications. The server will use threading.Lock to protect game information and prevent multiple threads from changing information at the same time, such as the game's board, player's turn, connected clients, and the scores. The lock will also protect the player's aliases, reconnection timers, and rematch responses to prevent multiple threads from changing this information at the same time.

## Conncection Lifecycle

1. Server Startup: The server will create a TCP socket using socket(), binding it to an IP address and port using bind(), then it will start listening for connections using listen().

2. Client Connection: When a client connects, the server will accept the connection using accept() and create a new thread using threading.Thread, which will handle the clients communication. The main thread will continue listening for other connections.

3. Player Connection: The first client send a CONNECT message and is then assigned as Player_1 (X). The server then sends LOBBY_WAIT until another player connects, which will be assigned Player_2 (O). Then the server will send GAME_START to both clients.

4. Game's Communication: Each client's thread will listen for messages from its player. When a player sends a MOVE, the server checks if the action of the player is valid, such as is an empty space and is their turn. If it is valid, the board will update and a STATE_UPDATE message is sent to both clients. If the move isn't valud, the player will recieve an error message.

5. Multiple Conncections: The server supports two active players at a time. and each client has a seperate thread. So one client waiting to send a message will not prevent the other client from communicating with the server. Any other connections will be rejected while the game is full. 

6. Client Disconnection: When a player disconnects, the server closes their socket and removes them from the connected clients list. If a player intentionally disconnects during the game, the remaining player will win by forfeit and the game session will end. If a player unexpectedly disconnects, the server will save the game's information and use threading.Timer to wait 60 seconds for the player to reconnect. The disconnected client's thread will then be terminated.

7. Client Reconnection: When a player reconnects using the same alias within the 60 seconds, the server will assign their new socket to their previous player ID and cancel their timer. The server will then send STATE_RESUME to the connected clients. Once both players are connected, the game will continue with the same board, player's turn, and scores. If the timer expires, the remaining player will win by forfeit, or the game session will end if neither player is connected.

8. Rematches: When a game ends in a win or draw, each client's thread will wait for the player's REMATCH message. The server will use threading.Lock to protect the players' responses and scores. If both players accept, the server will reset the board and turn while keeping the players' scores. If either player declines or disconnects, the game session will end.

9. Client Shutdown: The client uses threading.Event to communicate between its threads when the client is shutting down. The client also uses select.select() to check for user input without blocking indefinitely. This allows the client to close its connection and terminate when the player presses Ctrl+C.