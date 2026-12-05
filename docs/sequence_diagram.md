# Mermaid Sequence Diagram

```mermaid

sequenceDiagram
    autonumber
    participant C1 as Client1(PlayerX)
    participant Server
    participant C2 as Client2(PlayerO)

    C1->>Server: MOVE request (row, col)

    Note over Server: Acquire threading.Lock
    Note over Server: Validate turn, cell empty, and in bounds

    alt Valid Move
        Note over Server: Update board with 'X'
        Note over Server: Check for win/draw

        alt Win Detected
            Note over Server: Set game_state=GAME_OVER
            Note over Server: scores[Player_1] += 1
            Server->>C1: GAME_OVER(result='win', winner_id='Player_1', scores)
            Server->>C2: GAME_OVER(result='win', winner_id='Player_1', scores)
        else Draw Detected
            Note over Server: Set game_state=GAME_OVER
            Note over Server: Scores remain unchanged
            Server->>C1: GAME_OVER(result='draw', scores)
            Server->>C2: GAME_OVER(result='draw', scores)
        else Game Continues
            Note over Server: Switch turn to Player_2
            Server->>C1: STATE_UPDATE(board, current_turn, scores)
            Server->>C2: STATE_UPDATE(board, current_turn, scores)
        end
    else Invalid Move (Out of Turn or Cell Occupied)
        Server->>C1: ERROR(code, message)
        Note over Server: Board and turn unchanged
    end

    Note over Server: Release Lock
    Note over C1,C2: Game state synchronized across clients

    opt Player Unexpectedly Disconnects During Game
        C1--xServer: Connection lost

        Note over Server: Acquire threading.Lock
        Note over Server: Set game_state=TEMPORARILY_DISCONNECTED
        Note over Server: Save board, current turn, and scores
        Note over Server: Start 60-second timer
        Server->>C2: PLAYER_DISCONNECTED
        Note over Server: Release Lock

        alt Player Reconnects Within 60 Seconds
            C1->>Server: CONNECT (same alias)
            Note over Server: Acquire threading.Lock
            Note over Server: Assign new socket to Player_1
            Note over Server: Cancel timer
            Note over Server: Set game_state=PLAYER_TURN
            Server->>C1: STATE_RESUME(board, current_turn, scores)
            Server->>C2: STATE_RESUME(board, current_turn, scores)
            Note over Server: Release Lock
            Note over C1,C2: Game continues where it left off
        else Timer Expires
            Note over Server: Acquire threading.Lock
            Note over Server: scores[Player_2] += 1
            Server->>C2: GAME_OVER(result='forfeit', scores)
            Note over Server: Close connections and reset game
            Note over Server: Release Lock
        end
    end

    opt Game Ends in Win or Draw
        Note over C1,C2: Ask players if they want a rematch

        C1->>Server: REMATCH (accept)
        C2->>Server: REMATCH (accept)

        Note over Server: Protect rematch responses with threading.Lock

        alt Both Players Accept
            Note over Server: Reset board and current turn
            Note over Server: Scores remain unchanged
            Server->>C1: GAME_START(board, current_turn, scores)
            Server->>C2: GAME_START(board, current_turn, scores)
        else Either Player Declines
            Server->>C1: REMATCH_DECLINED
            Server->>C2: REMATCH_DECLINED
            Note over Server: Close connections and reset game
        end
    end
```