# Sprint 5 Report

## Part A

### CML Link Condition Parameters

The link between LF-R1's GigabitEthernet0/3 and LF-Server's eth0 was configured with the following:

- Latency: 100 ms
- Jitter: 20 ms
- Packet Drop: 5%

![CML Link Conditions](../network/screenshots/sprint_5_impairments.png)

### WireShark Link Degradation Analysis

Using `tcp.analysis.retransmission`, three retransmissions were found in packets 107, 114, and 143. TCP retransmitted the data when the expected acknowledgment was not received.

Packet 107 was a retransmission of packet 104 with a retransmission timeout of 480.335 ms. This packet contained a STATE_RESUME message being sent from the server to the client.

![TCP Retransmissions and Timeouts](../network/screenshots/sprint_5_retransmission.png)

Using `tcp.analysis.duplicate_ack`, a duplicate ACK was found in packet 146, which contained the same acknowledgment number as packet 144. Using `tcp.analysis.out_of_order`, no packets were found that were marked as out of order.

![TCP Duplicate ACKs](../network/screenshots/sprint_5_duplicate_acks.png)

Using `tcp.analysis.ack_rtt >= 0.1`, 39 packets were found with an RTT of at least 100 ms. Packet 105 had an RTT of 100.489 ms.

![RTT Delays](../network/screenshots/sprint_5_rtt.png)

While playing the game, I disconnected one of the clients using Ctrl+C. The server detected that the client disconnected and saved the game's board, current turn, player assignments, and scores while waiting 60 seconds for the player to reconnect.

![Player Disconnection and Reconnection](../network/screenshots/sprint_5_reconnection.png)

When the player reconnected using the same alias, the server sent STATE_RESUME to both clients. Both players were able to continue the game where they left off.

![Game Resumed](../network/screenshots/sprint_5_game_resumed.png)

## Part B: Architectural Choices & Project Retrospective

### Architectural Model Selection

I chose to use multi-threading because the game only supports two players at a time. Each client has its own thread, which allows both players to communicate with the server without one client waiting for the other.

Using multiple threads requires additional memory and CPU resources, along with overhead from context switching. Since there are only two players, this overhead is small.

Each client has its own thread and socket, but the game's information is shared between the threads. I used threading.Lock to prevent multiple threads from changing the game's information at the same time. Queues could also be used to manage changes to the game's information, but using a lock was simpler for this project.

Using selectors would allow multiple connections to be handled by a single thread, reducing resource usage and context switching. This would be better for scalability if the server supported more players or multiple games, but would require managing non-blocking sockets.

### Library Choices & Rationale

| Library | Purpose |
|---|---|
| socket | Used to create TCP connections between the clients and server. |
| argparse | Used to handle command line arguments such as the hostname, port, and alias. |
| threading | Used to handle multiple clients, protect shared information, and create reconnection timers. |
| json | Used to encode and decode messages using the application's protocol. |
| time | Used to create timestamps for messages. |
| sys | Used to access the client's standard input. |
| select | Used to check for user input without blocking indefinitely. |
| contextlib | Used to suppress socket errors when closing connections. |

### Project Retrospective

#### What Went Right

Creating the application's protocol before implementing the game made it easier to handle the messages being sent between the clients and server. Multi-threading allowed both clients to communicate with the server, and the network created in CML allowed the clients to connect using DNS. The game was also able to continue under poor network conditions and save its information when a player disconnected.

#### What Could Be Improved

Something that could be approved is being able to have more than one match going at a time, so we could have 4 people playing with two room of two people. 