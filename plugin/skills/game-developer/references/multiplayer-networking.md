# Multiplayer Networking

## Client-Server Architecture

```csharp
// Server-authoritative model
public class NetworkPlayer
{
    public int PlayerId { get; set; }
    public Vector3 Position { get; set; }
    public Quaternion Rotation { get; set; }
    public float Health { get; set; }

    // Server validates all actions
    public bool TryMove(Vector3 newPosition, float deltaTime)
    {
        float maxDistance = MoveSpeed * deltaTime * 1.1f; // 10% tolerance

        if (Vector3.Distance(Position, newPosition) > maxDistance)
        {
            // Client sent invalid movement - possible cheat
            return false;
        }

        Position = newPosition;
        return true;
    }
}

// Server
public class GameServer
{
    private Dictionary<int, NetworkPlayer> _players = new();

    public void ProcessPlayerInput(int playerId, PlayerInput input)
    {
        if (!_players.TryGetValue(playerId, out NetworkPlayer player))
            return;

        // Server processes input
        Vector3 newPosition = player.Position + input.Movement;

        if (player.TryMove(newPosition, Time.deltaTime))
        {
            // Broadcast to other clients
            BroadcastPlayerState(player);
        }
        else
        {
            // Send authoritative correction
            SendPositionCorrection(playerId, player.Position);
        }
    }
}
```

## State Synchronization

```csharp
// Network state with interpolation
public class NetworkTransform : MonoBehaviour
{
    // Circular buffer for state history
    private struct State
    {
        public float Timestamp;
        public Vector3 Position;
        public Quaternion Rotation;
    }

    private State[] _stateBuffer = new State[32];
    private int _bufferIndex = 0;
    private int _count = 0;

    public void ReceiveState(float timestamp, Vector3 position, Quaternion rotation)
    {
        _stateBuffer[_bufferIndex] = new State
        {
            Timestamp = timestamp,
            Position = position,
            Rotation = rotation
        };

        _bufferIndex = (_bufferIndex + 1) % _stateBuffer.Length;
        if (_count < _stateBuffer.Length)
            _count++;
    }

    public void Interpolate(float renderTime)
    {
        // Walk backwards from newest entry to find states bracketing renderTime
        State from = default;
        State to = default;
        bool hasFrom = false;
        bool hasTo = false;

        for (int k = 0; k < _count; k++)
        {
            int idx = (_bufferIndex - 1 - k + _stateBuffer.Length) % _stateBuffer.Length;
            State s = _stateBuffer[idx];

            if (s.Timestamp > renderTime)
            {
                to = s;
                hasTo = true;
            }
            else
            {
                from = s;
                hasFrom = true;
                break;
            }
        }

        if (!hasFrom || !hasTo || to.Timestamp <= from.Timestamp)
            return;

        // Interpolate between states
        float t = (renderTime - from.Timestamp) / (to.Timestamp - from.Timestamp);
        t = Mathf.Clamp01(t);

        transform.position = Vector3.Lerp(from.Position, to.Position, t);
        transform.rotation = Quaternion.Slerp(from.Rotation, to.Rotation, t);
    }
}
```

## Client-Side Prediction

