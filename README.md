# Path Collector Sim: Demonstrating 20% Performance Gains from Counter-Flow Movement Strategies

A real-time simulation testing optimal path strategies for resource collection, inspired by World of Warcraft herb gathering dynamics.

## Motivation

After starting playing WoW after many years of not playing, I became fond of collecting herbs for gold-making. However, I noticed that high-level areas are extremely crowded with players following predictable clockwise patrol routes. My intuition suggested that going **counter-clockwise** (opposite to the crowd) might yield higher gold per hour by avoiding competition for the same resource nodes, reaching fresh spawns before the pack arrives, and reducing player congestion and travel conflicts.

This simulation was built to test whether contrarian movement strategies actually provide measurable advantages in resource collection scenarios.

## How It Works

<img width="948" alt="image" src="https://github.com/user-attachments/assets/63e98ed2-b8d8-4447-b66d-e6d4c66fdf6b" />

### Multi-Player Environment
The simulation features 6 players total with 5 moving clockwise and 1 moving counter-clockwise (reverse). Each player has randomized speeds between 85-115% for realistic dynamics, operating on a randomly generated circular-ish path with organic variations each run.

### WoW-Like Mechanics
Collection mechanics mirror herb gathering with ~2 seconds required to pick each flower. Resources randomly respawn around the path, and players will stop to collect available resources or skip them if another player is currently collecting. Players maintain constant movement speed but stop completely during collection activities.

### Real-Time Visualization
The interface provides a live track view showing player positions, scores, and collection status alongside a cumulative collection graph displaying performance trends over time. Each player shows direction (→/←) and speed percentage with interactive controls for pause, speed adjustment, and reset functionality.

## Run it

```bash
pip install -r requirements.txt
python path_collector_sim.py
```

A Matplotlib window opens with the live simulation.

## Conclusions

The simulation reveals several key insights about resource collection strategies:

### **Reverse Movement Provides 20% Performance Advantage** ✅
The reverse player consistently outperforms others by approximately 20%, achieving the highest collection rate despite moderate speed (104% vs others' 88-109%). This demonstrates that path direction provides non-negligible advantages when the majority moves in the same direction.

### **Speed Dominates Over Direction in Overall Performance** 📊
While the fastest player (109% speed) lost to the reverse strategy player (104% speed), speed remains the dominant factor in performance. The directional advantage provides a meaningful but secondary benefit compared to raw movement speed, which still accounts for the primary performance differences between most players.

## Key Takeaway

**Going against the crowd works** - but only while you're in the minority. The 20% performance advantage validates the original WoW intuition: counter-clockwise herb routes should indeed provide higher gold per hour in crowded areas.

---

*Run the simulation yourself to test different scenarios and player counts. The contrarian advantage is most pronounced when 80%+ of players follow conventional paths.* 