```csharp
public class PredictivePlayer : MonoBehaviour
{
    private struct InputState
    {
        public int SequenceNumber;
        public float Timestamp;
        public Vector3 Movement;
    }

    [SerializeField] private float _moveSpeed = 5f;

    private Queue<InputState> _pendingInputs = new Queue<InputState>();
    private int _sequenceNumber = 0;
    private Vector3 _predictedPosition;

    void Update()
    {
        // Gather input
        Vector3 movement = new Vector3(
            Input.GetAxis("Horizontal"),
            0,
            Input.GetAxis("Vertical")
        ) * _moveSpeed * Time.deltaTime;

        // Create input state
        InputState input = new InputState
        {
            SequenceNumber = _sequenceNumber++,
            Timestamp = Time.time,
            Movement = movement
        };

        // Send to server
        SendInputToServer(input);

        // Apply locally (prediction)
        _predictedPosition += movement;
        transform.position = _predictedPosition;

        // Store for reconciliation
        _pendingInputs.Enqueue(input);
    }

    public void ReceiveServerState(int lastProcessedInput, Vector3 serverPosition)
    {
        // Remove acknowledged inputs
        while (_pendingInputs.Count > 0 && _pendingInputs.Peek().SequenceNumber <= lastProcessedInput)
        {
            _pendingInputs.Dequeue();
        }

        // Start from server position
        _predictedPosition = serverPosition;

        // Replay pending inputs (reconciliation)
        foreach (var input in _pendingInputs)
        {
            _predictedPosition += input.Movement;
        }

        // Smooth correction if needed
        if (Vector3.Distance(transform.position, _predictedPosition) > 0.1f)
        {
            // Snap or smooth based on distance
            transform.position = _predictedPosition;
        }
    }
}
```

## Lag Compensation (Server-Side Rewind)

```csharp
public class LagCompensation
{
    private struct HistoricalState
    {
        public float Timestamp;
        public Vector3 Position;
        public Quaternion Rotation;
        public Bounds Hitbox;
    }

    private Dictionary<int, Queue<HistoricalState>> _playerHistory = new();
    private const float MaxHistoryTime = 1.0f; // 1 second of history

    public void RecordState(int playerId, Vector3 position, Quaternion rotation, Bounds hitbox)
    {
        if (!_playerHistory.ContainsKey(playerId))
            _playerHistory[playerId] = new Queue<HistoricalState>();

        var queue = _playerHistory[playerId];

        // Add current state
        queue.Enqueue(new HistoricalState
        {
            Timestamp = Time.time,
            Position = position,
            Rotation = rotation,
            Hitbox = hitbox
        });

        // Remove old states
        while (queue.Count > 0 && Time.time - queue.Peek().Timestamp > MaxHistoryTime)
        {
            queue.Dequeue();
        }
    }

    public bool ProcessHitscan(int shooterPlayerId, float clientTimestamp, Ray ray, out int hitPlayerId)
    {
        // Rewind to client's timestamp
        float targetTime = clientTimestamp; // Shooter's perceived time

        foreach (var kvp in _playerHistory)
        {
            int playerId = kvp.Key;
            if (playerId == shooterPlayerId) continue; // Don't shoot self

            // Find state at target time
            HistoricalState state = GetStateAtTime(kvp.Value, targetTime);

            // Check raycast against historical hitbox
            if (state.Hitbox.IntersectRay(ray))
            {
                hitPlayerId = playerId;
                return true;
            }
        }

        hitPlayerId = -1;
        return false;
    }

    private HistoricalState GetStateAtTime(Queue<HistoricalState> history, float targetTime)
    {
        HistoricalState closest = default;
        float minDelta = float.MaxValue;

        foreach (var state in history)
        {
            float delta = Mathf.Abs(state.Timestamp - targetTime);
            if (delta < minDelta)
            {
                minDelta = delta;
                closest = state;
            }
        }

        return closest;
    }
}
```

## Network Message Serialization

```csharp
using System;
using System.IO;

// Efficient binary serialization
public class NetworkWriter
{
    private MemoryStream _stream = new MemoryStream();
    private BinaryWriter _writer;

    public NetworkWriter()
    {
        _writer = new BinaryWriter(_stream);
    }

    public void WriteInt(int value) => _writer.Write(value);
    public void WriteFloat(float value) => _writer.Write(value);
    public void WriteBool(bool value) => _writer.Write(value);
    public void WriteString(string value) => _writer.Write(value);

    public void WriteVector3(Vector3 value)
    {
        _writer.Write(value.x);
        _writer.Write(value.y);
        _writer.Write(value.z);
    }

    // Compressed vector (16-bit per component)
    public void WriteVector3Compressed(Vector3 value, float min, float max)
    {
        _writer.Write(CompressFloat(value.x, min, max));
        _writer.Write(CompressFloat(value.y, min, max));
        _writer.Write(CompressFloat(value.z, min, max));
    }

    private ushort CompressFloat(float value, float min, float max)
    {
        float normalized = Mathf.Clamp01((value - min) / (max - min));
        return (ushort)(normalized * ushort.MaxValue);
    }

    // Smallest-three quaternion compression (2-bit index + three 10-bit components = 32 bits)
    public void WriteQuaternionCompressed(Quaternion value)
    {
        const float maxRange = 0.70710678f; // 1 / sqrt(2)
        float[] comps = { value.x, value.y, value.z, value.w };
        int maxIdx = 0;
        float maxAbs = Mathf.Abs(comps[0]);
        for (int i = 1; i < 4; i++)
        {
            float abs = Mathf.Abs(comps[i]);
            if (abs > maxAbs)
            {
                maxAbs = abs;
                maxIdx = i;
            }
        }

        float sign = comps[maxIdx] < 0f ? -1f : 1f;
        uint packed = (uint)maxIdx << 30;
        int shift = 20;
        for (int i = 0; i < 4; i++)
        {
            if (i == maxIdx) continue;
            float norm = Mathf.Clamp01((comps[i] * sign + maxRange) / (2f * maxRange));
            uint q = (uint)Mathf.RoundToInt(norm * 1023f);
            packed |= q << shift;
            shift -= 10;
        }
        _writer.Write(packed);
    }

    public byte[] ToArray() => _stream.ToArray();
}

public class NetworkReader
{
    private BinaryReader _reader;

    public NetworkReader(byte[] data)
    {
        _reader = new BinaryReader(new MemoryStream(data));
    }

    public int ReadInt() => _reader.ReadInt32();
    public float ReadFloat() => _reader.ReadSingle();
    public bool ReadBool() => _reader.ReadBoolean();
    public string ReadString() => _reader.ReadString();

    public Vector3 ReadVector3()
    {
        return new Vector3(
            _reader.ReadSingle(),
            _reader.ReadSingle(),
            _reader.ReadSingle()
        );
    }

    public Vector3 ReadVector3Compressed(float min, float max)
    {
        return new Vector3(
            DecompressFloat(_reader.ReadUInt16(), min, max),
            DecompressFloat(_reader.ReadUInt16(), min, max),
            DecompressFloat(_reader.ReadUInt16(), min, max)
        );
    }

    private float DecompressFloat(ushort value, float min, float max)
    {
        float normalized = value / (float)ushort.MaxValue;
        return min + normalized * (max - min);
    }

    // Smallest-three quaternion decompression (matches WriteQuaternionCompressed)
    public Quaternion ReadQuaternionCompressed()
    {
        const float maxRange = 0.70710678f; // 1 / sqrt(2)
        uint packed = _reader.ReadUInt32();
        int maxIdx = (int)(packed >> 30);
        float[] comps = new float[4];
        float sumSq = 0f;
        int shift = 20;
        for (int i = 0; i < 4; i++)
        {
            if (i == maxIdx) continue;
            uint q = (packed >> shift) & 0x3FFu;
            float val = (q / 1023f) * (2f * maxRange) - maxRange;
            comps[i] = val;
            sumSq += val * val;
            shift -= 10;
        }
        comps[maxIdx] = Mathf.Sqrt(Mathf.Max(0f, 1f - sumSq));
        return new Quaternion(comps[0], comps[1], comps[2], comps[3]);
    }
}
```

## Interest Management (Relevancy)

```csharp
public class InterestManager
{
    private Dictionary<int, Vector3> _playerPositions = new();
    private float _relevancyRadius = 100f;

    public HashSet<int> GetRelevantPlayers(int playerId)
    {
        if (!_playerPositions.TryGetValue(playerId, out Vector3 playerPos))
            return new HashSet<int>();

        HashSet<int> relevant = new HashSet<int>();

        foreach (var kvp in _playerPositions)
        {
            if (kvp.Key == playerId) continue;

            float distance = Vector3.Distance(playerPos, kvp.Value);
            if (distance <= _relevancyRadius)
            {
                relevant.Add(kvp.Key);
            }
        }

        return relevant;
    }

    public void BroadcastToRelevant(int senderId, byte[] message)
    {
        var recipients = GetRelevantPlayers(senderId);

        foreach (int recipientId in recipients)
        {
            SendMessage(recipientId, message);
        }
    }
}
```

## Delta Compression

```csharp
public class DeltaCompressor
{
    private struct SentState
    {
        public Vector3 Position;
        public Quaternion Rotation;
        public float Health;
    }

    private Dictionary<int, SentState> _lastSentState = new();

    public byte[] CompressState(NetworkPlayer current)
    {
        if (!_lastSentState.TryGetValue(current.PlayerId, out SentState previous))
        {
            // First time - record snapshot and send full state
            _lastSentState[current.PlayerId] = new SentState
            {
                Position = current.Position,
                Rotation = current.Rotation,
                Health = current.Health
            };
            return SerializeFullState(current);
        }

        NetworkWriter writer = new NetworkWriter();
        byte flags = 0;
        SentState sent = previous;

        // Only send changed fields
        if (Vector3.Distance(current.Position, previous.Position) > 0.01f)
        {
            flags |= 1 << 0; // Position changed
            writer.WriteVector3Compressed(current.Position, -1000f, 1000f);
            sent.Position = current.Position;
        }

        if (Quaternion.Angle(current.Rotation, previous.Rotation) > 1f)
        {
            flags |= 1 << 1; // Rotation changed
            writer.WriteQuaternionCompressed(current.Rotation);
            sent.Rotation = current.Rotation;
        }

        if (Mathf.Abs(current.Health - previous.Health) > 0.1f)
        {
            flags |= 1 << 2; // Health changed
            writer.WriteFloat(current.Health);
            sent.Health = current.Health;
        }

        // Prepend flags
        byte[] data = writer.ToArray();
        byte[] result = new byte[data.Length + 1];
        result[0] = flags;
        Array.Copy(data, 0, result, 1, data.Length);

        // Update last sent state only for fields that were actually sent
        _lastSentState[current.PlayerId] = sent;

        return result;
    }

    // Full state uses the same layout as a delta with all flag bits set,
    // so the receiver can decode it with the same read path.
    private byte[] SerializeFullState(NetworkPlayer player)
    {
        NetworkWriter writer = new NetworkWriter();
        writer.WriteVector3Compressed(player.Position, -1000f, 1000f);
        writer.WriteQuaternionCompressed(player.Rotation);
        writer.WriteFloat(player.Health);

        byte[] data = writer.ToArray();
        byte[] result = new byte[data.Length + 1];
        result[0] = 0x07; // Position, rotation and health bits set
        Array.Copy(data, 0, result, 1, data.Length);
        return result;
    }
}
```

## Network Performance Best Practices

**Bandwidth optimization:**
- Compress position/rotation data
- Use delta compression
- Implement relevancy system
- Limit update rate based on distance
- Batch multiple updates into single packet

**Latency optimization:**
- Client-side prediction for local player
- Server reconciliation for corrections
- Entity interpolation for other players
- Lag compensation for hitscan weapons

**Target metrics:**
- Latency: < 100ms
- Tick rate: 20-60 Hz (depends on game type)
- Packet size: < 1200 bytes (avoid fragmentation)
- Update rate: 10-20 Hz for distant objects, 60 Hz for nearby

**Security considerations:**
- Server-authoritative for all game logic
- Validate all client inputs
- Rate limiting to prevent flooding
- Encrypt sensitive data
- Anti-cheat measures (sanity checks, statistical analysis)
